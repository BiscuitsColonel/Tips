# OWASP ZAP を Playwright のプロキシにして、MFA のある Web アプリの認証後の画面を診断する

有償の動的診断ツールが使えなくなった代わりに、OSS の OWASP ZAP で、ログインと MFA の先にある業務の画面を診断できるかを試した。Playwright で画面を操作し、ZAP をそのプロキシにして通信を観測させる形で成り立った。方式の比較と、実際に出たエラーを残す。

## 前提

Docker Desktop はライセンスの都合で使えず、ZAP のデスクトップ版も社内の許可リストに無かった。Rancher Desktop の docker から公式イメージ `zaproxy/zap-stable` を、使うときだけ起動した。

`zap-baseline.py` は短時間のクロールと受動スキャンだけを行い、能動スキャンはしない。安全だが、ログイン後の業務の流れの診断の代わりにはならない。名前解決できないダミーの URL を渡すと失敗する。

## 方式

Playwright で業務の画面を順に操作し、その通信を ZAP のプロキシに通す。ZAP は通信の観測、受動スキャン、レポートの出力を受け持つ。

MFA は次の 3 案を比べた。

| 案 | 判断 |
| --- | --- |
| 検証環境だけ MFA を無効にする | 本番と同じ認証の流れを見られない |
| メールの API で認証コードを自動で取る | OAuth の設定・権限・秘密情報の管理が重く、PoC の範囲を超える |
| 人が一度 MFA を通し、Playwright の `storageState` に認証済みの状態を保存して使い回す | 採用 |

`storageState` のファイルはログイン済みのセッションそのものなので、秘密情報として扱い、`.gitignore` に入れる。期限が切れたら人がログインし直す。

## 起動と設定

```sh
docker run --rm -u zap -p 8080:8080 -v "$(pwd)/zap-output:/zap/wrk" zaproxy/zap-stable \
  zap.sh -daemon -host 0.0.0.0 -port 8080 \
  -config api.disablekey=true \
  -config api.addrs.addr.name=.* -config api.addrs.addr.regex=true
```

```typescript
// playwright.config.ts の一部
use: {
  proxy: { server: 'http://127.0.0.1:8080' },
  ignoreHTTPSErrors: true,
  storageState: 'auth/state.json',
},
```

診断が終わったら、ZAP の API からレポートを取る。

```sh
curl http://127.0.0.1:8080/OTHER/core/other/htmlreport/ -o report.html
```

## 実際に出たエラー

- ZAP の API が `from 172.17.0.1 not permitted` で拒否された。Docker のブリッジ経由のアクセスは既定で許可されていないためで、`api.addrs.addr.name=.*` と `api.addrs.addr.regex=true` を足して通った。`api.disablekey=true` と合わせて、ローカルで一時的に動かすときだけに限る
- ログイン完了の待ち受けがタイムアウトした。待っていた遷移先の URL のパターン（`**/dashboard`）が、実際の遷移先と合っていなかった。先に手で操作して、実際の遷移先を確かめてから書く

## 確かめられたことと、残ったこと

認証後の画面と API の通信を ZAP で観測できることは確かめた。認証状態がどれだけ持つか、別の日や別の PC で使い回せるか、既存のシナリオを全部再現できるかは確かめていない。

能動スキャンへ進む前に、登録・更新・削除・承認・取消・メール送信・外部連携・ファイルのアップロードなど、副作用のある操作や戻せない操作をシナリオから外すかどうかを棚卸しする。
