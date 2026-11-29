# CloudWatch Logs を Firehose と Lambda で加工して S3 へ出力する（gzip の扱い）

（2021-06 時点のメモ）CloudWatch Logs のログを、不要な行を除いて整形し、S3 に溜める構成。Firehose の変換用 Lambda で gzip を展開して、また圧縮して返す必要がある点が肝。

## 構成

CloudWatch Logs（サブスクリプションフィルター）→ Kinesis Data Firehose（Direct PUT、Lambda で変換）→ S3

- サブスクリプションフィルターに渡されるログは、Firehose の時点でもう gzip 圧縮されている。変換用 Lambda は、`data` を Base64 でデコードしたあと gzip を展開してから中身（`logEvents`）を読む
- 変換結果は、Lambda で gzip 圧縮して Base64 で返す
- Firehose の S3 配信設定で gzip 圧縮を選んでも、拡張子が `.gz` になるだけで中身は圧縮されなかった。CloudWatch Logs 側の gzip との二重圧縮を避ける挙動と思われるが、理由は未確認。圧縮は Lambda の中で行う
- 変換の Lambda のタイムアウトは 1 分にしてある（既定の 3 秒では、レコードが多いと足りなくなる）
