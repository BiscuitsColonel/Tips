# SecurityHubのデフォルトセキュリティグループの検出は、使っていないリージョンも含めてインバウンドとアウトバウンドの両方を消すまで残る

Security Hub のコントロール EC2.2（VPC のデフォルトセキュリティグループが通信を許可していない）を直したとき、1回で終わらず2回の作業になった。漏れた点を残す。

## インバウンドの自己参照ルールも消す

EC2.2 は、デフォルトセキュリティグループがインバウンドかアウトバウンドのどちらかでも通信を許可していれば失敗になる（[Security Hub の EC2 のコントロール](https://docs.aws.amazon.com/securityhub/latest/userguide/ec2-controls.html)、2026-11-29 確認）。1回目はアウトバウンドの `0.0.0.0/0` 全許可だけを消して終えたが、インバウンドに残っていた「ソースが同じデフォルトセキュリティグループ自身」の全許可を見落とした。目に付きやすいのは `0.0.0.0/0` のほうで、自己参照のルールは許可の範囲が狭く見えるので消し忘れやすい。

| 向き | 既定で入っているルール | 消すか |
| --- | --- | --- |
| インバウンド | すべての通信、ソースは同じセキュリティグループ | 消す |
| アウトバウンド | すべての通信、送信先 `0.0.0.0/0` | 消す |

## 使っていないリージョンの既定 VPC にもデフォルトセキュリティグループがある

対象は東京だけでなく、アカウントで有効な全リージョンの既定 VPC に1つずつある。Terraform でリソースを持っているリージョンの分は `aws_default_security_group` でルールを空にできるが、使っていないリージョンはプロバイダーを用意していないので、コンソールかスクリプトで回した。

```sh
for r in $(aws ec2 describe-regions --query 'Regions[].RegionName' --output text); do
  for sg in $(aws ec2 describe-security-groups --region "$r" \
      --filters Name=group-name,Values=default --query 'SecurityGroups[].GroupId' --output text); do
    echo "$r $sg"
    aws ec2 describe-security-groups --region "$r" --group-ids "$sg" \
      --query 'SecurityGroups[].{in:IpPermissions,out:IpPermissionsEgress}'
  done
done
```

消す前に、デフォルトセキュリティグループを付けたまま動いているリソースがないかを確かめる。ENI の一覧を `group-id` で絞れば分かる。

## Terraform で管理していないリソースは、別の手順で拾う

同じ作業で直した S3 のパブリックアクセスブロックの検出も、Terraform で作っていないバケットはコードの変更では直らず、コンソールで設定した。Security Hub の検出を Terraform の PR で直すときは、検出されたリソースが本当に state に入っているかを先に照らし合わせ、入っていないものは手作業の手順として別に書いておく。
