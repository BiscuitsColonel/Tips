# VPC の CIDR を作り直しで変えたときの順序と所要時間

開発環境の VPC の CIDR を、アドレスの割り当ての方針に合わせて変える必要が出た。Aurora のスナップショットを取って VPC ごと消し、新しい CIDR で作り直して DB を復元した。その順序、所要時間、踏んだことの記録。

（ECS・Aurora・ElastiCache・ALB・CloudFront の VPC オリジン・Transit Gateway の構成）

## 流れと所要時間

| 順 | 作業 |
| --- | --- |
| 開始 | Web のタスク数を 0 にし、Aurora の手動スナップショットを取る |
| | VPC を `terraform destroy -target` で消す |
| | 新しいサブネット・サブネットグループ・セキュリティグループを作り、同じクラスタ名でスナップショットから復元する（クラスタ約 3 分、インスタンス約 6 分） |
| | IGW・NAT・Transit Gateway の attachment・ルートテーブル・CloudFront の VPC オリジンを `-target` で作る（約 30 分） |
| | Aurora と Secret の版を import し、残りを apply する |
| 終了 | サービス再開 |

停止は約 1 時間 34 分だった。

## 順序に依存したところ

作り直すときは、次の順でないと落ちた。

1. IGW と NAT
2. Transit Gateway の attachment
3. private のルートテーブル（Transit Gateway 宛ての経路は attachment ができる前だと ID が見つからないエラーで失敗する）
4. ECS のモジュール（CloudFront の VPC オリジンは IGW の無い VPC には作れない）
5. import（設定全体を評価するので、VPC オリジンが作るセキュリティグループを参照する data source がそろってから）

## 消すときに止まったところ

- ALB は削除保護が有効だと destroy が途中で止まる。属性を変えて保護を外してから続きを流した
- CloudWatch Synthetics の canary のセキュリティグループは、削除に約 20 分かかった。canary の Lambda の ENI が外れるのが遅い
- Secret の版を import するとき、state の版 ID が `AWSCURRENT` と違っていることがある（手で新しい版を書いた場合）。`AWSCURRENT` の版 ID で import した
- apply の途中に動いた CD のパイプラインは、ElastiCache がまだ作成中で失敗した。apply の後に流し直した

## 作り直した後に確かめたこと

- テーブル所有者のロールで全テーブルの行数を数え、作り直す前と同じであることを確かめた。マイグレーションの履歴も変わっていなかった
- `inet_server_addr()` は新しい範囲のアドレスになり、クラスタのエンドポイント名は変わらなかった
- Transit Gateway のルートテーブルに新しい CIDR が載った
- plan を取り直して差分が無いこと、E2E が全件通ることを見た

スナップショットは1週間ほど残した。

## 参考

- [Restoring from a DB cluster snapshot](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-restore-snapshot.html)
