# TLS を検査するプロキシの配下で JetBrains の AI 補完プラグインを使うには、Node.js と JRE の 2 か所に証明書を入れる

TLS を検査して独自のルート証明書で署名し直す社内プロキシ（SASE 型を含む）の配下で、JetBrains 系の IDE に入れた AI のコード補完・チャットのプラグインを動かしたときの対処。証明書を 1 か所に入れただけでは通らなかった。

## 1. プラグインが起動する Node.js 側

プラグインは内部で Node.js のエージェントを起動するので、プロキシのルート証明書のパスを環境変数 `NODE_EXTRA_CA_CERTS` に設定する。設定したら IDE を再起動する。

```powershell
setx NODE_EXTRA_CA_CERTS "C:\certs\proxy-root.cer"
```

```zsh
# ~/.zshrc
export NODE_EXTRA_CA_CERTS=$HOME/certs/proxy-root.cer
```

## 2. IDE が使う JRE 側

IDE が使う JRE のトラストストアにも、同じ証明書を取り込む。

```sh
sudo keytool -import -alias proxy-root -keystore $JAVA_HOME/lib/security/cacerts -file proxy-root.cer
```

`JAVA_HOME` が IDE の使っている JRE を指しているとは限らない。取り込む先が、IDE が実際に使っている JRE であることを確かめてから入れる。
