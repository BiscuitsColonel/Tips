# ECS タスクの踏み台を中継に SSM のポート転送で DB へ繋ぐときの勘所

EC2 の踏み台を置かず、private サブネットで動かす ECS タスクを踏み台にして Aurora へ繋いだときに決めたことと踏んだこと。最初は ECS Exec で踏み台の中に入って作業し、後に「中に入らず、手元から SSM のポート転送で繋ぐ」形に変えた。

（Fargate、Aurora PostgreSQL）

## 踏み台のタスク定義は、アプリとは別にする

ECS Exec は、ルートファイルシステムを読み取り専用（`readonlyRootFilesystem: true`）にしたコンテナでは使えない。SSM Agent がコンテナの中にファイルを作るためである（[TargetNotConnectedException の解消方法](https://repost.aws/knowledge-center/ecs-error-execute-command)）。アプリのタスクは読み取り専用のままにしたいので、踏み台は別のタスク定義にし、そこだけ読み取り専用を外した。Security Hub の ECS.5（ルートファイルシステムを読み取り専用にする）の例外になるので、承認された作業の間だけ起動し、終わったら止める運用にした。

踏み台のタスクロールには、イメージの pull、ECS Exec、ログの書き込みだけを持たせた。タスク定義を読む権限は対象のリソースを指定できず、同じアカウントにあるほかのタスク定義まで読めてしまうので、持たせなかった。

## 中で作業する形をやめ、ポート転送に変えた理由

踏み台の中で作業する形では、作業の材料と権限を踏み台に持ち込む手順が要った。

- 踏み台のロールは KMS・Cognito・Secrets Manager・S3 を使えないので、作業者の一時的な認証情報を踏み台のシェルへ貼る必要があった
- DB のロールを作る SQL を端末へ貼り付けると、文字が落ちた。そのため S3 に置いて踏み台で取得する手順を足していた
- 運用コマンドの JAR を、踏み台の中でアプリのイメージから取り出す必要があった

ポート転送なら、SQL と運用コマンドを手元の作業ツリーとイメージから直接使え、認証情報も手元の許可セットのまま使える。踏み台のシェルや ECS Exec のログに認証情報を通さずに済む。

```sh
# 踏み台のタスクを target にして、Aurora の writer を手元の 15432 へ転送する
$ aws ssm start-session \
    --target "ecs:<cluster>_<task-id>_<runtime-id>" \
    --document-name AWS-StartPortForwardingSessionToRemoteHost \
    --parameters host=<aurora-writer-endpoint>,portNumber=<db-port>,localPortNumber=15432
$ psql -h 127.0.0.1 -p 15432 -U <role> <db>
```

`target` の `<runtime-id>` は、`describe-tasks` のコンテナの `runtimeId` である。

## 記録の残り方が変わる

開発環境で同じ形を張って確かめた結果は次のとおり。

- 誰がいつ転送したかは CloudTrail の `StartSession` に残り、転送先のポートも記録される
- 流した SQL は DB の監査ログ（pgaudit）に残る。接続元の IP は踏み台のものになる
- ECS Exec のセッションのログは残らない。中に入らないので、残すべき操作も踏み台の中に無い

DB へのポート転送を `StartSession` で検知するルールを作るときは、検知の `portNumber` を DB の設定と同じ変更で管理する。

## 手元のポートが他人の転送と重なると、別のクラスタに繋がる

復元したクラスタの確認で、手元のポートが他の作業者の転送と同じ番号だと、復元先ではなく元のクラスタに繋がってしまう。転送の前に `lsof -nP -iTCP:<port> -sTCP:LISTEN` で何も待ち受けていないことを見て、繋いだら Aurora なら `SELECT aurora_db_instance_identifier()` で繋ぎ先を確かめてから SQL を流す。

## ポート転送を使わせる IAM ポリシーには、セッションのドキュメントも入れる

シェルの接続だけを許していた利用者にポート転送を使わせたら、`AccessDenied` になった。`ssm:StartSession` は、接続先（インスタンスやタスク）と、使うセッションのドキュメントの両方で権限を確かめる。ドキュメントを指定しない接続は既定の `SSM-SessionManagerRunShell` を使うので、シェルしか許していないポリシーでは、`--document-name AWS-StartPortForwardingSession` などを付けた接続が通らない（[Start a session with a document by specifying the session documents in IAM policies](https://docs.aws.amazon.com/systems-manager/latest/userguide/getting-started-specify-session-document.html)、2026-11-29 確認）。

```json
{
  "Effect": "Allow",
  "Action": "ssm:StartSession",
  "Resource": [
    "arn:aws:ec2:ap-northeast-1:123456789012:instance/i-0123456789abcdef0",
    "arn:aws:ssm:*:*:document/SSM-SessionManagerRunShell",
    "arn:aws:ssm:*:*:document/AWS-StartPortForwardingSession",
    "arn:aws:ssm:*:*:document/AWS-StartPortForwardingSessionToRemoteHost"
  ]
}
```

使わせるドキュメントだけを並べる。たとえば SSH のトンネル（`AWS-StartSSHSession`）まで許すかは、別に決める。

## 参考

- [Monitor Amazon ECS containers with ECS Exec](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs-exec.html)
