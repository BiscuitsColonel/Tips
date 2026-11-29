# PR のたびにマイグレーションを検証用 DB へ BEGIN と ROLLBACK で試し流しし、結果を PR へコメントで返す CI

golang-migrate のマイグレーション SQL を、PR を出すたびに検証環境の DB へ実際に流して巻き戻し、その出力を PR にコメントする CodeBuild を作った。同じやり方で、Pgpool-II の設定を変える PR では、設定を入れたコンテナを起動して疎通の結果を返した。作り方と、この方式で見えない失敗をまとめた。

## マイグレーションの試し流し

CodeBuild を GitHub の PR の作成・更新・再オープンの Webhook で起動し、対象ブランチ（`BASE_REF`）が環境のブランチのときだけ動かす。CodeBuild は VPC 内に置き、DB に繋がる経路を持たせる。

```sh
# 適用済みの版を読む。前回が途中で失敗した（dirty）なら 1 つ前を適用済みとみなす
MIGRATE_VERSION=$(PGPASSWORD=${DBPASS} psql -U ${DBUSER} -h ${DBHOST} -p ${DBPORT} ${DBNAME} -t -A \
  -c "SELECT CASE WHEN dirty THEN version - 1 ELSE version END FROM schema_migrations" 2>/dev/null || echo 0)

# 未適用の up.sql を、先頭に BEGIN、末尾に ROLLBACK を付けて流す
for f in $(ls migrations | grep 'up.sql'); do
  v=${f%%_*}
  if [ $((10#$v)) -gt "${MIGRATE_VERSION}" ]; then
    echo "[ファイル名] ${f}"
    sed -e '1i BEGIN;' -e '$a ROLLBACK;' "migrations/${f}" \
      | PGPASSWORD=${DBPASS} psql -U ${DBUSER} -h ${DBHOST} -p ${DBPORT} ${DBNAME}
  fi
done
```

出力を JSON の文字列に直し（改行を `\n` に、`"` を取り除く）、GitHub の Issues API で PR にコメントする。PR 番号は `CODEBUILD_SOURCE_VERSION`（`pr/番号`）から数字を取り出して使った。

マージしたあとの CD は、同じリポジトリを環境のブランチで取り出し、`migrate -path migrations -database ${URL} up` で流す。本番は、ソースのリポジトリとは別のデプロイ用リポジトリに、適用するコミットのハッシュだけを書いたファイルを置き、それを書き換える PR で本番へ出す。

## この方式で気をつけたこと

- 版の比べ方。ファイル名の先頭の番号と適用済みの版は、数値として比べる。`awk '{ if ($0 > num) print }'` のようにファイル名ごと比べると、文字列として比べる組み合わせになり、番号の桁が揃っていないと順序が狂う。上の例では、先頭の番号を取り出し、`10#` を付けて先頭の 0 を 8 進数と読まれないようにしている
- dirty の扱い。golang-migrate は途中で失敗すると版を dirty にして、それ以降の適用を止める。試し流しでは dirty の版を未適用とみなして流し直すが、CD のほうは、壊れた分を手で直して `migrate force <版>` で版を合わせるまで進まない
- 版を読めないときに 0 とみなす扱い。`schema_migrations` が無い（初回）ときは 0 とみなして全部流す。繋がらないときも 0 になり、全ファイルを流して失敗するので、コメントの中身で接続の失敗と見分ける
- BEGIN と ROLLBACK で包めない SQL。PostgreSQL は DDL もトランザクションの中で巻き戻せるが、`CREATE INDEX CONCURRENTLY` のようにトランザクションブロックの中で実行できない文は、この試し流しでは必ず失敗する。こうした文を含むファイルは試し流しの対象から外すか、失敗を想定どおりとして読む
- 試し流しで分かるのは、検証環境の DB のいまのスキーマとデータに対して文が通るかまでである。本番のデータ量での所要時間やロックの長さは分からない
- 接続先。DB の前に Pgpool-II を置いていたので、試し流しも Pgpool-II 経由にした。明示的なトランザクションの中で書き込んだあとの読み取りはプライマリへ送られるので、BEGIN で包んだ試し流しの中ではリーダーへの振り分けで結果がずれることはない

補足（golang-migrate の GETTING_STARTED と PostgreSQL の公式ドキュメントで確認、2026-11-28）: マイグレーションが失敗すると DB は dirty になり、`Dirty database version 1. Fix and force version` のエラーで以降の適用が止まる。実際の状態に合わせて `force` で版を設定すると先へ進める。通常の `CREATE INDEX` はトランザクションブロックの中で実行できるが、`CREATE INDEX CONCURRENTLY` はできない。
出典: https://github.com/golang-migrate/migrate/blob/master/GETTING_STARTED.md ・ https://www.postgresql.org/docs/current/sql-createindex.html

## Pgpool-II の設定を変える PR の疎通確認

`pgpool.conf` を変える PR では、CodeBuild の中で設定を入れたイメージを作ってコンテナを起動し、検証環境の Aurora に向けて次の2つを実行して、その出力を PR にコメントした。

```sh
docker build -t pgpool:test .
docker run --rm -d -p 9999:9999 pgpool:test
PGPASSWORD=${DBPASS} psql -U ${DBUSER} -h localhost -p 9999 ${DBNAME} -c "SHOW POOL_NODES;"
PGPASSWORD=${DBPASS} psql -U ${DBUSER} -h localhost -p 9999 ${DBNAME} -c "SELECT 1"
```

`SHOW POOL_NODES` で、各バックエンドの状態・役割・振り分けの重みが設定どおりかを、レビューする人がコメントで見られる。CodeBuild でコンテナを起動するので、特権モードを有効にする。

アプリの PR でも、`./gradlew check` の結果と、テストが出したアプリのログを表にして PR にコメントし、CodeBuild のログを置いた場所へのリンクを添えた。
