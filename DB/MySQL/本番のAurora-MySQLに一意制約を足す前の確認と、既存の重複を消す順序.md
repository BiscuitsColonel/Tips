# 本番の Aurora MySQL に一意制約を足す前の確認と、既存の重複を消す順序

本番の Aurora MySQL に一意制約を足すマイグレーションの直前にした確認と、既存の重複行を消すときに効いた手順。

## 接続先と待ちの確認

- Aurora のインスタンス名の番号（`-1`・`-2`）は、ライターとリーダーの役割とは関係が無く、フェイルオーバーで入れ替わる。書き込み先かどうかは `@@innodb_read_only` が 0 であることで確かめ、1 ならもう一方に繋ぎ直す
- `ALTER TABLE` は始めるときにメタデータロックを取るので、長いトランザクションがあると待たされ、後ろのクエリも詰まる。`information_schema.innodb_trx` が 0 行であることを先に確かめる。メンテナンス画面に切り替えても、切り替える前から開いている接続は止まらない。残っている接続は自分の判断で kill せず、判断を仰ぐ

```sql
SELECT @@hostname, @@innodb_read_only;
SELECT trx_id, trx_started, trx_mysql_thread_id FROM information_schema.innodb_trx;
```

## Flyway の確認に旧い版番号も入れる

適用済みの件数が期待どおり、`success = 0` の履歴が無い、適用する版が未適用、に加えて、リネームする前の旧い版番号も未適用であることを確かめる。同じ DDL が旧い番号で適用済みだと、新しい番号で流したときに `ERROR 1061 Duplicate key name` になる。1 つでも外れたら、リリースのタグを push しない。

## 重複の消し方

1. グループごとに最小の id を残し、後から入った行を消す方針にする
2. 消す行を一時テーブルに入れて確定し、入った件数が事前に数えた余剰の行数と一致することを確かめる。消す行と残す行の `created_at` が数秒以内で、論理削除のフラグが同じ（同じ操作の二重登録とみなせる）ことも見る
3. 子テーブルの削除件数を、消す前に数えて期待値にしておく。消したあとの再集計は親の重複しか見ないので、子の消し漏れ・消し過ぎはこの期待値でしか確かめられない
4. 消す行を確定してから `START TRANSACTION` する。トランザクションを開いたまま人が考えると、事前に除いたはずの長いトランザクションを自分で作ることになる
5. 子 → 親の順に DELETE し、影響行数が期待値と一致し、COMMIT 前の再集計で重複が 0 なら COMMIT する。そうでなければ ROLLBACK してリリースを止める

```sql
CREATE TEMPORARY TABLE tmp_dup (delete_id BIGINT PRIMARY KEY, keep_id BIGINT NOT NULL);
```

MySQL では、1 つのクエリの中で同じ TEMPORARY TABLE を 2 回以上参照できない（`ERROR 1137 Can't reopen table`）。子テーブルの件数の確認を `UNION ALL` でまとめず、1 文ずつ流す。TEMPORARY TABLE を作る権限（`CREATE TEMPORARY TABLES`）があるかは、リハーサルの時点で `SHOW GRANTS` で確かめておく。

## 適用後

`information_schema.STATISTICS` で、一意索引の列と順序、`NON_UNIQUE = 0` を確かめる。DDL が途中で止まっていないかの確認も兼ねる。
