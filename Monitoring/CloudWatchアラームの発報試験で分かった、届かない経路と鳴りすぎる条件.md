# CloudWatch アラームの発報試験で分かった、届かない経路と鳴りすぎる条件

開発環境で CloudWatch アラームを本当に鳴らしてみて、Slack まで届くか、鳴ってほしくない場面で黙っているかを確かめた記録。対象は ECS、Aurora、ElastiCache、CloudFront。通知は アラーム → SNS → AWS Chatbot（いまの名前は Amazon Q Developer in chat applications）→ Slack と流れる。

（Aurora PostgreSQL 18 と ElastiCache for Valkey を使った）

## SNS トピックを KMS で暗号化していると、アラームの通知が全件失敗する

SNS トピックをカスタマー管理キーで暗号化していて、そのキーポリシーに CloudWatch アラームへの許可が無いと、アラームから SNS への発行が全件失敗する。アラームの状態は ALARM に変わるので、アラームの一覧だけを見ていると気づけない。アラームの履歴で、アクションが `Failed` になり「CloudWatch Alarms does not have authorization to access the SNS topic encryption key.」と出る。

AWS 管理キー `alias/aws/sns` で暗号化したトピックは、キーポリシーを書き換えられないので、アラームからは使えない。カスタマー管理キーのキーポリシーに、`cloudwatch.amazonaws.com` への `kms:Decrypt` と `kms:GenerateDataKey*` を足す（[Why didn't I receive an Amazon SNS notification for my CloudWatch alarm trigger?](https://repost.aws/knowledge-center/cloudwatch-receive-sns-for-alarm-trigger)、2026-11-29 確認）。同じトピックに EventBridge のルールからも送っているなら、そちらもキーを使えるようにする。このときは、EventBridge のターゲットに専用の IAM ロールを付けて直した。

直したあとは、`set-alarm-state` で ALARM にしたときに、アラームの履歴のアクションが `Succeeded` になり、Slack に届くことを確かめる。

## SNS までは届くのに Slack に出ない経路

3つの経路で、SNS への配信は成功したのに Slack には何も出なかった。どれも Chatbot が中身を扱えずに出さなかった。

| 経路 | 原因 | 対応 |
| --- | --- | --- |
| RDS のイベント購読 | Chatbot が扱える形式のメッセージではない | 購読は使わず、PostgreSQL のログにメトリクスフィルタを掛けて検知する |
| ElastiCache のレプリケーショングループの通知 | 同上。しかもフェイルオーバーは EventBridge のイベントとして出てこないので、途中で形を変える手も無い | 通知は使わず、エンジンログにメトリクスフィルタを掛けて検知する |
| us-east-1 の CloudFront のアラームを、EventBridge で別リージョンへ送ってから SNS へ | Chatbot がアラームとして扱うのは、アラームが自分で SNS に出したメッセージに限られる。EventBridge を通ったイベントは対象外 | EventBridge のターゲットで入力変換を使い、Chatbot のカスタム通知の形（`version`、`source` に `"custom"`、`content.description`）にしてから SNS へ渡す |

この結果から、Slack に出すために間に Lambda を挟む必要がある通知は作らないことにした。メトリクスフィルタから作るアラームは SNS へそのまま発行されるので、Chatbot が追加の手当てなしで扱える。

もう1点、Chatbot 側の `LoggingLevel` を `NONE` にしていると、SNS 側の `NumberOfNotificationsDelivered` は見えても、Slack まで行ったかどうかの記録が AWS に残らない。`ERROR` か `INFO` にしておけば後から追える。

## ログに何が出るかは、起こしてみないと分からない

**Aurora**

- 停止したときは何も書かれない。起動したときには再起動と区別の付かない `starting PostgreSQL` が出るので、この行で再起動を見張ると、計画停止のあとの起動でも通知が来る
- `EngineUptime` を見るアラームも、計画停止のたびに鳴る。欠けたデータを breaching と数える設定だと、止めている間の欠けがそのまま閾値超えになる。計画停止かどうかは時刻で見分けるほかない
- 接続数が上限に達すると、`sorry, too many clients already` と `remaining connection slots are reserved for roles with the SUPERUSER attribute` が出た。接続拒否を検知するフィルタは、この文言そのものに当てて確認する
- `psql` で1回失敗させると、ログには2行出る。既定の `sslmode=prefer` は、SSL での接続を断られると暗号化なしでやり直すため、`pg_hba.conf` に合うエントリが無いという行がもう1つ増える。そのため、認証失敗の件数で鳴らすアラームは、閾値の半分の回数の `psql` で鳴った。接続数の上限を試したときも、断られた接続がこの行を残し、認証失敗のアラームまで鳴った。本当の認証エラーを見たいなら `PGSSLMODE=require` を付けて試す

**ElastiCache（Valkey）**

- `test-failover` を流しても、エンジンログに来たのはレプリカが出す `Connection with primary lost.` だけだった。新しくプライマリになった側の `PRIMARY MODE enabled` は来なかった。アプリから Redis につながらなかった時間は 54 秒ほど
- メモリからの追い出しも、接続数が上限に達したことも、ログには出ない。エラーはクライアントに返されるだけなので、メモリ使用率、追い出しの件数、接続数のメトリクスで見張る

## 鳴り続けているように見えるとき

- `treat_missing_data = breaching` のアラームは、作った直後から ALARM になる。普通は `INSUFFICIENT_DATA` から始まるが、直前の期間にデータが無いことが閾値超えに数えられるためだ。25 時間の期間で「実行が来ない」を見張るアラームが、作った直後に鳴った
- たまにしか行が出ないロググループのアラームは、OK に戻るのが遅い。バッチの ERROR のアラームは、1回試したあと OK に戻るまで 15 分ほどかかった。新しい行が来ないあいだは、最後のデータ点で評価され続ける
- メトリクスフィルタが数えるのは、作ったあとに届いたイベントだけである。作る前に起きた失敗は数えられない

## 試し方

条件を安全に満たせるアラームは、実際にその状況を作って鳴らし、条件まで確かめた。作れないものは `aws cloudwatch set-alarm-state` で ALARM にして、通知が届くかだけを見た。こちらはフィルタやアラームの条件を通らないので、定義の正しさの確認にはならない。

- メトリクスフィルタのパターンは、`aws logs test-metric-filter` に本物のログの行を渡して確かめた。読み取りだけの API なので、アラームには影響しない
- ログのアラームは、試験用のログストリームを作り、`put-log-events` で ERROR レベルの JSON を1行入れて鳴らした。終わったらストリームは消す
- Step Functions の失敗は、数値でない値を引数に渡してステートマシンを手で起動し、1分ほどで FAILED にした。試験だと分かるよう、実行名に接頭辞を付けた
- `describe-alarm-history` に残るのは 30 日分だけである。それより前に鳴った形跡が無くても、アラームが動く証拠にはならない

### EC2 のログファイルを見張るアラームを本番で試すとき

EC2 上のバッチのログを CloudWatch Logs へ送り、メトリクスフィルタで ERROR を数えている構成では、本番のログファイルへ試験用の行を1行追記して鳴らした。

```sh
echo -e '\nERROR 監視機能確認用\n' >> /opt/batch/log/app/app.log
```

本物のログに試験の行が残るので、あとから障害の調査で読んだ人が取り違えないよう、試験だと分かる文言を必ず入れる。バッチごとにディレクトリとファイル名が似ていると、別のバッチのディレクトリで追記してしまう。手順書の `cd` 先とファイル名の組を、試験の前に1つずつ照らし合わせる。

死活監視（決まった時刻に行が来ないと鳴るアラーム）は、`/etc/cron.d` の該当行をコメントにしてバッチを止めて試した。試験のあとにコメントを外し忘れると本当にバッチが止まったままになるので、外したことを確認する手順まで手順書に書いておく。

## かかった時間

| 試験 | ALARM になるまで | Slack に出るまで |
| --- | --- | --- |
| Aurora の再起動（`reboot-db-instance`） | 1 分 30 秒ほど | 5 秒ほど |
| Step Functions の失敗 | 失敗から 1 分ほど | 5 秒ほど |
| ERROR を1行（メトリクスフィルタ） | 1 分 50 秒ほど | 5 秒ほど |
| FATAL を1行（同じ行を Datadog の Monitor でも見張った） | CloudWatch は 90 秒ほど、Datadog は 33 秒ほど | — |

ログのアラームは、行が書かれてからデータ点になるまでに 1〜2 分、そこに 5 分の評価期間が乗るので、長いと 7 分ほどかかると見て試験の時間を組んだ。

## 参考

- [Custom notifications using Amazon Q Developer in chat applications](https://docs.aws.amazon.com/chatbot/latest/adminguide/custom-notifs.html)
- [Monitoring AWS services using Amazon Q Developer in chat applications](https://docs.aws.amazon.com/chatbot/latest/adminguide/related-services.html)
