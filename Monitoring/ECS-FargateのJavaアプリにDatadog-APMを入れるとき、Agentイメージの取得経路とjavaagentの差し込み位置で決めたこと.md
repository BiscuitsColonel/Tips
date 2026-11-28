# ECS Fargate の Java アプリに Datadog APM を入れるとき、Agent イメージの取得経路と -javaagent の差し込み位置で決めたこと

ECS Fargate の Java アプリに Datadog の APM（Java トレーサーと Agent のサイドカー）を入れたときの判断と、起動の形ごとの差し込み方。

## Agent のイメージは Pull Through Cache 経由にする

Agent のイメージ（`public.ecr.aws/datadog/agent`）を毎回インターネットから取ると、毎日再デプロイするような開発環境では NAT Gateway のデータ処理料金がかさむ。ECR の Pull Through Cache を作り、タスク実行ロールにキャッシュを使う権限を付けて、キャッシュ経由で取らせた。

## タスク定義

- タスク実行ロール: Secrets Manager から API キーを読む `secretsmanager:GetSecretValue` と `kms:Decrypt`。API キーはタスク定義の `secrets` で `DD_API_KEY` に渡す
- セキュリティグループ: トレースは HTTPS でインターネットへ送るので、アウトバウンドの 443 を許可する
- アプリのコンテナ: `DD_AGENT_HOST=localhost`、`DD_SERVICE`、`DD_ENV`、`DD_VERSION`、`DD_LOGS_INJECTION=true`、`DD_RUNTIME_METRICS_ENABLED=true`、`DD_PROFILING_ENABLED=true`
- Agent のサイドカー: `ECS_FARGATE=true`、`DD_APM_ENABLED=true`、`DD_APM_NON_LOCAL_TRAFFIC=true`、`DD_DOGSTATSD_NON_LOCAL_TRAFFIC=true`、`DD_PROCESS_AGENT_ENABLED=true`。ポートは 8125（DogStatsD）と 8126（APM）。`essential: false` にして、Agent の不調でアプリが止まらないようにする

## サイドカーだけ先に出してよい

Agent のサイドカーだけを先にタスク定義へ入れて適用しても害は無い。トレーサーが無いのでトレースが送られないだけで、アプリ側の変更と切り離して段階的に出せる。

## -javaagent の差し込み位置は起動の形で変わる

| 起動の形 | 差し込む場所 |
| --- | --- |
| `java -jar` を ENTRYPOINT に直接書いている | ENTRYPOINT の引数に `-javaagent:/path/dd-java-agent.jar` を足す。ほかの JVM オプションと同じく `-jar` より前 |
| 起動シェルから呼んでいる | シェルの中の `exec java` の行に足す |
| Tomcat のイメージ | 環境変数 `CATALINA_OPTS="-javaagent:/usr/local/tomcat/dd-java-agent.jar"` で渡す |

トレーサーの jar は Dockerfile で取得した。`latest` を取るとビルドのたびに版が変わるので、再現性が要るなら版を固定した URL にする。

```dockerfile
ADD 'https://dtdg.co/latest-java-tracer' /opt/dd-java-agent.jar
```
