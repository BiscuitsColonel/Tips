# psql の FETCH_COUNT を設定すると pg_stat_activity に元の SQL が出ない

長く走っている SQL を pg_stat_activity で探して止めるときに、psql 側の設定で元の SQL が見えなくなった。その挙動を残す。

## FETCH_COUNT を使うとカーソル経由になる

psql で `\set FETCH_COUNT 10000` のように設定してから SELECT を流すと、psql は内部でカーソルを作り、結果を少しずつ取ってくる。このとき別のセッションから pg_stat_activity を見ると、`query` 列には元の SELECT ではなく次の文が出ていた。

```text
FETCH FORWARD 10000 FROM _psql_cursor
```

カーソルの元になった SELECT は、pg_stat_activity からは確かめられなかった。重い SQL をあとで特定したい場面では、FETCH_COUNT を使わずに流すか、流す前に SQL を手元に記録しておく。
