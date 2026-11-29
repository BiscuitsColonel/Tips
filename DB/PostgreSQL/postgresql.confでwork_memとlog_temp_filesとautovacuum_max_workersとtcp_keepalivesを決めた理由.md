# postgresql.conf で work_mem・log_temp_files・autovacuum_max_workers・tcp_keepalives を決めた理由

PostgreSQL サーバー構築時に、デフォルトのままにしないほうがよい設定のうち、「なぜその値か」を残しておくメモ。パラメーターの意味は [公式ドキュメント](https://www.postgresql.org/docs/current/runtime-config.html) を見る。

（2021-06 時点のメモ。元メモに対象バージョンの記載は無く、PostgreSQL 11 以降向き）

| 設定 | 目安と理由 |
| --- | --- |
| `work_mem` | 最初は 32MB 程度から始めて、`log_temp_files` のログを見ながら倍々に増やす。実行計画の sort に `Disk` と出ていたら足りない。上限の目安は (物理メモリ − `shared_buffers`) ÷ `max_connections` |
| `log_temp_files` | 0 にする。メモリに載り切らなかった一時ファイルを全部知りたい（1MB などで切ると、あと少しで載り切らなかったものを取りこぼす） |
| `autovacuum_max_workers` | 大きなテーブル（DB サイズの 20% 超）の数 + 1 |
| `tcp_keepalives_idle` / `interval` / `count` | アプリが落ちた、ネットワークが切れたなどで、DB 側にプロセスが残り接続数が上限に達する／ロングトランザクションになるのを防ぐ。60 / 5 / 6 で約 1 分半で除去できる（デフォルトは 7200 / 75 / 9） |
