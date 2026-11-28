# aws-vault で複数サービスの再デプロイを並列に流す前に、1 回だけ前景で MFA を通す

`aws-vault exec` 経由で ECS の複数サービスを一斉に強制再デプロイするとき、並列に流す前にセッションを確定させないと止まる、という順序の落とし穴。

`aws-vault exec <profile> -- aws ecs update-service --force-new-deployment ...` をループで回し、各コマンドを `&` でバックグラウンドに流すと、セッションが無い状態では各ジョブがそれぞれ MFA コードの入力待ちになり、どれも進まない。先に 1 回だけ前景で実行して MFA を通し、セッションを作ってからループを流す。

```sh
# 先に前景で 1 回通して、セッションを作る
aws-vault exec <profile> -- aws sts get-caller-identity

for svc in <service-a> <service-b> <service-c>; do
  aws-vault exec <profile> -- aws ecs update-service \
    --cluster <cluster> --service "$svc" --force-new-deployment > /dev/null &
done
wait
```
