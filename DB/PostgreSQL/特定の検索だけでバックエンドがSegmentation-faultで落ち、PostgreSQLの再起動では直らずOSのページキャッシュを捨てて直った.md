# 特定の検索だけでバックエンドが Segmentation fault で落ち、PostgreSQL の再起動では直らず OS のページキャッシュを捨てて直った

PostgreSQL 9 系のテスト環境で、あるテーブルを特定のキー値で検索したときだけバックエンドが落ちた。PostgreSQL を再起動しても直らなかったのが、OS のページキャッシュを捨てたら直った。原因は分かっていないが、切り分けの順として残す。

## 起きたこと

- 特定のキー値で検索すると、バックエンドが `signal 11: Segmentation fault` で落ちた。そのたびに postmaster が全セッションを終わらせ、クラッシュリカバリに入った
- アプリ側では `PSQLException: An I/O error occurred while sending to the backend`（原因は `EOFException`）になった
- 同じテーブルの全件の SELECT や、別のキー値での同じ SQL は成功した
- つないでいるアプリの再起動でも、PostgreSQL の再起動でも直らなかった

## 直った手順

1. つないでいるアプリを全部止める
2. PostgreSQL を止める
3. `free` でキャッシュの量を見る
4. OS のページキャッシュを捨てる
5. `free` でキャッシュが減ったことを確かめる
6. PostgreSQL を起動し、アプリを起動する

```sh
sync
echo 3 > /proc/sys/vm/drop_caches
```

## 考えたこと

PostgreSQL を再起動して捨てられるのは共有バッファだけで、OS のページキャッシュは残る。キャッシュの上にあった壊れたページを読み続けていたと推定した。PostgreSQL の不具合の可能性も挙がったが、根本の原因は突き止めていない。

同じことがもう一度起きるなら、キャッシュを捨てて済ませず、メモリやストレージの故障と、データファイルの破損を疑って調べる。
