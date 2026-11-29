# 本番の Aurora PostgreSQL を DMS で S3 へ流し、マスクしてから Athena と QuickSight で見るデータレイクの構成と設定の理由

業務 DB を止めずに分析用のデータレイクを作るときに、連携方式・ETL・分析エンジン・BI を比べて選んだ理由と、DMS・S3・Lambda に入れた設定とその理由をまとめた。機微な列を含む DB を分析に回すときの、マスク前後の置き場の分け方も含む。

## 構成

```text
Aurora PostgreSQL --(DMS: フルロード + CDC)--> S3 raw/ --(S3イベント)--> Lambda(マスク) --> S3 masked/
  --(S3イベント)--> Lambda(Athenaへテーブル作成) --> Athena --> QuickSight(SPICE または直接クエリ)
DMS タスクの失敗 --(EventBridge)--> 通知
```

masked/ の下は `テーブル名/YYYY/mm/dd/*.parquet` にした。マスクして masked/ に正しく置くところまでが正しければ、その先の加工や分析はやり直しが利く。データレイクで最も間違えられないのはこの部分である。

## 方式を選んだ理由

### DB からの連携は DMS の継続レプリケーションにした

| 案 | 費用 | 再同期のしやすさ | 鮮度 | 作りやすさ |
| --- | --- | --- | --- | --- |
| スナップショットを毎時 S3 へエクスポート | 最も高い（毎時のエクスポート料金が積み上がる） | 容易 | 1 時間おき | 容易 |
| DMS でフルロード + CDC | スナップショット案の数十分の一 | 容易（タスクをやり直すだけ） | ほぼリアルタイム | 容易 |
| 業務アプリが使わないリーダーを足して読む | インスタンス代と仕組みの開発費 | 仕組み次第 | 仕組み次第 | アプリの接続先の整理が要る |

費用と運用の両方で DMS を選んだ。

### ETL は Glue ではなく Lambda にした

DMS が出すファイルは 1 つ数十 MB で、1 ファイルずつのマスクは Lambda の実行時間（15 分）とメモリの上限に収まった。Glue は秒単価が Lambda より 1 桁高く、見積もりでは Glue 案が Lambda 案の数倍になった。

### 分析エンジンは Redshift ではなく Athena にした

対象は圧縮後で数十 GB に収まる量で、Athena のスキャン課金なら月額はごくわずかだった。Redshift は常時起動のノード代がかかる。

### BI

QuickSight を選んだ。Tableau Online と比べ、1 ユーザーあたりの単価が数分の一で、Athena へ標準でつなげた。

## QuickSight のデータセットの持ち方

データセットの取り方は 2 通りあり、料金と速さが逆になる。

| | SQL の結果を SPICE に保存 | 毎回 Athena へクエリ |
| --- | --- | --- |
| 費用 | SPICE の容量課金。非圧縮で持つので、1 年分を載せると Athena 案よりかなり高い | 圧縮した Parquet をスキャンするだけで安い |
| 表示の速さ | 1 秒以内 | 数十秒かかることがある |
| 鮮度 | 更新は最短 1 時間ごと（更新のたびに Athena を実行） | 開くたびに最新 |

データセットの単位は、DB のテーブル単位と、管理画面の表示単位とで比べた。テーブル単位は使い回しやすいが、使う列を選ばないと大きくなる。表示単位は扱いやすいが使い回しにくい。データセットと分析は作ったユーザーに紐づくが、他のユーザーへ共有できる。初期の管理者以外は IAM ユーザー無しで QuickSight のユーザーを作れるので、管理者を誰にするかは後から変えてよいと判断した。

## 機微な列のマスク

raw/ と masked/ は同じバケットのプレフィックスで分け、raw/ への Get・Put・Delete は、DMS のロールとマスク用 Lambda のロール以外をバケットポリシーの `Deny` で拒否した。判定には `aws:userId` の `ロールID:*` を使う。ここでのロール ID は、ロール名ではなく `AROA` で始まる一意の ID である。バケットポリシーの削除も、管理用のロール以外は `Deny` にした。

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": ["s3:GetObject*", "s3:PutObject*", "s3:DeleteObject*"],
  "Resource": [
    "arn:aws:s3:::example-bucket/raw",
    "arn:aws:s3:::example-bucket/raw/*"
  ],
  "Condition": {
    "StringNotLike": {
      "aws:userId": ["AROAEXAMPLEDMSROLE:*", "AROAEXAMPLELAMBDA:*"]
    }
  }
}
```

マスクの方式は列ごとに決めた。値の有無が分析に要る列は、空なら空のまま残し、値があれば形式と桁を保ったダミーの固定値に置き換えた。結合や件数に使うキーの列はハッシュに置き換えた。

試験では、対象の列を持つテーブルを検証用 DB に作り、空の値と空でない値の行を入れ、DMS で S3 へ流してから Athena で各列を見た。マスク対象外の列が変わっていないことも、このときに確かめる。

## DB 側で必要だった設定

DMS の CDC には `rds.logical_replication = 1` が要る。再起動しないと反映されない静的パラメータなので、フェイルオーバーで適用した。書き換えた直後に `show rds.logical_replication;` を見ても `off` のままで、再起動のあとに `on` になる。停止時間の実測は [Auroraのバージョンアップとスペック変更で測ったダウンタイムと手順の選び方](../../DB/Aurora/Auroraのバージョンアップとスペック変更で測ったダウンタイムと手順の選び方.md) にある。

## 再起動の要る静的パラメータは、この機会にまとめて入れた

`rds.logical_replication` のためにフェイルオーバーで再起動するなら、ほかの静的パラメータも同じ再起動に載せた。本番の DB を再起動する機会は少ないので、「今は使わないが、後で使うかもしれない」ものもここで入れておく判断にした。

| パラメータ | 入れた理由 |
| --- | --- |
| `shared_preload_libraries` | ロードしても既存の動作に影響しない拡張は、使う予定が無くても先にロードしておく。後で拡張を足すたびに再起動するのを避けるため |
| `rds.enable_plan_management` | 実行計画の固定・他環境への持ち出しを、必要になったときに再起動なしで始められるようにする。有効にするだけで、まだ使わない |
| `rds.restrict_password_commands` | パスワードの変更を `rds_password` ロールのメンバーに限る。このロールは `rds_superuser` に継承されているので、既存の管理用ユーザーの運用は変わらない |
| `track_commit_timestamp` | トランザクションのコミット時刻を DB の中で追えるようにする |
| `apg_ccm_enabled` | フェイルオーバーの後に、昇格したインスタンスでキャッシュが冷えた状態から始まる性能低下を抑える |

フェイルオーバーの後は、DB への接続をプールしているアプリのタスクを再起動した。プールに残った旧ライターへの接続を捨てさせるためである。

## DMS に入れた設定と理由

| 対象 | 設定 | 理由 |
| --- | --- | --- |
| ソースエンドポイント | `heartbeatEnable=true` | 更新の少ない時間帯にレプリケーションスロットが古い WAL を保持し続け、ソースのストレージを圧迫するのを防ぐ |
| ソースエンドポイント | `mapUnboundedNumericAsString=true` | 桁指定の無い numeric を、精度を落とさずに移す |
| ソースエンドポイント | 接続情報を Secrets Manager から取る | DMS 用のロールに `secretsmanager:GetSecretValue` と `kms:Decrypt` を付ける |
| ターゲット（S3） | Parquet（parquet-2-0）、GZIP 圧縮 | 列指向かつ圧縮で、Athena のスキャン量を減らす |
| ターゲット（S3） | `enableStatistics=true` | Parquet のページと行グループに統計を持たせる |
| ターゲット（S3） | `cdcMaxBatchInterval=10` | 10 秒ごとに変更を S3 へ書き出す |
| タスク | フルロード + CDC、完了後も停止しない | 全件を入れたあと、変更を取り続ける |
| タスク | フルロードで並列に読むテーブル数を 1 | 並列数を上げるとタスクがクラッシュした |
| タスク | 対象は public スキーマだけ | |
| タスク | CloudWatch Logs を無効 | 有効にすると DMS インスタンス上のログを定期的に消す作業が要る。失敗は EventBridge で検知する |
| インスタンス | シングル AZ | 止まっても業務には影響しないので、異常時は手で再起動する |

補足（AWS の CloudFormation リファレンスで確認、2026-11-28）: `HeartbeatEnable` はダミーのトランザクションで `restart_lsn` を進め、アイドルな論理レプリケーションスロットが古い WAL を保持してソースのストレージが一杯になるのを防ぐ。
出典: https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-properties-dms-endpoint-postgresqlsettings.html

DMS タスクの失敗は、EventBridge のルールで `source: aws.dms`、`detail-type: DMS Replication Task State Change`、`detail.category: Failure` に一致するイベントを、通知用の Lambda へ送る。Lambda をターゲットにするときは、EventBridge からの呼び出しを Lambda 側のリソースポリシーで許可しておく。

## Lambda に入れた設定と理由

| 対象 | 設定 | 理由 |
| --- | --- | --- |
| マスク用 | S3 の raw/ への ObjectCreated で起動 | |
| マスク用 | 予約同時実行数 100 | アカウント全体の同時実行の上限を使い切らないようにする。DB の更新頻度から見て足りる |
| マスク用 | メモリ 2560 MB、タイムアウト 900 秒 | DMS の 1 ファイル（数十 MB）の Parquet を処理するのにちょうどよかった |
| マスク用・テーブル作成用 | Parquet を読むライブラリ（pyarrow）をレイヤーで入れる | |
| テーブル作成用 | masked/ への ObjectCreated のうち、決まった接尾辞のファイルだけで起動 | テーブルごとに最初のファイルだけで Athena の `CREATE TABLE` を実行し、ファイルが置かれるたびには起動しない |
| 両方 | `AWS/Lambda` の `Errors` が 5 分の合計で 1 以上ならアラーム | Lambda 自体の失敗を検知する |

## マスクをやり直すとき

マスクの方式を変えて raw/ から作り直すときは、S3 のイベントを模した payload を作り、マスク用の Lambda を非同期で一括して呼び直した。100 件ごとに sleep を入れて流量を絞り、予約同時実行数に張り付かないようにした。

このとき小さな `_0.parquet` のファイルが大量にでき、テーブル作成用の Lambda が Athena の同時実行の上限に当たってエラーを出した。エラーは出たが、テーブルはすでに作成されていた。やり直しの前に、テーブル作成用の Lambda の起動条件を止めるか、エラーを無視してよいかを決めておく。
