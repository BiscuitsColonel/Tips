# default SG のルールを空にする前に、SG を指定しない起動設定を探し、Terraform で戻すときは CLI で足し直す

VPC の default セキュリティグループのルールを空にし、どこにも付いていない SG を消したときの事前確認と、切り戻しで Terraform だけでは戻らなかった点。

## 付いている ENI が 0 でも、あとから付くことがある

default SG に今付いている ENI が 0 件でも、SG を指定せずに起動するものがあれば、起動のたびに default SG が付く。ECS の `awsvpc` のタスクは、SG を指定しないと VPC の default SG で起動する（[AwsVpcConfiguration](https://docs.aws.amazon.com/aws-sdk-php/v3/api/api-ecs-2014-11-13.html)、2026-11-29 確認）。Step Functions から起動するバッチのタスクのように、常駐していないものは ENI の検索に出てこない。

そこで、消す・空にする SG ごとに次の4つを数え、すべて 0 のときだけ進めた。

- その SG が付いた ENI の数
- その SG を受信ルールの送信元に使っている、ほかの SG の数
- その SG を送信ルールの宛先に使っている、ほかの SG の数
- SG を指定していない起動設定の数（ECS のサービス・Step Functions のタスク起動の定義・起動テンプレートなど）

```sh
SG=sg-0123456789abcdef0
aws ec2 describe-network-interfaces --filters Name=group-id,Values=$SG --query 'length(NetworkInterfaces)'
aws ec2 describe-security-groups --filters Name=ip-permission.group-id,Values=$SG \
  --query "length(SecurityGroups[?GroupId!='$SG'])"
aws ec2 describe-security-groups --filters Name=egress.ip-permission.group-id,Values=$SG \
  --query "length(SecurityGroups[?GroupId!='$SG'])"
```

参照が残ったまま `delete-security-group` を実行すると `DependencyViolation` で失敗し、何も消えない。作業後は、最初に起動するバッチのタスクが `ResourceInitializationError` のような通信の失敗で止まっていないかを見た。

## Terraform の default SG は、管理を始めた時点でルールを全部消す

`aws_default_security_group` を定義に足すと、Terraform は管理を始めた時点で default SG の受信・送信ルールを全部消し、定義に書いたルールだけを作り直す。ルールを書かずに足せば、空にできる（[aws_default_security_group](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/default_security_group)、2026-11-29 確認）。plan は「1 to add」と出るので、変更ではなく追加に見えることに注意する。

戻すときはこの逆にならない。定義から外すと state から消えるだけで、ルールはその時点のまま（空のまま）残る。切り戻しは次の順にした。

1. 作業前に `describe-security-groups` で保存した JSON から、元のルールを CLI で足し直す
2. default SG の定義を外す PR をマージして apply する。CLI で足しただけで定義を残すと、次の apply でまた空になる

消した SG を作り直す場合、SG ID は変わる。どこからも参照されていなかったことを確かめてあれば影響は無い。
