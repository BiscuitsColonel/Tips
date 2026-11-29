# Security Hub の不合格をまとめて直すときに、回数の制限・リージョン・評価する側の権限で詰まる点

Security Hub の基準のうち、すぐ直せて業務に影響しないものを、stg で先に入れてから本番に入れたときに分かった点。どれも、設定を変えるだけなら一行で済むが、入れ方を誤ると戻せなかったり、合格にならなかったりする。

## Firehose の保管時の暗号化は、1本あたり1日25回まで

DataFirehose.1（配信ストリームの保管時の暗号化）を直すために、Terraform で `server_side_encryption` を足した。暗号化の開始と停止の API は、配信ストリーム1本あたり24時間で合わせて25回までしか呼べない（[StartDeliveryStreamEncryption](https://docs.aws.amazon.com/firehose/latest/APIReference/API_StartDeliveryStreamEncryption.html)、2026-11-29 確認）。切り戻しと入れ直しを繰り返すと、その日はもう変えられなくなる。

- 暗号化できるのは、ソースが `DirectPut` の配信ストリームだけである。ほかのソースのストリームは不合格のまま残るので、対象の本数を `list-delivery-streams` の実数と突き合わせ、残るものを先に承認者へ伝えた
- 暗号化を有効にしている間も書き込みは止まらない。入れたあとは、S3 の最新のオブジェクトの時刻が進み続けることを見た

## VPC のブロックパブリックアクセスは、VPC の無いリージョンにだけ入れる

EC2.172 の対応で、VPC のブロックパブリックアクセスを `block-bidirectional` にするのは、VPC が無いリージョンだけにした。VPC のあるリージョンで有効にすると、インターネットゲートウェイを通る今の通信が止まる。

リージョンごとの VPC の数は、作業の直前に本番で数え直した。stg と本番では VPC のあるリージョンや数が違っていたので、stg の結果を当てにしなかった。

## KMS.4 は、AWS Config がキーポリシーを読めないと合格にならない

KMS.4（キーの自動ローテーション）は、AWS Config のルールがキーのローテーションの状態を読んで判定する。キーポリシーがアカウントのルートに委任していない作りだと、Config のサービスロールがキーを読めず、ローテーションを有効にしていても合格にならなかった。

キーポリシーに、Config のサービスロール（`AWSServiceRoleForConfig`）への `kms:DescribeKey`・`kms:GetKeyRotationStatus`・`kms:GetKeyPolicy` の許可を、`aws:PrincipalAccount` で自アカウントに絞って足した。アプリの暗号化・復号の文は変えない。足したあと Config のルールの再評価を手で起こし、`COMPLIANT` になることを確かめた。

```sh
aws configservice start-config-rules-evaluation --config-rule-names <ルール名>
aws configservice get-compliance-details-by-config-rule --config-rule-name <ルール名>
```

`get-key-policy` にエイリアス名を渡すと `InvalidArnException` になった。`describe-key` でキー ID を引いてから渡す。

## S3 の TLS 必須は、`http://` で拒否されるのを確かめる

S3.5 の対応でバケットポリシーに `aws:SecureTransport` が `false` のときの拒否を足したら、`--endpoint-url http://...` を付けた CLI で `AccessDenied` になり、`https` では通ることを確かめた。Transfer Family や SES のように AWS のサービスが書き込むバケットでは、既存のサービス向けの許可の文が残っていることも見た。
