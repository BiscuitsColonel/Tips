# Aurora PostgreSQL で pgaudit と auto_explain を入れたときに、標準の SQL ログを止めてログの二重出力と量を減らしたパラメータ

Aurora PostgreSQL に監査ログ（pgaudit）とスロークエリの実行計画（auto_explain）を入れたとき、PostgreSQL 標準の SQL ログと役割が重なり、同じ SQL が何度もログに出ていた。どれをどこに出すかを決め直したときのパラメータと理由を残す。CloudWatch Logs へのログの取り込み量がそのまま費用になるので、後から量を減らした変更も書く。

## 実行した SQL とスロークエリを、どのしくみに任せるか

| パラメータ | 変更前 | 変更後 | 理由 |
| --- | --- | --- | --- |
| `log_statement` | `all` | `none` | 実行した SQL は pgaudit で残すので、標準のログと二重になる |
| `log_min_duration_statement` | `1000` | `-1` | 遅い SQL は auto_explain が実行計画つきで出すので、SQL 文だけのログは要らない |
| `shared_preload_libraries` | `pgaudit,pg_stat_statements` | 左に `auto_explain`・`pg_hint_plan` を足す | 読み込みに再起動が要る |
| `auto_explain.log_min_duration` | `-1` | `1000`、のちに `5000` | スロークエリとみなす閾値 |
| `auto_explain.log_analyze`・`log_buffers`・`log_verbose` | `0` | `1` | 推定ではなく実際に流れた計画と、バッファの使い方まで見る |
| `log_temp_files` | `-1` | `0` | `work_mem` に載り切らなかった一時ファイルを全部知る |
| `log_lock_waits` | `0` | `1` | `deadlock_timeout` を超えて待ったロックを残す |
| `random_page_cost` | `4` | `1.1` | ストレージが SSD 相当なので、ランダム読みを高く見積もりすぎない |

`log_temp_files` と `work_mem` の決め方は [postgresql.conf で work_mem・log_temp_files・autovacuum_max_workers・tcp_keepalives を決めた理由](postgresql.confでwork_memとlog_temp_filesとautovacuum_max_workersとtcp_keepalivesを決めた理由.md) にある。

`auto_explain.log_analyze` を有効にすると、閾値を超えなかった SQL も含めて実行計画のノードごとに時間を計るので、そのぶん負荷が増える。

補足（PostgreSQL の公式ドキュメントで確認）: `auto_explain.log_analyze` が on のときは、ログに出るかどうかにかかわらず全部の文でノードごとの計時が行われ、性能に大きく響くことがある。`auto_explain.log_timing` を off にすると計時の負荷を減らせる。
出典（2026-11-29 確認）: https://www.postgresql.org/docs/current/auto-explain.html

## ログの量を減らした変更

運用を始めてからログの取り込み量が多く、費用がかかっていたので、次を足した。

| パラメータ | 値 | 効果 |
| --- | --- | --- |
| `pgaudit.log_catalog` | `0` | `pg_catalog` だけを読む SQL を監査ログから外す。psql や GUI のクライアントが裏で流すカタログの問い合わせが大量に出ていた |
| `pgaudit.log_statement_once` | `1` | 1 つの文から複数の監査ログが出るとき、SQL 文と値は最初の 1 件にだけ書く |
| `auto_explain.log_min_duration` | `1000` → `5000` | 1 秒台の SQL の実行計画まで残すと量が多すぎた |

`log_statement_once` を有効にすると、2 件目以降のログだけを見ても SQL 文が分からない。同じプロセス ID と文番号の最初の行を探して読む前提になる。

補足（pgaudit の README で確認）: `pgaudit.log_catalog` の既定は `on` で、`off` にすると psql や pgAdmin のようにカタログを多く読むツールのログが減る。`pgaudit.log_statement_once` の既定は `off`。
出典（2026-11-29 確認）: https://github.com/pgaudit/pgaudit/blob/main/README.md

## 適用のしかた

Aurora にはクラスターのパラメータグループとインスタンスのパラメータグループがあり、インスタンス側に書いた値でクラスター側の値を上書きできる。量を減らす変更は、両方に同じ値を書いてそろえた。どちらか一方だけを変えると、変えたつもりの値が効いていないことがある。

補足（AWS の公式ドキュメントで確認）: クラスターのパラメータグループが全インスタンスの既定値を決め、一部のパラメータはインスタンスごとの DB パラメータグループで上書きできる。
出典（2026-11-29 確認）: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-serverless-v2.setting-capacity.html

`shared_preload_libraries` の変更は再起動が要るので、パラメータグループだけ先に書き換えて再起動はせず、数週間後のスペック変更（新しいクラスのリーダーを足してフェイルオーバーする手順）と同じ機会に効かせた。新しいインスタンスは起動の時点でパラメータグループの値を読むので、別に再起動の時間を取らずに済むと考えた（推定）。
