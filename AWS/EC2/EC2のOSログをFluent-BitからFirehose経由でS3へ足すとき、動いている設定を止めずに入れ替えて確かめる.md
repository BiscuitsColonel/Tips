# EC2 の OS ログを Fluent Bit から Firehose 経由で S3 へ足すとき、動いている設定を止めずに入れ替えて確かめる

アプリのログをすでに Fluent Bit で送っている EC2 に、`/var/log/secure`・`/var/log/messages`・`/var/log/audit/audit.log` とセキュリティエージェントのログを足し、Firehose から S3 に入れて Athena で引けるようにしたときの手順の勘所。stg で入れたものを本番へ写した。

## 設定は作業用のディレクトリで組み立て、差分と文法を見てから置く

設定は git の内容を固めてサーバーに運び、`/etc/fluent-bit` には触らずに作業用のディレクトリで組み立てた。動いている Fluent Bit には影響しない。

1. stg の値（配信ストリーム名・ホスト名）を本番の値に置き換え、置き換え漏れの数を数える。コメント行を除いて 0 であることを見る
2. 今の設定との差分が、足すファイル2つと `@INCLUDE` の行だけであることを `diff` で見る
3. `--dry-run` で文法を確かめる。1つでも想定と違えば、何も変えていないので、そこで止める

```sh
grep -v '^ *#' fluent-bit.conf conf.d/*.conf | grep -c 'stg-'
diff -r /etc/fluent-bit/conf.d conf.d; diff /etc/fluent-bit/fluent-bit.conf fluent-bit.conf
/opt/fluent-bit/bin/fluent-bit -c ./fluent-bit.conf --dry-run 2>&1 | tail -1
```

置く前に `/etc/fluent-bit` を丸ごと退避する。作業をやり直したときに最初の退避を上書きしないよう、退避先が無いときだけコピーする。

```sh
B=/tmp/fluent-bit.bak && { test -e "$B" || cp -a /etc/fluent-bit "$B"; }
```

## 入れたあとに見ること

- 再起動した時刻を控え、その時刻以降の Fluent Bit のログに、Firehose への送信のエラーが無いこと
- Athena で、足した種類ごとに今日のパーティションに行があり、ホスト名が本番のものであること。初回は各ファイルを先頭から送るので、件数には過去の行も入る
- 中身が空のログファイル（エラーログなど）は、0 件でよい

## インスタンスロールのポリシーを付け替えたら、エージェントのメトリクスが届くかを見る

同じ作業で、インスタンスロールの `CloudWatchAgentAdminPolicy` を `CloudWatchAgentServerPolicy` に付け替えた。Admin の方はエージェントの設定を Parameter Store に作って保存する権限まで持ち、設定を読んでメトリクスとログを送るだけのサーバーには Server の方で足りる（[How do I upload my Windows logs to CloudWatch?](https://repost.aws/knowledge-center/cloudwatch-upload-windows-logs)、2026-11-29 確認）。付け替えたあと、CloudWatch Agent のメトリクス（`mem_used_percent` など）の直近5分のデータ点が1以上あることと、Run Command の出力を CloudWatch Logs に送っている処理が止まっていないことを確かめた。
