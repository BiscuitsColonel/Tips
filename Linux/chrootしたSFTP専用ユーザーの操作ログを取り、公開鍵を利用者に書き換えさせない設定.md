# chrootしたSFTP専用ユーザーの操作ログを取り、公開鍵を利用者に書き換えさせない設定

外部の相手とのファイル受け渡しに使う SFTP サーバーで、接続元ごとのユーザーをホームディレクトリに閉じ込め（chroot）、誰がどのファイルを取ったかをログに残し、公開鍵の登録をサーバー管理者だけができるようにしたときの設定と、ハマった点。

## internal-sftp にログレベルを付けないと、ファイル操作は記録されない

`internal-sftp` は既定ではファイルの読み書きを記録しない。`Subsystem` と `ForceCommand` の両方に `-l INFO` を付ける。`Match` で `ForceCommand` を書いているユーザーには `Subsystem` 側の指定が効かないので、片方だけ直すと、そのユーザーの分だけログが出ない。

```text
# /etc/ssh/sshd_config
Subsystem sftp internal-sftp -l INFO

Match User partner_*
    ChrootDirectory ~
    ForceCommand internal-sftp -l INFO
    AllowTcpForwarding no
    X11Forwarding no
    PermitTTY no
```

## chroot したユーザーのログは、chroot の中にソケットを作らないと syslog に届かない

chroot されたセッションからは `/dev/log` が見えないので、ログレベルを上げても何も出ない。rsyslog に、各ユーザーの chroot 先の中へ受け口のソケットを作らせる。

```text
# /etc/rsyslog.d/sftp.conf
input(type="imuxsock" Socket="/home/partner_a/dev/log" CreatePath="on")
input(type="imuxsock" Socket="/home/partner_b/dev/log" CreatePath="on")

if $programname == 'internal-sftp' then /var/log/sftp.log
& stop
```

ユーザーを足すたびにこのファイルにも1行足す必要がある。ユーザー追加の手順書に、sshd の設定と並べて書いておく。`/var/log/sftp.log` は logrotate の対象に加え、保管期間に合わせて世代数を決める。

## 公開鍵は、利用者が書き込めない場所に置く

既定の `~/.ssh/authorized_keys` は利用者自身が書き換えられるので、ログインできた人が鍵を足したり差し替えたりできる。`AuthorizedKeysFile` を root が管理するディレクトリへ向け、ユーザーごとのディレクトリに鍵を置く。

```text
AuthorizedKeysFile /usr/local/etc/ssh/authorized_keys/%u
```

このパスを書き間違えても `sshd -t` は通る。構文しか見ないので、存在しないパスを指定しても通り、そのユーザーの公開鍵での認証だけが失敗する。設定を変えたら、`systemctl reload sshd` のあとに別のターミナルで実際に鍵でログインできるかを確かめ、元のセッションは確認が終わるまで閉じない。パスワードでログインできる作業用ユーザーを一時的に作っておくと、鍵の設定を誤っても戻れる。使い終えたら消す。

## 確かめ方

サーバー上に置いたテストファイルを、ユーザーごとに `sftp` で取得し、`/var/log/sftp.log` にユーザー名とファイル名つきの `open`・`close` が出ることを見る。
