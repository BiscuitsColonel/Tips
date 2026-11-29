# CloudTrail の認可エラーでロールのセッション名が数字だけのとき、引き受け元の AssumeRole から元の IAM ユーザーをたどる

CloudTrail の認可エラー（`errorCode` が `*UnauthorizedOperation` または `AccessDenied*`）や IAM ポリシー変更をメトリクスフィルタで検知したときに、操作した人を特定する手順。アラートの初動の全体は [AWS の監視で決めたアラートのしきい値・通知レベルと、CloudTrail 由来アラートを受けたときの初動](../CloudWatch/AWSの監視で決めたアラート基準と通知レベル、CloudTrail系アラートの初動.md) にある。

```text
{ ($.errorCode = "*UnauthorizedOperation") || ($.errorCode = "AccessDenied*") }
```

## まずセッション名を見る

`userIdentity.arn`（`assumed-role/<ロール名>/<セッション名>`）で、どのロールのどのセッションかを見る。セッション名にメールアドレスなど人を示す名前が入っていれば、その人が作業していたかを確かめる。

## セッション名が数字だけなら、引き受け元のアカウントで探す

セッション名が `1655387023819363000` のような数字だけになっていることがある。別アカウントの IAM ユーザーが CLI のツール経由でロールを引き受けたときで、ツールが時刻から作った数値をセッション名にしているためと考えられる（推定）。

この場合は、ロールを引き受けた側のアカウントの CloudTrail を、その数値で検索する。`eventName` が `AssumeRole` で `requestParameters.roleSessionName` が同じ数値のイベントがあり、そのイベントの `userIdentity` が元の IAM ユーザーになる。

引き受け元までたどっても既知の利用者に行き着かなければ、不正アクセスを疑ってインシデントとして扱い、IAM ポリシーや KMS のキーポリシーを見直す。

## 閲覧だけでも出る kms:Decrypt の AccessDenied

読み取り専用のロールでコンソールを見ているだけでも、`eventSource` が `kms.amazonaws.com`、`eventName` が `Decrypt`、`invokedBy`（`sourceIPAddress`）が `lambda.amazonaws.com` の AccessDenied が記録されることがあった。メッセージは「no identity-based policy allows the kms:Decrypt action」や「The ciphertext refers to a customer master key that does not exist ... or you are not allowed to access.」。本人の閲覧時刻と突き合わせて判断する。

ログの例を手順書に貼るときは、`responseElements.credentials` のアクセスキー ID とセッショントークンを伏せる。
