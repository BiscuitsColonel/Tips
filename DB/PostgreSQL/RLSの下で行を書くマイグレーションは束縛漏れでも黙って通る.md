# RLS の下で行を書くマイグレーションは、テナントの束縛を忘れても黙って通る

セッション変数でテナントを絞る Row Level Security（RLS）を `FORCE` で掛けた PostgreSQL で、マイグレーションや手作業の SQL が既存の行を書くときの落とし穴と、それを `build` で落とすために置いた検査のメモ。

（PostgreSQL 18 と Aurora PostgreSQL 18 で検証。マイグレーションは Flyway）

## 文の種類で現れ方が違う

ポリシーは `USING (tenant_id = current_setting('app.current_tenant', true)::bigint OR current_setting('app.scope', true) = 'ADMIN')` のような形で、管理者スコープを束縛すると全行に届く。Flyway は所有者で自分の接続を作るので、アプリが接続ごとに束縛する仕組みを通らず、セッション変数は未設定のまま流れる。`NOBYPASSRLS` の所有者で流したときの実測は次のとおり。

| 文 | 束縛なし | 束縛あり |
| --- | --- | --- |
| `INSERT` | 新しい行がポリシーに反するというエラー | 成功 |
| `UPDATE` | `UPDATE 0`（エラーにならない） | `UPDATE 1` |
| `DELETE` | `DELETE 0`（エラーにならない） | 対象行を消す |

危ないのは UPDATE と DELETE である。`USING` で対象が 0 行に絞られるだけなので正常に終わり、backfill が1行も当たらないまま `flyway_schema_history` に「適用済み」として残る。次に誰かが実データを見るまで気づけない。

繋いだロールに RLS が掛からない（superuser、`BYPASSRLS` を持つ、Aurora のマスター）なら、束縛を忘れても全行が対象になり、そのまま成功する。ローカルや CI を superuser で流して通ったことは、束縛が要らない根拠にならない（[Aurora のマスターは RLS を受けない](../Aurora/AuroraのマスターユーザーはFORCE_ROW_LEVEL_SECURITYのテーブルでもRLSを受けない.md)）。

## 件数の突き合わせだけでは素通りを見分けられない

「対象を数えてから UPDATE し、件数が合わなければ止める」形にしても、束縛を忘れていれば数える SELECT も RLS で 0 件になり、0 = 0 で通ってしまう。

歯止めになったのは、RLS の書き換えを通らない検証である。`SET NOT NULL` と `ADD CONSTRAINT ... CHECK` は、既存の全行を RLS と無関係に検査する。たとえば列を変換して移すマイグレーションでは、次の3つを重ねた。

```sql
SET LOCAL app.scope = 'ADMIN';

-- (a) 数えた件数と書いた件数を突き合わせる（束縛があるときの取りこぼしを見る）
-- (b) 書き換えた列を NOT NULL にする（束縛が漏れて残った行があれば、ここで落ちる）
ALTER TABLE example_items ALTER COLUMN new_col SET NOT NULL;
-- (c) 移した元の列が全行 NULL であることを CHECK で縛る（同上。以後の書き込みも拒む）
ALTER TABLE example_items ADD CONSTRAINT ck_example_items_moved CHECK (old_col IS NULL);
```

PostgreSQL 18 で試すと、FORCE を付けて全行を隠すポリシーを張ったテーブルでは、superuser でない所有者が数えても 0 件に見えるが、条件に反する行があれば CHECK 制約の追加はその行を見つけてエラーになる。したがって「RLS で既存の行が見えないので、CHECK を足すマイグレーションにも束縛が要る」と考えるのは誤りで、束縛が要るのは行を書き換えるマイグレーションに限られ、DDL だけなら要らない。

件数の照合を DO ブロックで書いたマイグレーションでは、先頭の `SET LOCAL` に加えて、DO ブロックの中でも `set_config('app.scope', 'ADMIN', true)` で束縛していた。

## build で落とす検査を2つ置いた

INSERT の束縛漏れと、UPDATE・DELETE の束縛漏れは、別の方法で捕まえる。

1. **RLS を受ける所有者でマイグレーションを流すテスト。** テスト用の DB に `NOSUPERUSER NOBYPASSRLS` の所有者を作り、環境別の seed も混ぜて Flyway を最初から流す。束縛を忘れた INSERT はここで落ちる
2. **マイグレーションの本文を文字列で見るテスト。** 行を書く最初の文より前に `SET LOCAL app.scope` か `set_config('app.scope', …)` があるかを見る。UPDATE・DELETE は流しても 0 件で通るので、文字列で見るしかなかった。RLS の無いテーブルへの書き込みは、テストの許可リストに載せて通す

束縛した UPDATE が想定どおりの件数に当たったかは、この2つでは分からない。適用後に件数を確かめる手順を別に持つ必要がある。

あわせて、本番に近い環境のマイグレーションも RLS を受ける所有者で流す。CD はマイグレーションの前に所有者の `row_security_active()` を確かめ、偽ならデプロイを止める。

## 手作業の SQL でも同じことが起きる

運用で踏み台から流す修正の SQL も、RLS を受けるロールで流し、先頭で束縛する。束縛を忘れた UPDATE は 0 件になり、数えた件数と書いた件数の食い違いで気づける。RLS を受けないマスターで流すと、束縛を忘れても全テナントの行に当たり、間違いに気づけない。
