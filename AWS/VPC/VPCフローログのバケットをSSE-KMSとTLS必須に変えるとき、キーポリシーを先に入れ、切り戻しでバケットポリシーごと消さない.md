# VPC フローログのバケットを SSE-KMS と TLS 必須に変えるとき、キーポリシーを先に入れ、切り戻しでバケットポリシーごと消さない

VPC フローログを配信している S3 バケットを、SSE-S3 からカスタマー管理キーの SSE-KMS に変え、バケットポリシーに TLS 以外を拒否する文を足したときの順序と、切り戻しで踏みかけた点。Terraform で管理している。

## キーポリシーを先に、別の apply で入れる

フローログの配信元（`delivery.logs.amazonaws.com`）は、SSE-KMS のバケットに書くときにキーを使う。キーポリシーに配信元への許可が無いまま暗号化を切り替えると、その時点から配信が失敗する（[Amazon S3 bucket server-side encryption](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/AWS-logs-and-resource-policy.html#AWS-logs-SSE-KMS-S3)、2026-11-29 確認）。

1. 1回目の apply: キーポリシーに配信元の許可を足す。`-target` でキーだけに絞る
2. 1〜2分空けて、2回目の apply: バケットポリシーと暗号化の設定を変える

stg で先に入れ、1週間配信が途切れないことを見てから本番に入れた。

```sh
terraform plan -out=key.tfplan -target='aws_kms_key.this["s3"]'
terraform apply key.tfplan
terraform plan -out=bucket.tfplan \
  -target=aws_s3_bucket_policy.vpc_flow_logs \
  -target='aws_s3_bucket_server_side_encryption_configuration.this["vpc-flow-logs"]'
terraform apply bucket.tfplan
```

## バケットポリシーは「上書き」になる

フローログを作った人がバケットの持ち主で、バケットポリシーを書き換える権限を持っていると、フローログの作成時に配信用のポリシーが自動でバケットに付く（[Amazon S3 bucket permissions for flow logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs-s3-permissions.html)、2026-11-29 確認）。このバケットでは、配信用の2文が Terraform の外で付いていた。

そこへ Terraform の `aws_s3_bucket_policy` を新しく足すと、plan は「1 to add」になり、apply はバケットポリシー全体を Terraform の定義で置き換える。定義に配信用の2文を書いておかないと、TLS の文だけが残って配信が止まる。apply の前に、今のバケットポリシーを保存し、plan の JSON と比べて「違いが TLS の文の追加だけ」であることを確かめた。

切り戻しも同じ理由で注意が要る。PR をそのまま revert して apply すると、`aws_s3_bucket_policy` が destroy され、配信用の2文ごとバケットポリシーが消える。原因ごとに戻し方を分けた。

| 止まった原因 | 戻し方 |
| --- | --- |
| 暗号化 | 保存した暗号化の設定を `put-bucket-encryption` で書き戻して SSE-S3 に戻す。コードはあとで直す |
| バケットポリシー | `terraform state rm` で Terraform の管理から外し、保存したポリシーを `put-bucket-policy` で書き戻す |
| 全部 | 先にバケットポリシーを管理から外してから revert する。キーポリシーに足した文は残してよい |

## 入れたあとに見ること

- 新しいオブジェクトが `aws:kms` と指定したキーで暗号化されていること。`get-object` で読めること
- フローログの `DeliverLogsStatus` が `SUCCESS` のままであること
- 前日と当日のオブジェクトを時刻順に並べたとき、間隔が配信の周期（このバケットでは5分前後）より空いていないこと
- CloudTrail で、そのキーへの呼び出しにエラー（`errorCode` のあるもの）が無いこと
