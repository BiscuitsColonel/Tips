# Aurora Global Database のフェイルオーバーとスイッチオーバーで測った停止時間と、作り直すときの削除の順序

Aurora MySQL の Global Database で、プライマリのリージョンを切り替える 2 つの方式の停止時間を測った。あわせて、スナップショットなどから戻したクラスタで Global Database を作り直すときの順序と、Terraform へ取り込むときの手順を残す。

## 2 つの方式の停止時間

Aurora MySQL 3.05.2 で測った。負荷とデータ量の条件は手元の記録に残っていない。

| 方式 | 用途 | データの損失 | 停止時間 |
| --- | --- | --- | --- |
| フェイルオーバー | 計画外の切り替え | あり得る | 約 10 秒 |
| スイッチオーバー | 計画した切り替え | 無い | 約 2 分 10 秒 |

スイッチオーバーはセカンダリが正常なときにしか実行できない。プライマリのリージョンに障害が起きている場面ではフェイルオーバーを使うことになる。

フェイルオーバーの前には、データの損失を小さくするために書き込みを止める。アプリ（ECS）を止め、Route 53 のアプリのエンドポイントも止めてから、DB に残っているトランザクションが終わるのを待つか、終わらせる。

## 戻したクラスタで Global Database を作り直す順序

スナップショットなどから戻したクラスタは、戻した時点でアプリから使える。Global Database の作り直しは、そのあとに落ち着いて行えばよい。

古い Global Database を消すときは、この順でないと消せない。

1. セカンダリのクラスタを Global Database から外し、削除する
2. プライマリのクラスタを Global Database から外し、削除する
3. 配下のクラスタが無くなってから、グローバルクラスタを削除する

## Terraform へ取り込む

戻したクラスタは、識別子に日時が付いた別の名前になる。Global Database は、既存のクラスタを元に作る形で定義した。`source_db_cluster_identifier` を指定するときは、エンジンやバージョン、暗号化などはクラスタから引き継がれるので書かない。

```hcl
resource "aws_rds_global_cluster" "this" {
  global_cluster_identifier    = "example-mysql"
  source_db_cluster_identifier = "arn:aws:rds:ap-northeast-1:123456789012:cluster:example-mysql-20250101000000-cluster"
  force_destroy                = true
  deletion_protection          = false
}
```

古いクラスタを state から外し、戻したクラスタを取り込んでから apply した。

```sh
terraform state rm module.db.aws_rds_cluster.this
terraform state rm 'module.db.aws_rds_cluster_instance.this[0]'
terraform import module.db.aws_rds_cluster.this example-mysql-20250101000000-cluster
terraform import 'module.db.aws_rds_cluster_instance.this[0]' example-mysql-20250101000000-instance-1
terraform apply
```

コードの中のクラスタ識別子も、戻したクラスタの名前に書き換えておく。
