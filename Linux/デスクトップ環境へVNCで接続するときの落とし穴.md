# Linux のデスクトップへ VNC で接続するときの落とし穴（Vino の暗号化、Enter 後の黒画面、RHEL 6 の TigerVNC）

サーバーに GUI を入れて VNC で操作するときに、クライアントが繋がらない・接続が切れる・VNC サーバーが起動しない問題の回避策。

（Ubuntu の節は 2021-09 〜 2021-10 時点のメモ。Ubuntu デスクトップ、CentOS 7 で検証）

## Ubuntu: Windows/Mac の VNC クライアントから繋がらない

Ubuntu の Vino（画面共有）は暗号化通信を要求する。Windows や Mac の VNC クライアントは暗号化に対応していないものが多く、設定を合わせても接続エラーになる。Ubuntu 側で暗号化の要求を切ると繋がる。

```sh
$ gsettings set org.gnome.Vino require-encryption false
```

`gsettings` が通らないときは、`DISPLAY` を付けて実行する。

```sh
$ DISPLAY=:0 gsettings set org.gnome.Vino require-encryption false
```

CentOS 7 も Vino を使う場合は、Ubuntu と同じ暗号化の無効化が必要になる。

### Enter キーで接続が切れ、再接続すると画面が真っ黒になる

VNC 接続中に Enter を押すと接続が切れ、再接続するとログイン後の画面ではなくなって、黒い画面になる。本体側がログイン画面に戻ってしまっているのが原因。別の PC から SSH で入り、ディスプレイマネージャーを再起動する。

```sh
$ sudo service lightdm restart
```

lightdm は `sudo apt -y install lightdm` で入れて切り替えたものを使っている。

## RHEL 6 以前の場合: RealVNC を外して TigerVNC を入れると起動しない

RHEL 6 系のサーバーで、先に入っていた RealVNC を削除して TigerVNC に入れ替えたとき、TigerVNC が起動しなかった。chkconfig と service で管理する古い OS での話である。

`yum list installed | grep vnc` で RealVNC のサーバーを見つけて `yum remove` し、`yum install tigervnc-server` と `chkconfig --level 35 vncserver on` で入れ替えた。起動すると次のようなエラーが出た。

```text
Fatal server error: could not open default font 'fixed'
xsetroot: unable to open display
vncconfig: error while loading shared libraries: libX11.so.6: cannot open shared object file
```

パッケージを削除したあとも、RealVNC の実行ファイルが `/usr/local/bin/vncserver` に残っていた。起動スクリプト `/etc/init.d/vncserver` は、その残った RealVNC 側の `vncserver` を起動していたので、TigerVNC が起動しなかった。

起動スクリプトの中の `vncserver` を、TigerVNC の絶対パス `/usr/bin/vncserver` に書き換えて起動できた。起動時のログには起動した VNC の種類が出るので、どちらが動いたかはログで確かめられる。

それでも起動しないときのために `libXfont`、`xorg-x11-xinit`、`xorg-x11-fonts-Type1` を入れる手順もメモにあったが、必要だったかは確かめていない。

### GUI のアプリを sudo で起動すると X に繋がらない

VNC のデスクトップ上で、GUI のアプリを sudo（root）で起動すると `cannot connect X11` で失敗した。画面を持っているのは VNC のユーザーで、アプリを起動したのは root なので、X サーバーへの接続を許されていない。`xhost +` で許可する方法もあるが、アプリを画面と同じユーザーで起動するように変えて、`xhost` は使わずに済ませた。
