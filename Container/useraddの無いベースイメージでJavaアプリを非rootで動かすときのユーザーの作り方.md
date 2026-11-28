# useradd の無いベースイメージで Java アプリを非 root で動かすときのユーザーの作り方

`useradd`・`groupadd` を持たない小さなベースイメージで Java（Spring Boot）アプリを非 root で動かすときに、ユーザーの作り方と UID・ホームの選び方で踏みやすい点をまとめる。読み取り専用ルート FS と Fargate のボリュームの組み合わせは [Fargate のタスクを固めるときに順序を誤ると止まる箇所](../AWS/ECS/Fargateのタスクを固めるときに順序を誤ると止まる箇所.md) にある。

（Amazon Linux 2023 の Corretto 25 のイメージで確認）

## ユーザーの作り方の比較

| 作り方 | 起きること |
| --- | --- |
| `shadow-utils` を足して `useradd` を使う | 使わないパッケージが増え、脆弱性の検出の母数も増える |
| `/etc/passwd` と `/etc/group` に直接1行ずつ書く | パッケージを増やさずに済む |
| passwd に載せず、数値の UID だけで動かす | ホームが引けないので、JVM のシステムプロパティ `user.home` は `?` という存在しないパスになる。作業ディレクトリも `/` のままだと書き込めず、クラッシュ時の `hs_err_pid*.log` が残らない |
| 既存の `nobody`（65534）を流用する | ほかのプロセスも同じ UID で動いていることがあり、ホームも書き込めない `/` になっている |

passwd に直接書く形にし、ホームを `/home/<名前>` にして作業ディレクトリもそこに置くと、上の問題がどれも起きない。UID・GID は、distroless の `nonroot` と同じ 65532 にすると、ほかのイメージと値がそろう。

```dockerfile
RUN echo 'app:x:65532:65532::/home/app:/sbin/nologin' >> /etc/passwd \
 && echo 'app:x:65532:' >> /etc/group \
 && mkdir -p /home/app && chown 65532:65532 /home/app
WORKDIR /home/app
USER 65532:65532
```

## 決めておくとよいこと

- 起動ユーザーは Dockerfile の `USER` だけに置き、タスク定義などには書かない。2か所に置くと、片方だけ変えたときにどちらが効いているか読めない
- 手元で、プロセスの UID が想定どおりか、ヘルスチェックが通るか、JAR が書き換えられない（`Permission denied`）かを確かめる
- 読み取り専用ルート FS は、非 root 化と別の変更にする。アプリが書く場所（`/tmp` とホーム）を事前に確かめてあっても、同時に入れると、起動しなかったときに原因を切り分けられない
