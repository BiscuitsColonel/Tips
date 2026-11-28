# Cognitoのカスタムログイン画面では、パスワードを伴う経路をAdmin系APIに寄せ、プール側の許可フローと対で変える

Cognito の Hosted UI を使わず、自前のログイン画面から SDK で認証する構成での判断記録。画面の作りを自由に変えたかったので、Hosted UI のドメイン固定と自由度の低さが合わなかった。そのうえで、パスワードを送る API を Admin 系に寄せた理由と、変更時の落とし穴をまとめる。

（Amazon Cognito ユーザープールと AWS SDK の構成）

## 決定

- ログイン画面は自前（サーバーサイドのテンプレート）で作り、認証は Cognito SDK を直接呼ぶ。ロールと権限は Cognito Groups ではなく、DB と Spring Security の RBAC で管理する
- **パスワードを伴う経路は `AdminInitiateAuth` と `AdminRespondToAuthChallenge` を使う。** トークンの再発行（`InitiateAuth` の `REFRESH_TOKEN_AUTH`）は非 Admin 版のままにする

## Admin 版を選んだ理由

非 Admin 版の `InitiateAuth` は IAM 署名なしで呼べる。アプリクライアントのシークレットが漏れた時点で、誰でもブルートフォースでき、防御がアプリ側のレート制限だけになる。Admin 版は IAM 署名が必須で、ECS のタスクロールの外からは呼べない。平文のパスワードをサーバーへ送る点は両者で変わらず、カスタム UI を採る以上、どちらでもサーバーを経由する。

再発行は、リフレッシュトークンをすでに握っていることを前提にする経路なので、パスワードの総当たりには使えず、非 Admin のままで問題にならない。

## 変更時の落とし穴

実装で呼ぶ API と、アプリクライアントに許可する認証フロー（`explicit_auth_flows` に並べる `ALLOW_ADMIN_USER_PASSWORD_AUTH` と `ALLOW_REFRESH_TOKEN_AUTH`）は、一緒に変えないと噛み合わない。**どちらか一方だけを変えると、誰もログインできなくなる。** 実装が非 Admin 版へ戻るとプール側が拒否する。実装側は「パスワード経路が Admin API を通る」ことを固定するテストで守り、インフラ側とは変更をそろえる。

関連して、パスワード再設定の `ForgotPassword`（非 Admin 版）は、のちにメール MFA との相性の問題で自前実装に置き換えた（別の Tip）。
