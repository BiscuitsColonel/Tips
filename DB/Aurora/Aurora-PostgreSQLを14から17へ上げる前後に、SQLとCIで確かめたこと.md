# Aurora PostgreSQL を 14 から 17 へ上げる前後に、SQL と CI で確かめたこと

Aurora PostgreSQL のメジャーバージョンを 14 から 17 へ上げるときに、作業の前後で流した確認の SQL と、既存の CI でアプリのテストを新しい版に対して回した方法を残す。DB の作業は別の担当者が行い、アプリ側から確かめた。

## 作業の前に取っておくもの

上げた後と比べるために、作業の前に次を記録した。すべて参照だけの SQL である。

| 確認 | 理由 |
| --- | --- |
| `version()`・`aurora_version()` | 自動のマイナーバージョンアップが有効だと、Terraform に書いた版と実機の版がずれていることがある |
| 論理レプリケーションのスロット・サブスクリプション・パブリケーション | スロットがあるとメジャーバージョンアップが止まる。1 件でもあれば作業の前に担当者へ伝える |
| 拡張機能の版（`pg_extension` と `pg_available_extensions`） | 上げた後に `ALTER EXTENSION ... UPDATE` をするかを決める材料 |
| カスタムのパラメータの値（`pg_settings`） | 新しい版のパラメータグループに同じ値が入っているかを比べる |
| 17 の非互換に当たるオブジェクト | 下の節 |
| `aclitem` 型・`reg*` 型の列 | `pg_upgrade` が受け付けない型 |
| テーブルごとの件数 | 上げた後にも数えて一致を見る |

パラメータは、上げた後に `source` が `default` になっている項目があれば、新しいパラメータグループに設定が入っていない。`timezone` は `pg_settings` では `TimeZone` という名前なので、`name IN (...)` に小文字で書くと取れない。

テーブルごとの件数は、動的 SQL を書かずに 1 本の SQL で取れる。

```sql
SELECT table_name,
       (xpath('/row/c/text()',
              query_to_xml(format('SELECT count(*) AS c FROM %I.%I', table_schema, table_name), false, true, '')))[1]::text::bigint AS cnt
FROM information_schema.tables
WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
ORDER BY 1;
```

## 17 の非互換：メンテナンス処理で関数が search_path を使えなくなる

PostgreSQL 17 では、`ANALYZE`・`CREATE INDEX`・`REFRESH MATERIALIZED VIEW`・`REINDEX`・`VACUUM` などのメンテナンス処理の間、関数が安全な `search_path` で動くようになった。式インデックスやマテリアライズドビューから呼ぶ関数が既定以外のスキーマを参照しているなら、関数の作成時に `search_path` を指定しておく必要がある（[PostgreSQL 17 リリースノート](https://www.postgresql.org/docs/release/17.0/)、2026-11-28 確認）。

マイグレーションの SQL を検索するだけでは、手で作ったオブジェクトを見落とすので、DB の上でも数えた。

```sql
-- ユーザー定義の関数（拡張機能が作ったものを除く）
SELECT n.nspname, p.proname
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e');

-- 式インデックス
SELECT indexrelid::regclass, indrelid::regclass
FROM pg_index i JOIN pg_class c ON c.oid = i.indrelid JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE i.indexprs IS NOT NULL AND n.nspname NOT IN ('pg_catalog', 'information_schema');

-- マテリアライズドビューと無効なインデックス
SELECT schemaname, matviewname FROM pg_matviews;
SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;
```

メジャーバージョンアップでは統計情報が引き継がれないので、上げた後に `ANALYZE` を流す。上の非互換に当たるオブジェクトがあれば、ここでエラーになる。統計が無いテーブルは `pg_stat_user_tables` の `last_analyze` と `last_autoanalyze` がどちらも NULL の行で分かる。

## 既存の CI で、アプリのテストを新しい版に対して回す

DB を使う JUnit のテスト（DBUnit で実 DB に書き込む）が各リポジトリの CI にあったので、CI の初期化スクリプトで起動する PostgreSQL のイメージだけを 17 に替えた PR を作り、マージせずに CI だけを回した。比べる相手は、各リポジトリで直前に CI の結果が付いた PR（14 のとき）で、テストの件数・成功率・カバレッジが一致するかを見た。

途中で、CI が使っていた S3 互換のストレージ（MinIO）のイメージが取得できなくなっていた。起動に失敗しても CI は止まらず、S3 に接続するテストは接続拒否で落ちた。`@SpringBootTest` のテストクラスは、起動時にバケットの存在を確かめる Bean が失敗してクラスごと `initializationError` になり、テストの件数そのものが減った。件数が前回と一致するかを見ていたので気づけた。S3 を LocalStack に替えて流し直すと、件数も失敗したテストも 14 のときと一致した。DB を変える確認でも、成功率だけでなく件数を前回と比べる。

## 上げた後にバッチを開発環境で起動するときの準備

上げた後の確認でバッチを開発環境で動かす前に、次を確かめた。

- 宛先が試験用のドメインに限られているかを、ドメインごとの件数で確かめた（送り先そのものは表示しない）

```sql
SELECT split_part(addr, '@', 2) AS domain, count(*)
FROM <テーブル>, unnest(string_to_array(<宛先の列>, ',')) AS addr
GROUP BY 1 ORDER BY 2 DESC;
```

- 複数のバッチをまとめて起動する試験用のステートマシンは使わなかった。入力ファイルのキーを複数のバッチで同じ名前で受けていて衝突する、失敗を受ける Catch が無い、対象のバッチがそろっていない、の 3 点があったので、バッチごとに起動した
- S3 へのファイル配置をきっかけに起動するバッチは、ファイルを置いたうえで手でも起動すると 2 回走る。どちらか一方で起動する
