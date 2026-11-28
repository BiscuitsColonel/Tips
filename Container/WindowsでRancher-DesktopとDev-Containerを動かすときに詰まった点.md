# Windows で Rancher Desktop と VS Code の Dev Container を動かすときに詰まった点

Docker Desktop が使えない Windows の PC で、Rancher Desktop を入れて VS Code の Dev Container（PostgreSQL と Redis を含む構成）を起動するまでに詰まった点の記録。

（Windows、WSL、Rancher Desktop、VS Code の Dev Containers 拡張）

## 詰まった順

1. ライセンスの都合で、Docker Desktop の代わりに Rancher Desktop を入れた
2. Rancher Desktop の設定で、使わない Kubernetes を無効にした。そのままでは正常に起動せず、プロセスを終了して再起動した
3. VS Code で Dev Container を開くと、WSL まわりのエラーが出た。VS Code 側の Dev Container のマウントに関する設定のチェックを外して進めた
4. コンテナの起動時に「Docker のソケットが見つからない」というエラーが出た。Rancher Desktop の設定で、使っている WSL のディストリビューションへの公開（WSL 連携）にチェックを入れて再起動すると、VS Code から Dev Container を開き直して起動できた

## 起動できてから分かったこと

- DB などを含むコンテナを一緒に立ち上げると、PC のメモリの負荷がかなり高かった。ローカルでの起動にこだわらず、デプロイ済みの dev 環境の画面を見ながら開発する選択肢を残した
- 初回の起動は十数分かかることがある
- TLS を検査するプロキシを通るネットワークでは、証明書のエラーが出ることがある
- WSL の中で AWS の SSO ログインのコマンドを実行すると、ブラウザを開けずにエラーになった。表示された URL を手元のブラウザで開いて認証を進めて解決した
- 長いコマンドをコピーして貼ると文字が化けたり抜けたりすることがあったので、いったんメモ用のドキュメントに貼ってから使う、という工夫をしている人もいた
