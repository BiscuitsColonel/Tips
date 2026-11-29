# rebootとshutdownの前にホスト名を打たせる関数と、それでは止まらない経路

踏み台から何段も SSH でたどる構成では、いまどのサーバーにいるかを取り違えて、別のサーバーで `reboot` を打つ事故が起きうる。その対策として、root の `.bashrc` で `reboot` と `shutdown` を、ホスト名を入力しないと実行しない関数に差し替えた。

```bash
# /root/.bashrc
alias shutdown='shutdown_guard'
shutdown_guard() {
  read -p "Shutdown したいホスト名を入力してください > " input
  if [ "$(hostname)" == "$input" ]; then
    \shutdown "$@"
  else
    echo "対象サーバが異なります"
  fi
}

alias reboot='reboot_guard'
reboot_guard() {
  read -p "再起動したいホスト名を入力してください > " input
  if [ "$(hostname)" == "$input" ]; then
    \reboot "$@"
  else
    echo "対象サーバが異なります"
  fi
}
```

関数の中で本物のコマンドを呼ぶときは `\reboot` のようにバックスラッシュを付け、エイリアスを経由しないようにする。付けないと関数が自分を呼び続ける。反映は、root からいったん抜けて `su -`（AWS 上なら `sudo su -`）し直せば済む。

## rm と mv は対象から外した

同じ仕組みを `rm` と `mv` にも入れる案があったが、cron のバッチなど、これらを日常的に使う処理へ影響するおそれがあるとして外した。誤操作の被害が大きく、ふだんの作業で打つ回数が少ないコマンドに絞る。

## これで止まるのは、root の対話シェルで reboot と打った場合だけ

bash のエイリアスは、対話シェルでコマンドの先頭の語にだけ展開される。次の経路は素通りする。

```sh
sudo reboot                 # sudo の後ろの語はエイリアス展開されない
systemctl reboot            # 別のコマンド
init 6
/sbin/reboot                # パスを書くとエイリアスにならない
```

一般ユーザーから `sudo reboot` を打つ運用なら、この対策は効かない。そういう環境では、root の `.bashrc` ではなく、ログインしたときのプロンプトに本番であることとホスト名を目立つ色で出すほうが、取り違えそのものを減らせる。

全台に入れる前に、OS の世代の違う検証機（Amazon Linux 2 と CentOS 6）で、外す前の `rm`・`mv` を含む4つのコマンドを試し、ホスト名を間違えたときに止まることを確かめた。全台へ入れたあとの動作確認は、止めてもよい1台だけで行う。
