# KVMホストで開いたままのvirt-managerがメモリを使い続けるときは、ゲストを止めずにkillできる

ゲスト OS を3台載せた KVM ホストで、メモリ使用率が徐々に上がり、しきい値を超えた。調べると、原因はゲストの qemu プロセスではなく、ホスト上でエラーになったまま残っていた GUI の仮想マシンマネージャ `virt-manager` だった。

## virt-manager は管理用の画面なので、止めてもゲストは動き続ける

ゲストを動かしているのは libvirtd と qemu で、`virt-manager` はそれにつながる GUI のクライアントにすぎない。プロセスを終了しても、ゲストは止まらない。実施する前に、同じ構成のもう1台のホストで試してから実施した。

```sh
top                          # Shift+M でメモリ順。事前の状態を控える
virsh list --all             # ゲストの状態を控える
ps aux | grep [v]irt-manager
kill <PID>                   # 残っていれば kill -9
virsh list --all             # 事前と同じか
free                         # 使用率が下がったか
tail -f /var/log/libvirt/libvirtd.log
```

kill した直後に、libvirtd のログへ次の行が出た。クライアントとの接続が切れたことを示すもので、ゲストには影響しなかった。

```text
error : virNetSocketReadWire:1194 : End of file while reading data: Input/output error
```

`virt-manager` は自動では起動し直さず、kill したあとは残らなかった。

## 再発させないために

最後に、各ゲストへ SSH でログインできることを確かめて終えた。ホスト上で GUI を開く運用をやめるか、使い終えたら閉じることを手順書に書く。管理は `virsh` のような、終われば終了する CLI で行うほうがよい。ホストのメモリ監視でプロセス別の上位を記録しておくと、今回のように原因がゲストかどうかの切り分けが早い。
