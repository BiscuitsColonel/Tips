# ECS Fargate の Java アプリに Datadog APM を入れるとき、Agent イメージの取得経路で決めたことと、サイドカーだけ先に出してよい点

ECS Fargate の Java アプリに Datadog の APM（Java トレーサーと Agent のサイドカー）を入れたときの判断。

## Agent のイメージは Pull Through Cache 経由にする

Agent のイメージ（`public.ecr.aws/datadog/agent`）を毎回インターネットから取ると、毎日再デプロイするような開発環境では NAT Gateway のデータ処理料金がかさむ。ECR の Pull Through Cache を作り、タスク実行ロールにキャッシュを使う権限を付けて、キャッシュ経由で取らせた。

## タスク定義のイメージはキャッシュ側の URI に替える

ECR のプルスルーキャッシュルールを作り、タスク定義のイメージをキャッシュ側の URI（`123456789012.dkr.ecr.ap-northeast-1.amazonaws.com/<prefix>/datadog/agent:<tag>`）に替えた。

Agent の環境変数では、ロードバランサーのヘルスチェックをトレースから外す `DD_APM_IGNORE_RESOURCES="GET /actuator/health"` も入れた。

## サイドカーだけ先に出してよい

Agent のサイドカーだけを先にタスク定義へ入れて適用しても害は無い。トレーサーが無いのでトレースが送られないだけで、アプリ側の変更と切り離して段階的に出せる。
