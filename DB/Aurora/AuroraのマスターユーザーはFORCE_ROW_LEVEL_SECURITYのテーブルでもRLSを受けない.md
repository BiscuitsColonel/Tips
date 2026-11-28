# Aurora PostgreSQL のマスターユーザーは、FORCE ROW LEVEL SECURITY のテーブルでも RLS を受けない

Row Level Security（RLS）でテナントを分けている Aurora PostgreSQL で、マスターユーザーにはポリシーが効かないと分かったときの実測と、その後に組み直したロールの形のメモ。

（Aurora PostgreSQL 18 と、素の PostgreSQL 18 で検証）

## 実測

`ENABLE` と `FORCE ROW LEVEL SECURITY` を付けたテーブルに、セッション変数（例: `app.current_tenant`）の値でテナントを絞るポリシーを張る。どのテナントにも当たらない値をセッション変数に入れてから件数を数えると、マスターユーザーの接続だけが全行を返した。

| 確かめた項目 | アプリのロールで接続 | マスターユーザーで接続 |
| --- | --- | --- |
| 件数（当たらないテナントの値で） | 0 | 全行 |
| `row_security_active()` の結果 | 真 | 偽 |
| GUC の `row_security` | 有効 | 有効 |
| `pg_roles` の `rolsuper` と `rolbypassrls` | どちらも偽 | どちらも偽 |
| テーブルを所有しているか | いいえ | はい |
| 他ロールへの所属 | 無し | `rds_superuser` など（所属先も superuser・BYPASSRLS ではない） |

比較のため、素の PostgreSQL 18 で superuser でも BYPASSRLS でもない所有者を作り、全行を隠すポリシーの下で数えると 0 件だった。つまり素の PostgreSQL では、FORCE を付けたテーブルの所有者もポリシーを受ける。2つの接続の差は所有者かどうかと `rds_superuser` 系への所属しかないので、Aurora が `rds_superuser` を特別に扱っているのが理由と見ている。所属していれば誰でもそうなるのか、マスターに限るのかは分けて試していない。[rds_superuser ロールの AWS の説明](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Appendix.PostgreSQL.CommonDBATasks.Roles.rds_superuser.html)は RLS に触れていない（2026-10 時点）。

## RLS を受けるかは属性でなく `row_security_active()` で判定する

`pg_roles` の `rolsuper`・`rolbypassrls` だけで「バイパスしない」と判断すると、この挙動を見逃す。CD とアプリ起動時の検査は、RLS を掛けたテーブルを1つ決めて次の式で判定する。

```sql
SELECT CASE
         WHEN to_regclass('public.example_table') IS NULL
           -- テーブルがまだ無い初回だけ属性で代える。rds_superuser への所属も偽にする
           THEN 'attr:' || (NOT (r.rolsuper OR r.rolbypassrls
                 OR COALESCE((SELECT pg_has_role(r.oid, s.oid, 'MEMBER')
                              FROM pg_roles s WHERE s.rolname = 'rds_superuser'), false)))::text
         ELSE row_security_active('public.example_table')::text
       END
  FROM pg_roles r WHERE r.rolname = current_user;
```

素の PostgreSQL（ローカル・CI）には `rds_superuser` が無い。名前を渡して `pg_has_role` を呼ぶと「role does not exist」で判定ごと落ちるので、`pg_roles` から oid を引き、無ければ偽にしている。

## マスターで繋いでいると見えなくなること

- マイグレーションをマスターで流すと、RLS の対象テーブルへ書くマイグレーションがテナントの束縛を忘れても通ってしまう。RLS を受ける所有者の環境に出すと、INSERT は落ち、UPDATE・DELETE は黙って 0 件になる（[RLS の下で行を書くマイグレーションは束縛漏れでも黙って通る](../PostgreSQL/RLSの下で行を書くマイグレーションは束縛漏れでも黙って通る.md)）
- マスターで繋いだ接続には、RLS の層が丸ごと効かない
- DB のログに RLS 違反のエラーが1件も無くても、束縛漏れが無かったとは言えない。マイグレーションを流すマスターに RLS が掛からなかっただけのこともある

## 組み直したロールの形

| ロール | 属性 | 使う者 |
| --- | --- | --- |
| マスター | Aurora が作るまま | 人がロールを作る・パスワードを変えるときだけ |
| テーブル所有者（migrator） | ログインでき、ロールは作れるが、superuser・BYPASSRLS・REPLICATION は持たない。全データを読み書きできる定義済みロールや `rds_superuser` にも所属させない | マイグレーションを流す CD だけ |
| アプリ用・バッチ用 | `NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`。どのロールのメンバーにもしない | アプリ・バッチ |

- アプリ用ロールをどのロールのメンバーにもしないのは、`SET ROLE` で所有者になれる経路を残さないためである。ロールを作る SQL は `pg_auth_members` を見て、所属があれば止める
- アプリは起動時に、superuser・`BYPASSRLS`・所有者（とそのメンバー）・`CREATEROLE` のロールで繋いでいたら起動を止める。手元の開発環境だけ例外にした
- 手作業でマスターから引くクエリでは、テナント条件を自分で `WHERE` に書く。RLS の効き方を確かめるときは、アプリ用ロールで繋ぐ

## マスターが持っていた所有権を移した順序

稼働中の環境で、マスターが所有していたテーブルを所有者ロールへ移すときの順序。

1. マイグレーションを流す CD を止める。移している途中でマスターがマイグレーションを流すと、新しいテーブルをマスターが所有する
2. 作業前の状態を控える。`public` スキーマの所有者（戻すときに要る）、`relowner` ごとの件数、`relrowsecurity`・`relforcerowsecurity` の件数、ポリシーの件数、アプリ用ロールの権限の件数、`pg_extension`（拡張の持ち物は移せない）
3. 所有者ロールを作る。マスターを所有者ロールのメンバー（`WITH INHERIT TRUE, SET TRUE`）にする。`ALTER ... OWNER TO` と、戻すときの `REASSIGN OWNED` がこれを要る
4. 所有権を1つの DO ブロックで移す。短い `lock_timeout` を付けて流す。所有者の変更はテーブルごとに最も強いロックを取り、トランザクションが終わるまで放さないので、アプリの長いトランザクションとぶつかったら待ち続けずに諦めさせる。DO ブロックなので、落ちれば何も変わらない
5. 所有者ロールで繋ぎ、RLS 対象の全テーブルで `row_security_active()` が真であることを見る。続けて 2 のクエリを流し直し、`relowner` 以外の件数が変わっていないことを見る
6. CD が繋ぐユーザーを所有者ロールへ切り替える

テーブルと関数を移すと、インデックスと列のシーケンスは一緒に移る。RLS のポリシー・`ENABLE`・`FORCE` はテーブルの属性なので、所有者を移しても変わらない。アプリ用ロールへの `GRANT` は残り、付与者が新しい所有者に書き換わる。

## PostgreSQL 16 以降のロール操作で引っかかった点

- 非 superuser は `SUPERUSER` を変えられず、`BYPASSRLS`・`REPLICATION` は自分が持っているときしか変えられない（[ALTER ROLE](https://www.postgresql.org/docs/16/sql-alterrole.html)）。Aurora のマスターは superuser ではないので、誤って付いた属性を外すこともできない。ロールを作る SQL は属性を確かめて、外れていれば止める形にし、作り直しは人が行う
- `CREATEROLE` を持つロールが既存のロールの属性（`LOGIN` など）を変えるには、対象への `ADMIN OPTION` が要る（同じ文書）。マスターが作った既存のアプリ用ロールには、所有者ロールへ `WITH ADMIN TRUE, INHERIT FALSE, SET FALSE` で付けた。INHERIT・SET を付けないのは、所有者がアプリ用ロールの権限で動く経路を作らないためである
- `ALTER DEFAULT PRIVILEGES FOR ROLE <ロール>` は、そのロールが作るテーブルにだけ掛かる。マスターのまま流すとマスターが作るテーブル向けになり、以後マイグレーションが作るテーブルにアプリの権限が付かない。気づくのは次にテーブルを足したときになる。権限を付ける SQL はマスターで繋いで `SET ROLE <所有者>` してから流し、SQL の中で「`flyway_schema_history` の所有者として流しているか」を確かめて、違えば止める
