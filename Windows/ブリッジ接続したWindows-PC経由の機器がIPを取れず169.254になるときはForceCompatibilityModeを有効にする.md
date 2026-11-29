# ブリッジ接続した Windows PC 経由の機器が IP を取れず 169.254 になるときは ForceCompatibilityMode を有効にする

有線 LAN が 2 本ある PC で、2 本をネットワークブリッジにして PC 経由で PS4 などの LAN 機器をインターネットに繋ぐとき、ブリッジを作っても機器側で IP アドレスが取れないことがある。

（2020-08 時点のメモ。Windows 10 時点。）

## 切り分け

管理者権限のコマンドプロンプトで `ipconfig` を実行し、ブリッジアダプターに DHCP から付与された IP アドレスを確認する。`169.254.…`（APIPA）になっていたら DHCP サーバーに繋がっていない。`netsh bridge` で `ForceCompatibilityMode` を enabled にすると繋がった。

```text
C:\WINDOWS\system32>netsh bridge show adapter

 ID AdapterFriendlyName         ForceCompatibilityMode
------------------------------------------------------
  1 イーサネット                      disabled
  2 イーサネット 3                    disabled

C:\WINDOWS\system32>netsh bridge set adapter 1 enable
```

今回はインターネット側（ID 1 のイーサネット）に対して有効にして、ブリッジ接続できた。
