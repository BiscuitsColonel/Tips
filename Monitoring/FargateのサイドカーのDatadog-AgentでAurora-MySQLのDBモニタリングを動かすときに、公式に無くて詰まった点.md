# Fargate のサイドカーの Datadog Agent で Aurora MySQL の DB モニタリングを動かすときに、公式に無くて詰まった点

Datadog の Database Monitoring（DBM）を、ECS Fargate のタスクにサイドカーで入れた Agent から Aurora MySQL に向けて動かした。公式ドキュメントは EC2 やクラスタ型の Agent を前提にした書き方が多く、Fargate のサイドカーで動かす形はサポートへの問い合わせと実機で埋めた。

## Aurora MySQL 側の前提

- `performance_schema_max_digest_length` と `performance_schema_max_sql_text_length` は既定が 1024 で、1024 文字を超えるクエリは集まらない。両方を 4096 にそろえ、DB パラメータグループで設定する
- `events_statements_history_long` の consumer は既定で無効。UPDATE で有効にもできるが一時的で、恒久的にするならパラメータグループで設定する

監視用ユーザーの作成、権限、`explain_statement` などのプロシージャは公式の手順どおりでよかった。

## Fargate のサイドカーでの設定

Agent コンテナの `dockerLabels` に mysql チェックを書く。パスワードなどは Secrets Manager から Agent コンテナの `secrets` で環境変数に入れ、ラベルから `%%env_変数名%%` で参照できた。

```json
"dockerLabels": {
  "com.datadoghq.ad.check_names": "[\"mysql\"]",
  "com.datadoghq.ad.init_configs": "[{}]",
  "com.datadoghq.ad.instances": "[{\"dbm\": true, \"host\": \"%%env_DB_HOST%%\", \"port\": \"%%env_DB_PORT%%\", \"username\": \"%%env_DATADOG_DB_USER%%\", \"password\": \"%%env_DATADOG_DB_PASSWORD%%\", \"tags\": [\"env:dev\", \"service:example-mysql\"]}]"
}
```

サポートからは `DD_DATABASE_MONITORING_AUTODISCOVERY_AURORA_ENABLED` と `..._REGION` の設定も案内された。ただ、`dockerLabels` に書いていればこの 2 つを外しても DBM のデータは届いた。RDS の Describe 系の IAM 権限が要るのは、自動検出を使う場合だと考えている（確かめてはいない）。

サポートの回答では、1 つの DB インスタンスを見る Agent は 1 つにする。複数の Agent が同じ DB を見ると重複して報告されるため、同じ DB を使う他の ECS サービスには DBM の設定を入れない。1 つの Agent で見るのは 10 インスタンスまでが推奨で、料金は監視するホスト数で決まる。

## 「Calling Services」が空のままになる

DBM の画面で、その DB を呼んでいるサービスの一覧（Calling Services）が空のままだった。アプリ側に `DD_SERVICE`・`DD_ENV`・`DD_VERSION` を入れても出なかった。

出るようになったのは次の 2 つを入れたときだった。

- 同じ DB にクエリを投げる全サービスのアプリ側に、環境変数 `DD_DBM_PROPAGATION_MODE=full` を入れる
- Agent の `instances` の `tags` で、`env` をアプリと同じ値にし、`service` を、アプリの `DD_SERVICE_MAPPING` で DB に付けたサービス名と同じにする

2 つのうちどちらが効いたのかは切り分けていない。両方を入れた状態で出た。
