# 世代の違う論理ダンプを使い捨ての PostgreSQL にまとめて戻し、postgres_fdw で横断検索する

時点の違う pg_dump のファイル（gzip 済みで 1 件 0.7〜6 GB、17 件）を全部戻して、すべての時点をまたいで SQL で調べる必要があった。使い捨ての PostgreSQL にダンプごとの DB として戻し、1 つの DB から postgres_fdw で横断した。

## 環境と所要時間

EC2 の t3.2xlarge に gp2 の 2048 GiB を付けた。17 件を全部戻すのに約 24 時間かかった。期間が重なるダンプは戻す対象から外すと、時間を減らせる。

## 使い捨て前提の高速ロードの設定

障害でデータを失っても作り直せばよいので、耐久性を捨てて速さを取った。

```text
fsync = off
synchronous_commit = off
shared_buffers = 8GB
wal_level = minimal
max_wal_senders = 0      # wal_level=minimal にするには 0 が要る
max_wal_size = 100GB
min_wal_size = 100GB
```

## 戻し方

ダンプごとに、解凍して、ダンプの名前で `CREATE DATABASE` し、`psql -f` で流す。ダンプごとの所要時間をファイルに書き出しておくと、全体の進み具合と残り時間が読める。長いので nohup でバックグラウンドに回した。

```sh
for f in /data/dumps/*.sql.gz; do
  db=$(basename "$f" .sql.gz)
  start=$(date +%s)
  gunzip -c "$f" > "/data/work/$db.sql"
  psql -c "CREATE DATABASE \"$db\""
  psql -d "$db" -f "/data/work/$db.sql" > "/data/log/$db.log" 2>&1
  echo "$db $(( $(date +%s) - start ))s" >> /data/log/elapsed.txt
done
```

## 横断用の DB

横断用の DB に postgres_fdw を入れ、ダンプごとにスキーマ・SERVER・USER MAPPING を作って、外部テーブルを取り込んだ。

```sql
CREATE EXTENSION postgres_fdw;

CREATE SCHEMA "dump_202301";
CREATE SERVER "dump_202301" FOREIGN DATA WRAPPER postgres_fdw
  OPTIONS (host 'localhost', dbname 'dump_202301', use_remote_estimate 'true');
CREATE USER MAPPING FOR CURRENT_USER SERVER "dump_202301"
  OPTIONS (user 'postgres', password '<password>');
IMPORT FOREIGN SCHEMA public FROM SERVER "dump_202301" INTO "dump_202301";
```

調べたい SQL のテーブル名を `"dump_202301".orders` のようにスキーマ付きに書き換え、ダンプの数だけ `UNION ALL` でつないで流した。

## 結果の後始末

- `psql -A -F','` で CSV の形に出す
- 時点をまたいで同じ行が何度も出るので、先頭のキーで重複を除く（`sort | awk -F, '!a[$1]++'`）
- 末尾の `(N rows)` の行と、nohup が出す `nohup: ignoring input` の行を消す

PostgreSQL のバイナリの版と、環境変数で指しているインストール先の版がずれていないかも確かめる。ずれていると、思っていない版の psql や pg_restore を使うことになる。
