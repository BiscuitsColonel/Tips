# RHEL 6 系で RealVNC を外して TigerVNC を入れると、残った起動スクリプトが古い vncserver を呼んで起動しない

RHEL 6 系のサーバーで、先に入っていた RealVNC を削除して TigerVNC に入れ替えたとき、TigerVNC が起動しなかった。原因と直し方、GUI のアプリを別ユーザーで起動したときのエラーを残す。chkconfig と service で管理する古い OS での話である。

## 起きたこと

`yum list installed | grep vnc` で RealVNC のサーバーを見つけて `yum remove` し、`yum install tigervnc-server` と `chkconfig --level 35 vncserver on` で入れ替えた。起動すると次のようなエラーが出た。

```text
Fatal server error: could not open default font 'fixed'
xsetroot: unable to open display
vncconfig: error while loading shared libraries: libX11.so.6: cannot open shared object file
```

## 原因と直し方

パッケージを削除したあとも、RealVNC の実行ファイルが `/usr/local/bin/vncserver` に残っていた。起動スクリプト `/etc/init.d/vncserver` は、その残った RealVNC 側の `vncserver` を起動していたので、TigerVNC が起動しなかった。

起動スクリプトの中の `vncserver` を、TigerVNC の絶対パス `/usr/bin/vncserver` に書き換えて起動できた。起動時のログには起動した VNC の種類が出るので、どちらが動いたかはログで確かめられる。

それでも起動しないときのために `libXfont`、`xorg-x11-xinit`、`xorg-x11-fonts-Type1` を入れる手順もメモにあったが、必要だったかは確かめていない。

## GUI のアプリを sudo で起動すると X に繋がらない

VNC のデスクトップ上で、GUI のアプリを sudo（root）で起動すると `cannot connect X11` で失敗した。画面を持っているのは VNC のユーザーで、アプリを起動したのは root なので、X サーバーへの接続を許されていない。`xhost +` で許可する方法もあるが、アプリを画面と同じユーザーで起動するように変えて、`xhost` は使わずに済ませた。
