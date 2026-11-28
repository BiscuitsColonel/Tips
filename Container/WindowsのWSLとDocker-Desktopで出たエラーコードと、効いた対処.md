# Windows の WSL と Docker Desktop で出たエラーコードと、効いた対処

Windows の PC で WSL に Ubuntu を入れ、Docker Desktop を動かそうとしたときに出たエラーと、実際に効いた対処を残す。Windows と WSL の版は記録していない。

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

## ext4.vhdx が見つからない、インストールが終了コード 4294967295 で失敗する

`Wsl/Service/CreateInstance/MountVhd/ERROR_FILE_NOT_FOUND` や `WSL_E_INSTALL_PROCESS_FAILED` が出たときは、登録を消してから入れ直した。

```powershell
wsl --unregister Ubuntu
wsl --install -d Ubuntu
```

`--unregister` はそのディストリビューションの中身を消すので、残したいファイルがあれば先に退避する。

## Docker Desktop が starting のまま進まない

ここでも `netsh winsock reset` のあとに Docker Desktop を起動し直すと動いた。再起動は要らなかった。Windows からサインアウトしてサインインし直したら直ったこともあった。

それでも動かないときは、Docker Desktop を使わず、WSL の Ubuntu に docker-ce を直接入れた。ログインのたびに自動で起動させるため、`~/.bashrc` に次を足した。

```bash
if [ "$(service docker status | awk '{print $4}')" = "not" ]; then
  sudo service docker start > /dev/null
fi
```

## winget の出力が文字化けする

winget の実行中だけ、PowerShell のウィンドウのフォントが Consolas に変わって日本語が化けた。ウィンドウのプロパティで日本語のフォント（BIZ UDゴシックなど）を明示すると直った。
