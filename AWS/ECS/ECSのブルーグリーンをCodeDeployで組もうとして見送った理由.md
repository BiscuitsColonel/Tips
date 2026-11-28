# ECS のブルーグリーンを CodeDeploy で組もうとして見送った理由

ECS サービスのデプロイを、ローリング更新から CodeDeploy のブルーグリーンに変えようとして途中で見送った記録。いまは ECS 自体にブルーグリーンがあるので、方式を選ぶときの比較に使う。

（ecspresso と Terraform で ECS を管理している構成での検討）

## CodeDeploy のブルーグリーンで分かったこと

- ターゲットグループを 2 つ用意し、CodeDeploy が本番用とテスト用を入れ替える。Terraform で 2 つ作る形に書き換える必要がある
- 切り替え前の確認に使うテスト用のリスナーを別ポートで用意する。ALB のリスナーなので、TCP ではなく HTTP か HTTPS にする必要があった
- ターゲットグループ名はアカウント内で重複できないので、作り直しのたびに名前を変える仕組みが要る。連番の接頭辞を付けるか、手で管理するかを決めておく
- CodeDeploy のアプリケーションは、既存のものを使い回すより毎回作るほうが、設定の食い違いで想定外の動きをしたときの影響を小さくできる
- CodeBuild と CodeDeploy 用の IAM ロールが別に要る

最終的に、既存の ECS サービスのデプロイ方式を CodeDeploy に変えるにはサービスの作り直しが要ると分かり、見送った。

## その後の選択肢（2025-07 時点で公式ドキュメントを確認）

2025-07 に ECS 自体がブルーグリーンのデプロイに対応した。ALB のリスナールールに重み 1 と 0 の 2 つのターゲットグループを用意し、サービスの `deploymentController` を `ECS`、`deploymentConfiguration.strategy` を `BLUE_GREEN` にする。CodeDeploy を使わずに、既存のサービスにも設定できる。

- [Migrating from CodeDeploy blue/green to Amazon ECS blue/green](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/migrate-codedeploy-to-ecs-bluegreen.html)
- [Amazon ECS built-in blue/green deployments](https://aws.amazon.com/about-aws/whats-new/2025/07/amazon-ecs-built-in-blue-green-deployments/)

メンテナンス画面の切り替えは [ALB のリスナールールの優先度を入れ替えてメンテナンス画面へ切り替える](../ALB/ALBのリスナールールの優先度を入れ替えてメンテナンス画面へ切り替える.md) にまとめた。
