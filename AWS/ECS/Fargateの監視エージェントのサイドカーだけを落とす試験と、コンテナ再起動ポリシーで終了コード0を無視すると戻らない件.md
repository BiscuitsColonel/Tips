# Fargate の監視エージェントのサイドカーだけを落とす試験と、コンテナ再起動ポリシーで終了コード 0 を無視すると戻らない件

Fargate のタスクに Datadog Agent をサイドカーで入れたとき、Agent だけが落ちてもアプリが動き続けるか、Agent を自動で戻せるかを試した。ECS Exec で詰まった点と、コンテナ再起動ポリシーの実測を残す。

## サイドカーは essential を false にする

サイドカーが `"essential": true` だと、サイドカーが落ちたときにタスク全体が止まる。監視のためのコンテナでアプリを道連れにしないよう `"essential": false` にした。

## 落とし方

AWS FIS ではタスク単位でしか止められず、1 つのコンテナだけを落とす操作は見つからなかった（推定）。そこで ECS Exec で Agent コンテナに入り、PID 1 に `kill 1` を送った。Agent コンテナの PID 1 は s6-svscan で、その配下で agent・trace-agent・process-agent が動いている。

ECS Exec は最初、次のエラーで使えなかった。

```text
InvalidParameterException: The execute command failed because execute command was not enabled when the task was run or the execute command agent isn't running.
```

効いたのは次の 3 点だった。

- `enableExecuteCommand` はタスク定義ではなくサービスの設定なので、`aws ecs update-service --cluster example --service example-app --enable-execute-command` で有効にする
- 有効にしたあと、新しいデプロイでタスクを入れ替えないと反映されない。入れ替わった新しいタスクの ID で実行し直す
- タスクロールに `ssmmessages:CreateControlChannel`・`CreateDataChannel`・`OpenControlChannel`・`OpenDataChannel` を付ける

結果、Agent コンテナだけが終了し、アプリのコンテナは動き続けた。Agent を戻すには「新しいデプロイの強制」を使った。新しいタスク（アプリと Agent）が起動してから古いタスク（アプリだけ）が止まるので、アプリを止めずに戻せた。

## コンテナ再起動ポリシーで自動で戻す

ECS のコンテナ再起動ポリシーを Agent コンテナに付けた。

```json
"restartPolicy": {
  "enabled": true,
  "restartAttemptPeriod": 120
}
```

`restartAttemptPeriod` の最小は 60 秒で、コンテナがこの時間より前に終わると再起動されない（[Amazon ECS task definition parameters for Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html)、2026-11-29 確認）。

落とし穴は終了コードだった。Agent コンテナは `kill 1` でも `kill -9 1` でも終了コード 0 で終わった。再起動の対象から外す終了コード `ignoredExitCodes` に 0 を入れていると、Agent が落ちても再起動されない。0 を外す必要がある。参考に、強制デプロイで止めたときの終了コードは、Java アプリが 143（SIGTERM）、Agent が 0 だった。

実測では、kill から約 16 秒で Agent が再起動した。止まっている時間が短く、マネジメントコンソールでは停止の状態が一度も見えなかった。アプリ側（dd-java-agent）には `Failed to connect to localhost/127.0.0.1:8126` の WARN が 1 回だけ出て、APM へのデータは kill のあとも続いた。

Agent が戻らない場合に気づけるよう、`datadog.agent.running` をクラスタごとに見て、3 分間 0 またはデータ無しで通知する監視も足した。

## Agent のイメージは ECR のプルスルーキャッシュ経由で取る

Agent のイメージを `public.ecr.aws/datadog/agent` から毎回取っていると、毎日止めて起こす検証環境では NAT Gateway のデータ転送料が積み上がる。ECR のプルスルーキャッシュルールを作り、タスク定義のイメージをキャッシュ側の URI（`123456789012.dkr.ecr.ap-northeast-1.amazonaws.com/<prefix>/datadog/agent:<tag>`）に替えた。

Agent の環境変数では、ロードバランサーのヘルスチェックをトレースから外す `DD_APM_IGNORE_RESOURCES="GET /actuator/health"` も入れた。
