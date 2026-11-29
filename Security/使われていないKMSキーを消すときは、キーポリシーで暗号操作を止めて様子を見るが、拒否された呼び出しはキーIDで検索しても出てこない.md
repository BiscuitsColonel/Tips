# 使われていない KMS キーを消すときは、キーポリシーで暗号操作を止めて様子を見るが、拒否された呼び出しはキー ID で検索しても出てこない

アプリから参照されなくなった KMS のカスタマー管理キーを、無効化 → 30日の観察 → 削除の予約、の順で廃止したときの記録。観察の方法と、切り戻しの順序で気づいた点を残す。

## 進め方

1. キーの状態・キーポリシー・グラント・エイリアスを保存し、CloudTrail の直近 90 日に `Encrypt`・`Decrypt`・`GenerateDataKey`・`ReEncrypt` が無いことを確かめる
2. キーポリシーを、管理者の管理操作と読み取りの参照だけに差し替える。暗号操作は誰にも許さない
3. キーを無効化（`DisableKey`）し、時刻を控える
4. 30日間、呼び出しが無いことを確かめる
5. 削除を予約する（待機 30日）。待機の間は取り消せる

2 で差し替えるのは、もとのキーポリシーでは今の管理者のロールに `DisableKey`・`EnableKey`・`CancelKeyDeletion` が許されていなかったためである。もとの管理者の文は、すでに削除されたロールを指していた。差し替えは `--bypass-policy-lockout-safety-check` を付けずに行う。KMS が「呼び出した本人が新しいポリシーで再び `PutKeyPolicy` できるか」を確かめ、締め出しになるポリシーを拒否してくれる。

## 拒否された呼び出しは、キー ID の検索に出てこない

観察には CloudTrail の `lookup-events` でキー ID を指定して検索したが、これで出るのはキーポリシーで許された主体の呼び出しだけだった。2 のあとでアプリがキーを呼ぶと `AccessDeniedException` になり、CloudTrail にはキー ID の入っていないイベント（Resources が空）として残る。読み取りのロールでわざと拒否させて確かめた。

イベント名で検索すれば拾えるが、ほかのキーを使う正常な呼び出しも全部出てくるので、本番では件数が多すぎて目で追えなかった。そこで、呼ぶ側の失敗を次の2つで見た。

- アプリのログで `DisabledException`・`KMSInvalidStateException`・KMS の操作を含む `AccessDeniedException` を検索する
- バッチ（Step Functions の実行）の失敗が、無効化のあとに増えていないかを見る

```sh
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue="$KEY_ID" \
  --start-time "$DISABLED_AT" --output json \
| jq -r '.Events[] | .CloudTrailEvent | fromjson
    | select((.errorCode != null) or (.eventName | test("^(Encrypt|Decrypt|GenerateDataKey|ReEncrypt)")))
    | [.eventTime, .eventName, (.errorCode // "-"), .userIdentity.arn] | @tsv'
```

## 切り戻しは「キーを有効に戻す」が先

もとのキーポリシーには、今の管理者のロールへの `EnableKey` が無い。先にキーポリシーを戻すと、管理者でもキーを有効に戻せなくなる。切り戻しは、キーを有効にしてからキーポリシーを戻す。

もとのキーポリシーには、削除済みのロールの ID（`AROA` で始まるもの）がプリンシパルとして残っていた。そのまま `PutKeyPolicy` すると、存在しないプリンシパルとして `MalformedPolicyDocumentException` で拒否されることがある。そのときは、存在しないプリンシパルだけを除いた版で戻す。除いたプリンシパルはもう無いので、許可の範囲は変わらない。

## Security Hub の通知を先に伝えておく

削除を予約すると、Security Hub の KMS.3（キーが削除予定になっている）が Critical で失敗になる（[Security Hub CSPM controls for AWS KMS](https://docs.aws.amazon.com/securityhub/latest/userguide/kms-controls.html)、2026-11-29 確認）。通知を受ける担当に、予約の前に「意図した削除で、削除が終われば消える」と伝えておいた。
