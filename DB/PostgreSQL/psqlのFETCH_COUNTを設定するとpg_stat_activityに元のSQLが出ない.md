# psql の FETCH_COUNT を設定すると pg_stat_activity に元の SQL が出ない

長く走っている SQL を pg_stat_activity で探して止めるときに、psql 側の設定で元の SQL が見えなくなった。その挙動と、止めるときに使った SQL を残す。

## FETCH_COUNT を使うとカーソル経由になる

psql で `\set FETCH_COUNT 10000` のように設定してから SELECT を流すと、psql は内部でカーソルを作り、結果を少しずつ取ってくる。このとき別のセッションから pg_stat_activity を見ると、`query` 列には元の SELECT ではなく次の文が出ていた。

```text
FETCH FORWARD 10000 FROM _psql_cursor
```

カーソルの元になった SELECT は、pg_stat_activity からは確かめられなかった。重い SQL をあとで特定したい場面では、FETCH_COUNT を使わずに流すか、流す前に SQL を手元に記録しておく。

## 止めるときの SQL

利用者名と開始からの経過時間で絞って、対象を見てから止める。

```sql
-- 1 分以上前に始まった app_user のクエリを見る
SELECT pid, query_start, state, usename, query
  FROM pg_stat_activity
 WHERE usename = 'app_user'
   AND query_start <= now() - interval '1 minutes';

-- 10 分以上前に始まったものを止める
SELECT pg_terminate_backend(pid)
  FROM pg_stat_activity
 WHERE usename = 'app_user'
   AND query_start <= now() - interval '10 minutes';
```

`pg_cancel_backend` は実行中のクエリだけを取り消し、`pg_terminate_backend` はセッションごと切る（[System Administration Functions](https://www.postgresql.org/docs/current/functions-admin.html)、2026-11-29 確認）。先に `pg_cancel_backend` を試し、効かないときにセッションを切る順にすると、接続を張り直す側の影響が小さい。
