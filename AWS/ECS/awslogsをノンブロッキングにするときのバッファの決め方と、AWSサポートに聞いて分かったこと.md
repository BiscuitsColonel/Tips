# awslogs をノンブロッキングにするときのバッファの決め方と、AWS サポートに聞いて分かったこと

ECS のログドライバ awslogs を、ブロッキングからノンブロッキングへ切り替えたときの判断の記録。バッファの大きさを決めるために測った方法と、AWS サポートへの問い合わせで分かった、公式ドキュメントからは読み取りにくい点を残す。

## ブロッキングのままだと、ログの送信先の不調でアプリが止まる

ブロッキングモードでは、CloudWatch Logs へログを送れないあいだ、コンテナからの stdout・stderr への書き込みが止まる。アプリのログ出力スレッドが待たされて応答しなくなり、ヘルスチェックに落ちてタスクが入れ替わることがある。CloudWatch Logs のインターフェース VPC エンドポイントが一時的に不調になるだけでも起きる。

ノンブロッキングモードでは、送れないあいだのログをメモリ上のバッファ（`max-buffer-size`）に溜め、あふれた分を捨てる。可用性を優先してノンブロッキングを選び、ログの欠損をどこまで許すかをバッファの大きさで決めた。

ECS の既定のモードは 2025-06-25 にブロッキングからノンブロッキングへ変わった。タスク定義に `mode` を書かず、アカウント設定 `defaultLogDriverMode` も無ければノンブロッキングになる（[Amazon ECS task definition parameters for Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html)、2026-11-29 確認）。ただし既定がノンブロッキングになっても、`max-buffer-size` はタスク定義に書かない限り入らない。バッファの大きさを自分で決めたいなら、`mode` と一緒に明示する。

```json
"logConfiguration": {
  "logDriver": "awslogs",
  "options": {
    "awslogs-group": "/ecs/example-app",
    "awslogs-region": "ap-northeast-1",
    "awslogs-stream-prefix": "app",
    "mode": "non-blocking",
    "max-buffer-size": "25m"
  }
}
```

`aws ecs list-account-settings --name defaultLogDriverMode --effective-settings` で見えるのはアカウントの既定値で、個々のタスクで実際に効いている設定ではない。確かめるときはタスク定義の `logConfiguration.options` も見る。

## AWS サポートの回答で分かったこと

- ノンブロッキングでバッファからあふれて捨てられたログは、CloudWatch 側でもコンテナ側でも検知する手段が無い
- 必要なバッファの量は「ログを送れない時間」に依存するので、一律の推奨値は出せない。出力レートを測り、ベンチマークで決める
- ログを失うことを許せないなら、FireLens（Fluent Bit）を使ってリトライとバッファを自分で制御する
- モードの変更はタスク定義の変更なので、タスクが入れ替わる。入れ替えの起動時に CPU とメモリが一時的に上がる
- ロググループやログストリームを作れないときの挙動は起動タイプで違う。EC2 起動タイプでノンブロッキングならコンテナは起動するが、Fargate はモードに関係なく起動に失敗する

AWS のブログでは、出力が 2 MB/秒以下ならバッファ 4 MB 以上、5 MB/秒以下なら 25 MB 以上、6 MB/秒を超えるとモードによらず欠損のリスクが高い、という目安のベンチマークが出ている（[Preventing log loss with non-blocking mode in the awslogs container log driver](https://aws.amazon.com/blogs/containers/preventing-log-loss-with-non-blocking-mode-in-the-awslogs-container-log-driver/)）。

## 出力レートの測り方

CloudWatch Logs Insights で、1 秒ごとの出力バイト数の最大を出した。`+ 26` は CloudWatch Logs がイベント 1 件ごとに数える 26 バイトの分である。

```text
fields @timestamp, @message
| stats sum(strlen(@message) + 26) as bytes_per_second by bin(@timestamp, 1s) as event_second
| sort bytes_per_second desc
| limit 1
```

ロググループ全体の合計なので、同じロググループに複数のタスクが書いていると、1 コンテナあたりのレートより大きく出る。バッファはコンテナごとに持つので、タスク数で割って見積もる。

## 本番で切り替えたときに踏んだこと

- マネジメントコンソールで新しいリビジョンを作るとき、`mode` と `max-buffer-size` はコンテナごとのログ設定に入れる。サイドカーのあるタスクで片方のコンテナに入れ忘れ、リビジョンを作り直した。作ったリビジョンと1つ前のリビジョンを比べ、モードの2行のほか差分が無いことと、全部のコンテナに入っていることを確かめてからデプロイする
- 長く入れ替えていなかったサービスで、新しいリビジョンのタスクが起動に失敗し、前のリビジョンに戻しても同じイメージで起動できなかった。モードの変更はタスクの入れ替えを伴うので、長く再起動していないサービスは、変更の前に今のリビジョンのまま強制デプロイが通るかを確かめておく
- 業務に影響するサービスから夜間に1つずつ切り替え、1つ終わるごとに、タスク定義のモードが変わったこと、サービスがエラーになっていないこと、ログが出続けていることを見てから次へ進んだ

## 決めたこと

- バッファの既定値を 25 MB にした。測った出力レートと上の目安から決めた
- 恒久策は FireLens への移行とした。リトライが効き、送れたかどうかを確かめられるため
- 切り替えでサービスが止まらないことと、性能に変化が出ないことを開発環境で確かめてから本番へ入れた
