# 複製した VM へ Web サーバーを移し、旧サーバーの IP を別名で引き継いで切り替えた手順と踏んだ点

物理の Web サーバーを、別サーバー用のテンプレートから複製した VM（CentOS 6）へ移したときの手順。DNS や前段の設定を変えずに済むよう、旧サーバーが使っていた IP を新サーバーが別名インターフェースで引き継ぐ形にした。

## 切り替えの順序

旧サーバーの IP をそのまま新サーバーに付けると、両方が同じ IP を持つ瞬間ができる。旧サーバーを一時的な IP へ逃がしてから、新サーバーで別名を上げる。

1. 新サーバーに別名インターフェースの設定を、`ONBOOT=no` で先に置いておく（切り替えが終わるまでは no。再起動で勝手に上がると IP が重なる）
2. 旧サーバーで Web サービスを止める（ここから画面が止まるので、以降は手早く進める）
3. 旧サーバーの IP を一時的な IP へ変える（`ifconfig` で即時）
4. 新サーバーで別名インターフェースを上げる
5. 画面が動くことを確かめる
6. 旧サーバーの一時 IP を設定ファイルにも書いて恒久化する
7. 新サーバーの別名を `ONBOOT=yes` にする

切り戻すときは、そこまでの手順を逆順にたどる。

`ifconfig` で IP を変えると、その瞬間に今の SSH セッションが切れる。変更後の IP で入り直せるよう、接続先を先に用意しておく。一時 IP に誰も使っていない値を選ぶため、事前に同じセグメントから `ping` を打って応答が無いことを確かめた。

6 で旧サーバーの設定ファイルを書き換えて `network restart` するときは、失敗するとリモートから入れなくなる。データセンターの作業員に頼める時間帯に行う。

## 別の仮想基盤へ移した CentOS 6 の VM で、NIC が eth2・eth3 になって上がらない

VM を別の仮想基盤へ移すと、仮想 NIC の MAC アドレスが変わる。CentOS 6 は udev の `/etc/udev/rules.d/70-persistent-net.rules` に古い MAC と eth0・eth1 の対応を覚えているので、新しい NIC は eth2・eth3 として認識され、`ifcfg-eth0` の設定が当たらずにネットワークが上がらなかった。

```sh
cd /etc/sysconfig/network-scripts
vi ifcfg-eth0   # HWADDR を新しい MAC に直す（eth1 も同じ）
mv /etc/udev/rules.d/70-persistent-net.rules /etc/udev/rules.d/70-persistent-net.rules.old
reboot
ifconfig        # eth0・eth1 が上がったか
```

再起動しても eth2・eth3 のままなら、作り直された `70-persistent-net.rules` を開き、名前を eth0・eth1 に書き換えて再起動する。

移行先の基盤には、起動時にゲスト OS へネットワーク設定を流し込む機能（VMware の「再カスタマイズ」）があったが、移してきた VM ではゲストに open-vm-tools を入れてあっても有効にならず、上の手作業で直した。通常の起動のあと疎通しないサーバーもあったが、もう一度再起動すると疎通した。ネットワークを認識できないままなら、移行を止めて移行元の VM を起動し直すことを切り戻しにしておく。

## カーネルの更新を止めていると、バックアップエージェントが入らない

データセンターのバックアップエージェントは、`kernel` と `kernel-devel` の版がそろっている必要があった。この VM は `yum.conf` に `exclude=kernel*` を書いてカーネルの更新を止めていたため、`kernel-devel` も入らない。一時的に `exclude` の行をコメントにして `kernel-devel` を入れ、`rpm -qa | grep kernel` で版がそろったことを確かめてから元に戻した。`exclude=kernel*` は名前が `kernel` で始まるパッケージを全部外すので、`kernel-devel` や `kernel-headers` も対象になる。

## Apache の設定ディレクトリを丸ごと持ってくるとき

旧サーバーと新サーバーの Apache はマイナー版の違いだけだったので、`/etc/httpd` を丸ごと持ってきて入れ替えた。作業用の Windows PC を経由してコピーしたところ、ディレクトリの中のシンボリックリンクが消えた。パッケージが作るリンクを張り直す必要がある。

```sh
cd /etc/httpd
ln -s ../../var/log/httpd logs
ln -s ../../usr/lib64/httpd/modules modules
ln -s ../../var/run/httpd run
```

WAR の外にあるアプリの依存は [Tomcat の Web アプリを別サーバーへ移すときに、WAR の外にある依存を洗い出す](../Middleware/TomcatのWebアプリを別サーバーへ移すときに、WARの外にある依存を洗い出す.md) にまとめた。
