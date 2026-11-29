# lambrollの関数定義に環境ごとのIDを書かず、Terraformのstateから引く

Lambda を lambroll でデプロイし、VPC やセキュリティグループ・DB の接続先などのインフラは Terraform で作っている構成で、関数定義（`function.json`）に値をベタ書きしていたのをやめ、Terraform の state から引くようにした判断。

## ベタ書きだと、環境ごとのデプロイと PR の作り方が崩れる

セキュリティグループの ID やサブネットの ID は AWS が採番するので、Terraform を本番に適用するまで値が決まらない。ベタ書きのままだと、次のような運用になっていた。

- 開発・ステージング・本番で値が違うので、同じ関数定義を環境ごとのデプロイに使い回せない
- 新しいリソースを足すときは、PR に仮の値を書いておき、本番で Terraform を適用したあとに採番された値を調べて PR に書き戻していた

## tfstate 関数で、state のリソースのアドレスを書く

lambroll は `--tfstate` に state ファイルの URL を渡すと、関数定義の中で `tfstate` テンプレート関数が使える（[lambroll の README](https://github.com/fujiwara/lambroll#lookup-resource-attributes-in-tfstate-terraform-state)、2026-11-29 確認）。値の代わりに Terraform のリソースのアドレスを書くので、どの環境の state を渡すかでデプロイ先の値が決まる。

```json
{
  "FunctionName": "example",
  "Role": "{{ tfstate `aws_iam_role.example.arn` }}",
  "VpcConfig": {
    "SubnetIds": [
      "{{ tfstate `aws_subnet.private['az-a'].id` }}",
      "{{ tfstate `aws_subnet.private['az-c'].id` }}"
    ],
    "SecurityGroupIds": ["{{ tfstate `aws_security_group.example.id` }}"]
  }
}
```

```sh
lambroll deploy --tfstate s3://example-tfstate-bucket/prod/terraform.tfstate
```

state が複数のファイルに分かれているなら、`--prefixed-tfstate` で接頭辞ごとに別の関数として使える。

## state を読む権限を CI に渡す

CI からデプロイするなら、CI のロールに state のバケットを読む権限が要る。別アカウントの state を読むなら、バケットポリシーで許可し、state を SSE-KMS で暗号化しているならキーポリシーでも許可する。state を読めるようになると、ほかのアカウントの Terraform からも `terraform_remote_state` で値を引けるので、別アカウントの state を見て ACM の検証用 CNAME や Route 53 のレコードを手で登録していた定常作業もなくせた。

state には機密になりうる値も入るので、付ける権限は読み取りだけにする。
