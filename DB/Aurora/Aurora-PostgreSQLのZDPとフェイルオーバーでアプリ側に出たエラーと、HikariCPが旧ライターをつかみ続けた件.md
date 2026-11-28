# Aurora PostgreSQL の ZDP とフェイルオーバーでアプリ側に出たエラーと、HikariCP が旧ライターをつかみ続けた件

Aurora PostgreSQL のマイナーバージョンアップ（ゼロダウンタイムパッチ、ZDP）と手動フェイルオーバーを、負荷をかけたまま検証環境で当て、アプリ側でどれだけエラーが続いたかを測った記録。停止の告知時間を決めるときと、接続プールの設定を見直すときに使う。ZDP 以外の手順（リーダーを足してのフェイルオーバー、論理レプリケーションでのメジャーバージョンアップ）の停止時間は [Aurora のバージョンアップ・スペック変更・パラメータ適用で測ったダウンタイムと、手順の選び方](Auroraのバージョンアップとスペック変更で測ったダウンタイムと手順の選び方.md) にある。

前提: Aurora PostgreSQL 15 系のマイナー更新。db.t4g.medium の 2 台構成、本番より小さいインスタンスで実施。接続プールは HikariCP 4.0.3 と自作のプール。

## 測った値

複数の API に JMeter で負荷をかけ続けながら、DB クラスタごとに「Aurora のパッチ（ZDP）」「手動フェイルオーバー（OS パッチで起きるライターの切り替えの代わり）」「リーダーへの OS パッチ」を順に当てた。エラーの長さは、各アプリのログから失敗した処理の時刻を拾って測った。

| 作業 | DB 側で記録された時間 | アプリ側でエラーが続いた時間 |
| --- | --- | --- |
| ZDP | 5〜8 秒 | 約 7 秒（実行中だった処理だけが失敗） |
| 手動フェイルオーバー | 切り替え 9〜12 秒 | 多くのアプリで約 6 秒。ある 1 つのアプリだけ約 2 分 27 秒 |
| リーダーへの OS パッチ | 3 分半〜5 分 18 秒 | 参照をリーダーへ流していた管理画面だけ 51.5 秒 |

リーダーの OS パッチは、計画で見込んでいた時間（別の DB で測った 3 分 36 秒）より長かった。DB を 3 つ順に作業すると積み上げで時間が延びるので、時間表を見直した。

アプリは一度も再起動せず、どれも自力で戻った。

## ZDP でも、その瞬間に SQL を実行していた接続は切れる

ZDP の間も新しい接続は張れ、待たされたクエリも失敗せずに実行された。ところが、ZDP の瞬間に SQL を実行していた接続は切られた。DB 側には `terminating current active connection due to forced patch serialize event` が出ている。PostgreSQL のログに出る ZD METRICS で、切られた理由を数えられる（`ZD-TERMINATED-ACTIVE-CONNECTION-COUNT` が実行中だったための切断、`ZD-NEW-CONN-REJ-COUNT` が断られた新規接続、`ZD-CONN-DELAYED-QUERY-EXECUTION-COUNT` が待たされたクエリ）。接続が少なく、その瞬間に実行中のものが無かったクラスタでは、切られた接続は無かった。

AWS の資料にも、長時間のクエリやトランザクションの実行中は接続が切られるとある。ただし、どれだけを「長時間」とみなすかは書かれていない（[Performing a minor version upgrade の Limitations of zero-downtime patching](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/USER_UpgradeDBInstance.PostgreSQL.MinorUpgrade.html)、2026-11 時点）。

困ったのは、外部のシステムへ処理を依頼して成功を受けてから、最後に自分の DB の状態を更新するアプリだった。最後の UPDATE の瞬間に接続が切られ、外部側は成功、自分の DB の状態は途中のまま、という不整合が残った。ZDP は「ほとんどの接続を保つが、その瞬間に処理中だった処理は失敗しうる」ものとして扱い、作業後に途中の状態のまま残った行を探して直す手順を、作業手順書に入れた。

自作の接続プールでは、処理を終えて接続を返すときの rollback で「接続が既に閉じられている」エラーがログに出た。取引の失敗ではなかったが、ログの文言だけでは区別できない。同じスレッドの直前に処理中のエラーがあるかで見分けた。

## フェイルオーバー後、HikariCP が降格した旧ライターへの接続を寿命まで使い続けた

1 つのアプリだけ、フェイルオーバーの後に約 2 分、書き込みが `cannot execute INSERT in a read-only transaction`（SQLState `25006`）で失敗し続けた。DB 自体の切り替えは 9.3 秒で終わっている。

ログの時刻から推定した経緯は次のとおり。

1. 切り替えで接続が切れ、プールがつなぎ直した
2. つなぎ直した先が、リーダーとして戻ってきた旧ライターだった
3. 書き込みは `25006` で失敗するが、HikariCP はこのエラーでは接続を捨てない
4. 接続の寿命（`max-lifetime` 120 秒）が来て接続が入れ替わり、ようやく新しいライターにつながった

3 と 4 は確かめた事実で、1 と 2 はログの時刻からの推定である。

- HikariCP 4.0.3 の `ProxyConnection#checkException` が接続を捨てるのは、SQLState が `08` で始まるもの、タイムアウト、`0A000`・`57P01`・`57P02`・`57P03`・`01002` などに限られる。`25006` は含まれない（[HikariCP 4.0.3 の ProxyConnection.java](https://github.com/brettwooldridge/HikariCP/blob/HikariCP-4.0.3/src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java)）
- 寿命を過ぎた接続は、使用中なら捨てられず、返却されたあとに入れ替わる（[HikariCP の README の maxLifetime](https://github.com/brettwooldridge/HikariCP#gear-configuration-knobs-baby)）

別の DB クラスタのフェイルオーバーでは、どのアプリにも read-only エラーは出なかった。毎回起きるわけではない。エラーの長さの上限は接続の寿命で決まるので、告知する停止時間は「DB の切り替え時間＋接続の寿命」で見積もる。今回は、その時間帯の処理が少なく、超過も 30 秒ほどだったので、告知は直さなかった。`max-lifetime` を短めにした HikariCP の設定例は [Aurora PostgreSQL が Swap から OOM で落ちたあとに shared_buffers を据え置いた判断](Aurora-PostgreSQLがSwapからOOMで落ちたあとにshared_buffersを据え置いた判断.md) にある。

## JMeter の成功率を停止時間の根拠にしない

JMeter は HTTP の応答が返れば成功と数え、応答の本文にあるエラーコードを見ていなかった。ある API は DB エラーでも HTTP 200 と業務エラーコードを返すので、失敗がすべて成功に数えられていた。停止時間と失敗件数は、各アプリのログから数え直した。JMeter の結果は参考にとどめた。

試験の前から 10 分おきに出ていたエラーもあった。JMeter 側の接続エラー（送信 0 バイト、応答なし）が起点で、同じシナリオの後続の操作が前の失敗を受けて連鎖的に失敗していた。DB の作業とは無関係で、作業を始める前の時間帯にも出ていた。作業前の時間帯のエラーを先に数えておくと、作業によるエラーと切り分けられる。
