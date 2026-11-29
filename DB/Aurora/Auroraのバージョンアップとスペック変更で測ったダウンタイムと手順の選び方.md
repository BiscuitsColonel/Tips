# Aurora のバージョンアップ・スペック変更・パラメータ適用で測ったダウンタイムと、手順の選び方

本番の Aurora（主に PostgreSQL）で、マイナー・メジャーのバージョンアップ、インスタンスクラスの変更、再起動が要るパラメータの適用を行ったときに、検証環境と本番で測った停止時間と、手順を選んだ理由をまとめた。

（Aurora PostgreSQL 11 系〜15 系。Aurora MySQL 2→3 の検討を含む）

## 測った停止時間

| 作業 | やり方 | 停止時間 |
| --- | --- | --- |
| インスタンスクラスの変更（1段小さいクラスの Graviton へ） | 新クラスのリーダーを追加してフェイルオーバー | 約 7 秒（データ量によらず同じだった） |
| 再起動が要るパラメータの適用 | パラメータを書き換えてからフェイルオーバー | 約 9 秒 |
| マイナーバージョンアップ（11 系の中で） | コンソールからインプレース | 約 10 秒 |
| フェイルオーバー優先順位の変更、自動マイナーバージョンアップの無効化 | インスタンスの設定変更 | 停止なし |
| メジャーバージョンアップ（インプレース） | 止めてよい DB で、コンソールからインプレース | 約 30 分（実測。事前の見積もりは 10 分程度だった） |
| Aurora MySQL 2 → 3 | インプレース | 30 分程度と見積もった（計画段階） |

停止時間は、ヘルスチェック用に `select now()` を 1 秒ごとに流し続け、返らなかった時間で測った。マイナーバージョンアップは、開始の操作から実際の切り替えまで 10 分ほど間があった。

## スペック変更は「リーダー追加 → フェイルオーバー → 旧インスタンス削除」

インスタンスクラスを変えるとき、既存インスタンスをその場で変更せず、次の順にした。

1. 新しいクラスのインスタンスを、フェイルオーバー優先順位を高くしてリーダーとして追加する（クラスタ内でクラスが混ざっていても追加できた）
2. フェイルオーバーで新インスタンスをライターにする。ここで約 7 秒つながらない
3. 旧インスタンスを削除する。削除のときはセッションエラーも停止も出なかった

下げてよいかの判断には、検証環境で pgbench を使って本番のピークに近い負荷を作り、新旧のクラスで処理できる秒間トランザクション数を比べた。1段小さい Graviton のクラスでも、旧クラスの 8 割強の tps が出て、本番のピークを十分に上回ったので、下げてよいと判断した。

### スペック変更で踏みやすい点

- 新しいクラスのリーダーは、フェイルオーバーの前日の日中に足しておいた。新しいインスタンスのバッファにデータが載った状態で切り替えられ、切り替え直後だけ遅くなるのを避けられる
- コンソールでインスタンスを選んで「フェイルオーバー」を押しても、選んだインスタンスがライターになるわけではない。昇格先はフェイルオーバー優先順位（tier）で決まるので、新しいリーダーを tier-0 で作り、旧リーダーの tier を下げてからフェイルオーバーした。tier の変更は再起動を伴わない。昇格先を指名したいなら CLI の `failover-db-cluster --target-db-instance-identifier` を使う
- 切り替わりは、`aurora_replica_status()` を 1 秒ごとに流し、新しいインスタンスに `MASTER_SESSION_ID` が付いたことで見た
- コンソールで足したインスタンスは識別子が Terraform の定義と変わるので、旧インスタンスを `terraform state rm` で state から外し、新インスタンスを `terraform import` で結び付け直した。`promotion_tier` の差分だけが残るが、適用しても再起動は起きない

```sh
terraform state rm 'aws_rds_cluster_instance.db[0]'
terraform import 'aws_rds_cluster_instance.db[0]' new-instance-1
```

補足（AWS の公式資料で確認）: フェイルオーバーでは優先順位の最も高いリーダーが昇格し、同じ優先順位なら大きいインスタンスが選ばれる。
出典（2026-11-29 確認）: https://aws.amazon.com/rds/aurora/faqs/

## マイナーバージョンアップは「既知のバグ回避」が理由になる

ロックを取らずにインデックスを作ろうとした（`CREATE INDEX CONCURRENTLY`）ときに、ライターが再起動した。AWS サポートに問い合わせると、そのマイナーバージョンに潜むバグで、上げれば回避できるとの回答だった。同じバージョンで検証環境を作って再現を試みたが、再現しなかった。それでもサポートの回答を根拠にマイナーバージョンアップを計画した。

別の時期（15 系の中で）には、リリースノートの差分を AI に要約させ、目で確かめた。気をつける変更は、Blue/Green デプロイでの一時テーブルの扱いの制限と、PLV8 のセキュリティ修正による動作変更で、どちらも使っていないので影響なしと判断した。

### リリースノートで直った機能を、使っているかどうかを SQL で確かめる

リリースノートに PLV8・`aws_s3`・Query Plan Management・論理レプリケーションの修正が並んでいたので、使っているかを次の SQL で確かめた。0 件なら影響なしと判断した。拡張の一覧はライターとリーダーの両方で取った。

```sql
SELECT extname, extversion FROM pg_extension ORDER BY extname;
SELECT slot_name, slot_type, plugin, active FROM pg_replication_slots;
SELECT pubname FROM pg_publication;
SELECT subname FROM pg_subscription;
-- pglogical が入っていたときだけ
SELECT node_name FROM pglogical.node;
SELECT sub_name, sub_enabled FROM pglogical.subscription;
```

### マイナーバージョンアップでも、切り戻し先を論理レプリケーションで同期したまま持った

既知の不具合を避けるための 11 系の中のマイナーバージョンアップでも、インプレースで上げると戻せない。そこで、前々日に現行のクローンを作り、pglogical で現行からクローンへ同期を張っておき、問題が出たら自前の DNS 名の向き先をクローンへ替えて戻すことにした。メジャーバージョンアップの自前の Blue/Green と同じ道具を使う（[Aurora PostgreSQL を pglogical の自前 Blue/Green で上げたときの、切り替え前の検証と切り替え後の取りこぼし確認](./Aurora-PostgreSQLをpglogicalの自前Blue-Greenで上げたときの、切り替え前の検証と切り替え後の取りこぼし確認.md)）。

- クローンは作った時点のデータを持っているので、サブスクリプションは `synchronize_data := false` で作り、初期コピーを省いた
- UPDATE・DELETE を流すレプリケーションセットには主キーの無いテーブルを入れられないので、主キーの無いテーブルに先に主キーを足し、レプリケーションセットには主キーのあるテーブルだけを入れた
- シーケンスは同期されないので、切り替えの 30 分前に、現行とクローンの `pg_sequences` を取って `join` で並べ、追い抜かれていそうなシーケンスをクローン側で `setval` して先へ進めた

```sh
for h in current clone; do
  psql -h "$h.example.com" -d appdb -A -F, -t -c \
    "SELECT sequencename, last_value FROM pg_sequences WHERE schemaname = current_schema() ORDER BY 1" > "/tmp/$h.csv"
done
join -t, /tmp/current.csv /tmp/clone.csv | column -s, -t
```

インプレースのマイナーバージョンアップは、操作から約 10 分後に始まり、ライターは始まってから約 10 秒、リーダーは約 120 秒で上がり終わった。上がったあとの確認で問題が無ければ切り戻さないので、クローン側でサブスクリプションとノードを消し、現行側でレプリケーションセットを消した。

補足（pglogical のドキュメントで確認）: UPDATE・DELETE を複製するレプリケーションセットに、主キーか条件を満たす一意インデックスの無いテーブルを足そうとするとエラーになる。
出典（2026-11-29 確認）: https://github.com/2ndquadrant/pglogical/blob/REL2_x_STABLE/docs/README.md

## 止めてよい DB は、メジャーバージョンアップをインプレースで行った

止められない DB とは別に、30 分程度止めてよい DB はコンソールからインプレースで上げた。メンテナンスウィンドウでの自動適用はメジャーバージョンには効かないので、「今すぐ適用」で行う。Aurora のゼロダウンタイムパッチ（ZDP）もメジャーバージョンアップには使えない。

適用の操作から 8 分ほどで止まり始め、止まっていたのは約 30 分だった。止まったかと戻ったかは、1 秒ごとに次の SQL を流して見た。`aurora_version()` の値が上がった行が出れば終わっている。

```sh
while true; do
  psql -h cluster.example.com -d appdb \
    -c 'select server_id, session_id, aurora_version(), now() from aurora_replica_status();'
  sleep 1
done
```

前と後にやることは、次のとおり。

| いつ | やること | 理由 |
| --- | --- | --- |
| 前 | `DROP EXTENSION IF EXISTS pg_repack;` | メジャーバージョンアップの前提条件を満たすために消した。上げたあとに作り直す |
| 前 | `pg_replication_slots` を見て、論理レプリケーションのスロットを消す | 17 より前から上げるときは、使っていないスロットも含めて全部消さないと事前チェックで止まる（下の出典）。`active` が `t` のスロットは、使っている処理を確かめてから消す |
| 後 | Terraform のエンジンバージョンを実際の値に合わせ、新しいバージョン用のパラメータグループを作って apply する | パラメータグループはメジャーバージョンごとのファミリーに属するので、旧バージョンのものは引き継げない |
| 後 | クラスタの全インスタンスを再起動する | 新しいパラメータグループの値を効かせる |
| 後 | `CREATE EXTENSION IF NOT EXISTS pg_repack;` | 前に消した拡張を戻す。`DROP` の行を写して `IF EXISTS` のまま書くと構文エラーになる |
| 後 | `pg_prewarm` で小さいテーブルから順にバッファへ載せ、そのあと `VACUUM ANALYZE` をバックグラウンドで流す | 上げた直後はキャッシュが空で、統計情報も引き継がれない |

```sh
nohup psql -h cluster.example.com -d appdb -c "
  select pg_prewarm(relname::regclass, 'buffer', 'main')
    from pg_stat_user_tables
   where schemaname = 'public'
   order by n_live_tup asc;" &
wait
nohup psql -h cluster.example.com -d appdb -c 'vacuum analyze' &
```

補足（AWS の公式ドキュメントで確認）: メジャーバージョンアップではオプティマイザの統計情報が移らないので、終わったら全データベースで `ANALYZE` を流すよう勧めている。17 より前から上げるときは、論理レプリケーションのスロットが 1 つでもあると事前チェックで止まる。17 以降から上げるときはスロットを残せるが、購読側が変更を読み切っていないと、オフラインにしたあとで失敗して元のバージョンに戻る。

出典（2026-11-29 確認）:

- https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/USER_UpgradeDBInstance.PostgreSQL.MajorVersion.html
- https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Appendix.PostgreSQL.CommonDBATasks.pglogical.recover-replication-after-upgrade.html

## メジャーバージョンアップは、論理レプリケーションで自前のブルーグリーンを組んだ

止められない DB では、インプレースは採らなかった。上の実測のとおり数十分止まる（計画した時点の見積もりは 10 分程度だった）。代わりに次の形にした。切り替え前の検証と切り替え後の取りこぼし確認は [Aurora PostgreSQL を pglogical の自前 Blue/Green で上げたときの、切り替え前の検証と切り替え後の取りこぼし確認](./Aurora-PostgreSQLをpglogicalの自前Blue-Greenで上げたときの、切り替え前の検証と切り替え後の取りこぼし確認.md) にある。

1. アプリの接続先を、インスタンスのエンドポイントではなく自前の DNS 名（FQDN）に向けておく
2. 現行のクラスタから新しいクラスタを作ってメジャーバージョンを上げ、現行から新へ論理レプリケーションで同期する
3. 切り戻し用に、新クラスタからさらに旧バージョンのクローンへカスケードで論理レプリケーションを張る。論理レプリケーションは一方向なので、切り替え後に旧クラスタへ戻すとデータの差分が出るためだ
4. 切り替え前にシーケンスを先へ進めておく。シーケンスは論理レプリケーションで同期されない
5. FQDN の向き先を新クラスタへ切り替える。コネクションプールの設定次第では、アプリの再起動なしで切り替えられる

1 回目のリハーサルでデータの差分が出た。原因を特定してデプロイの手順を直し、ブルーグリーンの手順を再試験してから本番に臨んだ。

補足（PostgreSQL の公式ドキュメントで確認）: serial や identity の列の値はテーブルのデータとして複製されるが、シーケンスそのものの更新は複製されず、サブスクライバ側のシーケンスは最後に同期した値のままになる。PostgreSQL 19 以降の publisher なら `ALTER SUBSCRIPTION ... REFRESH SEQUENCES` で再同期できる。
出典: https://www.postgresql.org/docs/current/logical-replication-restrictions.html

## 実施する時間の決め方

- バッチが動いておらず、利用の少ない早朝に行う。以前に再起動の実績がある時間帯を選んだ
- 業務の繁忙日を避け、予備日を 2 週間後に取る
- 利用者への告知は 1 か月前までに出す。停止が 10 秒程度でも、外部とのやり取りの途中で切れると不整合が出る処理がある。処理ごとに 10 秒の停止で何が起きるかを書き出し、終わったら不整合が無いかを確かめた
