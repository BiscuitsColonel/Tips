# Windows でコンテナ環境を動かすときに詰まった点

Windows の PC で WSL に Ubuntu を入れ、Docker Desktop や Rancher Desktop と VS Code の Dev Container を動かそうとしたときに出たエラーと、実際に効いた対処を残す。Windows と WSL の版は記録していない。

## Ubuntu を入れると Wsl/Service/0x8007273d

```text
Error code: Wsl/Service/0x8007273d
実行しようとした操作は、参照したオブジェクトの種類ではサポートされていません。
```

`netsh winsock reset` を実行してから入れ直すと通った。再起動を求められたが、再起動しなくても入った。

```powershell
netsh winsock reset
wsl --install -d Ubuntu
```

Docker Desktop が starting のまま進まないときも、`netsh winsock reset` のあとに Docker Desktop を起動し直すと動いた。再起動は要らなかった。

## ext4.vhdx が見つからない、インストールが終了コード 4294967295 で失敗する

`Wsl/Service/CreateInstance/MountVhd/ERROR_FILE_NOT_FOUND` や `WSL_E_INSTALL_PROCESS_FAILED` が出たときは、登録を消してから入れ直した。

```powershell
wsl --unregister Ubuntu
wsl --install -d Ubuntu
```

`--unregister` はそのディストリビューションの中身を消すので、残したいファイルがあれば先に退避する。

## Dev Container が起動できてから分かったこと

- DB などを含むコンテナを一緒に立ち上げると、PC のメモリの負荷がかなり高かった。ローカルでの起動にこだわらず、デプロイ済みの dev 環境の画面を見ながら開発する選択肢を残した
- 初回の起動は十数分かかることがある
- WSL の中で AWS の SSO ログインのコマンドを実行すると、ブラウザを開けずにエラーになった。表示された URL を手元のブラウザで開いて認証を進めて解決した
