# freee の開発アプリの権限を変えると既存のトークンが使えなくなるので、定期バッチの前に取り直す

freee 会計の API を定期バッチ（Lambda）から呼ぶ構成で、開発アプリの権限を変えたときに踏んだ順序の落とし穴と、トークンの持ち方。

## トークンの持ち方

バッチはリフレッシュトークンでアクセストークンを取り直して API を呼ぶ。最初の 1 回は、開発アプリの「Web アプリ認証用 URL」をブラウザで開いて事業所を選び「許可する」を押し、表示された認可コードでトークンを取る。取ったリフレッシュトークンはシークレットストアに置き、バッチはそこから読む。

```sh
curl -i -X POST \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=authorization_code" \
  -d "client_id=<client_id>" \
  -d "client_secret=<client_secret>" \
  -d "code=<authorization_code>" \
  -d "redirect_uri=urn:ietf:wg:oauth:2.0:oob" \
  'https://accounts.secure.freee.co.jp/public_api/token'
```

## 権限を変えた直後から API が通らなくなる

開発アプリの権限（使う API の範囲）を変えて「下書き保存」した直後から、それまでのトークンでは API を実行できなくなった。権限を変えたら、すぐに認可 URL から許可し直してトークンを取り直し、シークレットのリフレッシュトークンを差し替える。定期バッチが動く直前には権限を変えない。

## 開発用のアプリを分ける

freee が用意しているダミーデータ入りのテスト事業所に紐付けた開発用のアプリを別に作り、本番用とは分けて運用した。権限の変更もまず開発用で試せる。
