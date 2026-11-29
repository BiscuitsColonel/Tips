# Apacheの同時接続の上限を設定ファイルとカーネルの値から読み解き、あふれたときの挙動を確かめる

「このサーバーは同時に何接続まで受けられるか、超えたら利用者側には何が起きるか」と聞かれたときに、Apache 2.4 の設定とカーネルの値から答えを組み立てた手順。

## まず MPM を確かめ、設定が無ければ既定値で読む

上限を決める設定は MPM（リクエストを処理するプロセス・スレッドの方式）ごとに違うので、先に MPM を確かめる。

```sh
apachectl -V | grep -i mpm      # Server MPM: prefork
```

prefork なら、同時に処理できる数は `MaxRequestWorkers`（2.3.13 までの名前は `MaxClients`）で、`ServerLimit` がその上限になる。設定ファイルを探して、どこにも書かれていなければ既定値が効いている。

```sh
cd /etc/httpd
grep -rn -e ServerLimit -e MaxRequestWorkers -e MaxClients -e StartServers conf conf.d conf.modules.d
```

このときはどこにも書かれておらず、prefork の既定値（`ServerLimit 256`、`MaxRequestWorkers 256`）で動いていたので、同時に処理できるのは 256 接続と答えた（[prefork の説明](https://httpd.apache.org/docs/2.4/mod/prefork.html)、2026-11-29 確認）。

## 256 を超えた分は listen のバックログで待ち、その上限はカーネルの値で頭打ちになる

処理中の数が上限に達すると、新しい接続はすぐには断られず、accept を待つキュー（listen のバックログ）に入る。キューの長さは Apache の `ListenBacklog`（既定 511。[mpm_common](https://httpd.apache.org/docs/2.4/mod/mpm_common.html#listenbacklog)、2026-11-29 確認）とカーネルの `net.core.somaxconn` の小さいほうになる。このサーバーは `somaxconn` が 128 だったので、キューは 128 で頭打ちだった。

```sh
cat /proc/sys/net/core/somaxconn            # 128
sysctl net.ipv4.tcp_abort_on_overflow       # 0
```

## キューもあふれたときは、拒否されずにタイムアウトする

`tcp_abort_on_overflow` が 0（既定）だと、キューがあふれた接続はリセットで拒否されない。サーバーはハンドシェイクの最後の ACK を捨てるので、クライアントは接続できたつもりで要求を送り、応答を待ったまま自分のタイムアウトで失敗する。1 にすると、あふれた時点でリセットを返して拒否する。

利用者側から見ると、「すぐにエラーになる」のではなく「待たされた末にタイムアウトする」になる。呼び出し側のタイムアウトとリトライの設計は、この挙動を前提に決める。上限を上げるなら、`MaxRequestWorkers` だけでなく、メモリ（prefork は1接続1プロセス）と `somaxconn` も一緒に見直す。
