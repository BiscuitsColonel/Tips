# json 列に \u0000 が入っていて ->> や -> がエラーになるときの対処

json/jsonb 列に項目を詰めて NoSQL 的に使ったとき（10 万件で試した）に引っかかった点のメモ。

（2021-05 時点のメモ。検証した PostgreSQL のバージョンはメモに記録なし）

## \u0000 を含む値は取り出せない

`\u0000`（NULL 文字）を含む文字列が入った json から項目を取り出すと、次のエラーになる。

```
ERROR:  unsupported Unicode escape sequence
DETAIL:  \u0000 cannot be converted to text.
```

text に直してから `\u0000` を消して、json に戻せば取り出せる。

```sql
SELECT (regexp_replace(json::text, '\\u0000', '', 'g'))::json->'client_id' FROM t2;
```

データそのものを直さずに済ませるなら、取り出す側でこの形にする。
