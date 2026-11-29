# ECS Exec の一時的な踏み台から DB へ入るときに実機で踏んだ 3 つの落とし穴

Fargate のタスクを一時的な踏み台にして `aws ecs execute-command` で入り、DB 作業をしたときに踏んだこと。どれも「一見正常に見えるが、別の場所で落ちる」型だった。踏み台の作り方は [ECS タスクの踏み台を中継に SSM のポート転送で DB へ繋ぐときの勘所](ECSタスクの踏み台を中継にSSMのポート転送でDBへ繋ぐときの勘所.md) にある。

## 別環境のセキュリティグループでも Exec は通り、DB の名前解決で落ちる

VPC エンドポイントを複数の環境で共有している構成では、別の環境のセキュリティグループで起動しても Exec は通り、DB の名前解決で初めて落ちる。443 の宛先のエンドポイントを環境の間で共有していると `ExecuteCommandAgent` は RUNNING になるので、サブネットとセキュリティグループは環境ごとに合わせて起動する必要がある。落ちるのは DB への接続で、名前解決の時点で失敗した。

```text
ERROR 2005 (HY000): Unknown MySQL server host '<host>' (-2)
```

セキュリティグループの DNS 向けの egress が自分の VPC の DNS の CIDR に絞られていて、相手の環境の Private Hosted Zone を引けないためだった。

## `list-tasks --desired-status RUNNING` には起動途中のタスクも入る

`--desired-status` は desiredStatus で絞るので、lastStatus が PROVISIONING や PENDING の起動途中のタスクも結果に入る。「まだ起動中だから空」にはならない。接続する前に lastStatus が RUNNING になるのを待つ（イメージが大きいと 1〜2 分かかった）。

```sh
aws ecs describe-tasks --cluster <cluster> --tasks <task-id> --query 'tasks[0].lastStatus'
```

## PowerShell 7.3 以降で「パイプラインが停止されています」で落ちる

Windows の PowerShell で `aws ecs execute-command` が「パイプラインが停止されています」（英語版は `The pipeline has been stopped`）で落ちることがある。AWS のエラーではなく、PowerShell の `PipelineStoppedException` だった。PowerShell 7.3 以降で `$PSNativeCommandUseErrorActionPreference` が `True`、かつ `$ErrorActionPreference` が `Stop` だと、session-manager-plugin が標準エラーに出す情報のメッセージが、終了させるエラーとして扱われる。

切り分けは、managedAgents で ExecuteCommandAgent が RUNNING ならコンテナ側は正常とみなし、そのセッションだけ `$ErrorActionPreference = 'Continue'` にして実行し直す。

```powershell
aws ecs describe-tasks --cluster <cluster> --tasks <task-id> --query 'tasks[0].containers[0].managedAgents'
$ErrorActionPreference = 'Continue'
```

人に調べてもらうときは、`$PSVersionTable.PSVersion`、上の 2 つの変数の値、`session-manager-plugin --version`、`aws --version` をそろえて渡す。

## そのほか効いたこと

- 自動で止まる仕組みの無い一時タスクは、作業が終わっても動き続ける。作業のあとに RUNNING のタスクをすべて `stop-task` し、`list-tasks` が空になることを確かめる
- 長いジョブは終了コードをログの末尾に残し、`tail -f` で追う。Ctrl+C で `tail` を抜けてもジョブは続く

```sh
nohup sh -c 'java -jar app.jar --dry-run; echo "EXIT=$?"' > /data/job.log 2>&1 &
tail -f /data/job.log
```

- AWS Advanced JDBC Wrapper で MySQL に繋ぐときは、URL を `jdbc:aws-wrapper:mysql://<host>:<port>/<db>?forceConnectionTimeZoneToSession=true`、ドライバを `software.amazon.jdbc.Driver` にした
