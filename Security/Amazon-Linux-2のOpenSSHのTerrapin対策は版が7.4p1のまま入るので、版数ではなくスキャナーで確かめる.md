# Amazon Linux 2 の OpenSSH の Terrapin 対策は版が 7.4p1 のまま入るので、版数ではなくスキャナーで確かめる

Amazon Linux 2 のサーバーの SSH で、Terrapin（SSH のハンドシェイクを途中で書き換えられる脆弱性）の対策を当てたあとの確かめ方の記録。

## 版数では判断できない

Amazon Linux 2 の OpenSSH は、パッケージを更新しても上流の版は 7.4p1 のままで、修正はディストリビューションのリリース番号の側で入る。このサーバーでは `openssh-7.4p1-21.amzn2.0.3` から `7.4p1-22.amzn2.0.10` に上げたところで、指摘が解消した。上流の版だけで判定するスキャナーや一覧は、更新後も指摘を出し続けるので、版数ではなく、実際の接続で確かめる。

## Terrapin-Scanner で前後を確かめる

別のサーバー（踏み台）に、Terrapin を見つけた研究者が公開しているスキャナーを入れ、対象の SSH に接続して判定させた。更新の前に「脆弱」と出ることを確かめておくと、更新後の結果が比べられる。

```sh
sudo yum install -y golang
go install github.com/RUB-NDS/Terrapin-Scanner@latest
export PATH="$PATH:$(go env GOPATH)/bin"
Terrapin-Scanner -connect 192.0.2.10
```

対象のサーバーでは次のように更新し、別の端末から SSH で入れることを確かめてから、もう一度スキャンした。切り戻しは `yum downgrade openssh` にした。

```sh
rpm -q openssh
yum list available openssh
sudo yum update openssh
rpm -q openssh
```

SSH をメンテナンスのログインにしか使わないサーバーだったので、動作確認は SSH でログインできることだけにした。SSH で業務のファイル転送をしているサーバーなら、その転送も確かめる。
