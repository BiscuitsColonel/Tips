# 本番の MySQL で 1 件だけ直すとき、戻す SQL を先に作り、接続が切れても COMMIT したかを判定できるようにする

本番の MySQL のデータを 1 件だけ手で直す作業を、確実に戻せて、途中で接続が切れても状態を判定できる形にした技法。切り戻しの方針の決め方は [本番データを手で直す作業で、切り戻す条件と戻す順序を先に決めておく](../PostgreSQL/本番データを手で直す作業で、切り戻す条件と戻す順序を先に決めておく.md) にある。

## 接続のしかた

- `--skip-reconnect` を付けて繋ぐ。自動で繋ぎ直されると、セッション変数やトランザクションが消えたことに気づけない。付けておけば、切れたときにエラーのまま残るので気づける
- セッションのタイムゾーンをアプリと同じにしてから `TIMESTAMP` の列を読み書きする。`@@session.time_zone`、`NOW()`、`@@character_set_client`・`_connection`・`_results` を確かめる
- 読むだけの確認はリーダーに繋ぎ、`@@innodb_read_only = 1` を確かめてから行う

```sh
mysql --skip-reconnect --default-character-set=utf8mb4 -h <host> -u <user> -p <db>
```

```sql
SET time_zone = '+09:00';
SELECT @@session.time_zone, NOW(), CONNECTION_ID();
```

## 戻す SQL を先に作る

更新の前に、元の値へ戻す UPDATE 文を SQL で作って控えておく。WHERE に新しい値を条件として入れ、想定外の状態になった行までは戻さないようにする。対象の id は `SET @id = ...;` の 1 行だけを書き換え、その変数で対象の行を表示し直してから使う。

```sql
SET @id = 101;
SELECT CONCAT('UPDATE example_table SET status = ', QUOTE(status),
              ', updated_at = ', QUOTE(updated_at),
              ' WHERE id = ', id, ' AND status = ''DONE'';')
  FROM example_table WHERE id = @id\G
```

## 更新した印を残す

`BEGIN;` の直後に作業の時刻を変数に固定して `updated_at` に使い、あとで `updated_at = @work_start` かどうかで、今回の更新が書き込まれたかを判定する。更新者の ID はバッチと区別できる値にし、手作業の更新の目印にする。UPDATE の WHERE には旧い状態も入れ、`Rows matched: 1  Changed: 1  Warnings: 0` を確かめる。

```sql
BEGIN;
SET @work_start = CONVERT_TZ(UTC_TIMESTAMP(), '+00:00', '+09:00');
UPDATE example_table SET status = 'DONE', updated_at = @work_start, update_user_id = 9999
 WHERE id = @id AND status = 'PENDING';
```

対象の状態ごとの全体の件数を、更新前・更新後・COMMIT 後で比べ、未完了が 1 減り、完了が 1 増えたことを確かめる。

## 接続が切れたときの判定

繋いだ直後に `CONNECTION_ID()` を控えておく。繋ぎ直したら、切れた接続のトランザクションが消えるまで待つ。旧いセッションが更新途中の行のロックを持っていることがある。

```sql
SELECT trx_id FROM information_schema.innodb_trx WHERE trx_mysql_thread_id = <切れた接続の ID>;
```

空になったら全体の件数を見る。更新前と同じなら未確定なのでやり直してよい。1 ずれていれば COMMIT 済み。どちらでもなければ、報告して止める。

## そのほか

- `GROUP_CONCAT` の結果を後の手順で貼る値に使うなら、先に `SET SESSION group_concat_max_len = 1000000;` を流し、`SHOW WARNINGS;` が空（切り詰めが無い）であることを確かめる。繋ぎ直すとセッション変数は戻るので、設定し直す
- JSON の列は `col->>'$.path'`、`JSON_VALID(col)`、`CHAR_LENGTH(col->>'$.path')` で中身を確かめる。JSON が壊れていると `ERROR 3141` になる
- 後続の処理を進めるバッチは、対象の状態だけを処理する入力で手動実行し、ログに出る対象件数が事前に数えた件数と一致するかを見る。定時起動と重ならないこと、実行中のものが無いことを先に確かめる
- 戻せる範囲を手順に書いておく。バッチを流したあとは状態の遷移や関連行の作成が進むので、SQL では戻せず、前へ進める対処になる
