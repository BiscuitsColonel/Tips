# OS を書かないベースイメージのタグで、ベース OS が AL2 から AL2023 に変わったときに確かめたこと

`FROM amazoncorretto:21` のように OS を書かないタグを使っていたら、Dockerfile を変えていないのに、ビルドし直したイメージのベース OS が Amazon Linux 2 から Amazon Linux 2023 に変わっていた。そのとき確かめた観点と、同じ流れで出てきた Python 3.9 の EOL の検出、Tomcat の公式イメージの扱いを残す。

## タグの指す先が変わる

`amazoncorretto:8`・`amazoncorretto:17`・`amazoncorretto:21` のように OS を書かないタグは、2026 年の半ばに AL2023 のイメージを指すようになった（手元のビルド記録から読んだ時期）。そのため、同じ Dockerfile でも、最後にビルドした時期によってイメージの OS が違うことになる。

一方、`amazoncorretto:8u472` のように版まで書いたタグや、`tomcat:9-jdk8-corretto` は AL2 のイメージを指したままで、作り直しても AL2023 にならない。

脆弱性の修正を取り込み続けるために、タグを固定しない運用を選ぶこと自体はよい。ただし OS の切り替わりも一緒に入ってくるので、切り替わったことに気づける仕組みが要る。

## 稼働中のイメージの OS を、pull せずに読む

ECR の読み取り API（`batch-get-image` でマニフェストを取り、`get-download-url-for-layer` で一番下のレイヤーを取る）だけで、イメージの `/etc/os-release` を読める。ECS のサービスから `describe-task-definition` の `containerDefinitions[].image` を引き、環境ごとに稼働中のイメージの OS を一覧にした。Tomcat の版も、上のレイヤーから順に `lib/catalina.jar` の `ServerInfo.properties` か、実行 jar の中の `tomcat-embed-core-<版>.jar` を探して読めた。

## AL2 から AL2023 で確かめた観点

| 観点 | 確かめたこと |
| --- | --- |
| 言語ランタイムの出所 | JVM はベースイメージ同梱の Corretto で、OS 提供の Java を使っていない |
| OS のコマンドの呼び出し | `ProcessBuilder`・`Runtime.exec`・`/bin/sh` の呼び出しがソースに無い |
| 起動スクリプト | 環境変数を設定して `java -jar` するだけ |
| コンテナのヘルスチェック | タスク定義にコンテナのヘルスチェックが無く、ALB が HTTP で見ている。AL2023 の最小構成に `curl` が無くても困らない |
| TLS | 外への通信は Java の JSSE で処理していて、OpenSSL の版（1.0.2k から 3.x）に依存しない |
| ネイティブライブラリ | 推移的な依存に JNI のライブラリがあった。古い glibc 向けのバイナリは新しい glibc でも動く方向なので、起動して確かめた |
| 文字コード・タイムゾーン | Java 18 以降は `file.encoding` の既定が UTF-8。タイムゾーンはアプリで `Asia/Tokyo` を持っている |
| パッケージ管理 | AL2023 では `yum` は `dnf` へのリンクとして残る。ビルド時の `yum update` はそのまま動いた |

結合試験は AL2 のイメージで済ませていたので、AL2023 のイメージは検証環境のスモークテストで確かめ、そのイメージを本番へ昇格させた。

## Python 3.9 の EOL の検出は、dnf ごと消して解消した

AL2023 のイメージで、Python 3.9（上流のサポート終了済み）が脆弱性管理の検出に出た。最新の `amazoncorretto:21` にも入っているので、ベースイメージを新しくしても消えない。

アプリは Python を使っておらず、Python 3.9 を必要としているのはパッケージマネージャの dnf（`python3-dnf`）だけだった。dnf は保護されたパッケージなので `dnf remove python3` は止まるが、`rpm -e` でまとめて消すと依存のエラーなく消せた。消した後も `java -version` と `curl --version` は動いた。

```dockerfile
# アプリは Python を使わない。dnf が必要とする Python 3.9 を取り除く。
# この行より後では dnf と yum を使えないので、パッケージの追加はこの行より前に書く。
RUN rpm -e dnf yum python3-dnf python3-hawkey python3-libdnf python3-libcomps \
    python3-gpg python3-rpm python3 python3-libs python3-pip-wheel python3-setuptools-wheel
```

比べた案は次のとおり。

| 案 | 判断 |
| --- | --- |
| Dockerfile の最後で dnf と Python を消す | 採った。数行で済み、検出の元が無くなる |
| リスクを受け入れて残す | 見送り。検出は毎回残る |
| Python を含まない別のベースイメージに替える | 見送り。rpm で入れている別の製品の手順を作り直すことになる |
| 新しい Python を追加で入れる | 見送り。dnf が使う 3.9 は残るので、検出は消えない |

代わりに、消した後のイメージでは dnf でツールを足せなくなる。本番のコンテナで障害を調べるときに困るので、運用として受け入れるかを決めた。消すパッケージ名を固定で並べているので、ベースイメージの更新で名前が変わるとビルドが止まる。止まるのは安全側の失敗なので、そのときに名前を見直す。

確かめ方は、作ったイメージで `rpm -qa | grep -i python` が 0 件であること。

## Tomcat の公式イメージの corretto 版が打ち止めになった

`tomcat:9-jdk8-corretto` の実体は AL2 の Corretto で、2026-08 に調べた時点では、AL2 の EOL に合わせて corretto 版の提供が終わり、最後の版は 9.0.120 だった（docker-library/tomcat の履歴から読んだ当時の調査）。それ以降の Tomcat の修正を取り込むには、AL2023 の Corretto の上に Tomcat を自分で入れる形に書き換えるしかない。

| | 公式イメージのまま（AL2） | AL2023 に自前で入れる |
| --- | --- | --- |
| Dockerfile | 1 行の変更で済む | 2 ステージに書き換え（約 40 行から約 150 行） |
| 以後の Tomcat の更新 | 公式イメージに無いので上げられない | 版と SHA512 の 2 行の更新で済む |
| 検証の範囲 | Tomcat の差分だけ | OS・ロケール・フォント・Tomcat Native・外への TLS |

自前で入れる形にすると、公式イメージが裏でしていた処理を自分で持つことになる。ロケールは、ビルドが成功しても `ja_JP.UTF-8` が展開されていないことがあり、実行時に文字化けとして出る。CI が `docker build` を含んでいないと、Dockerfile を壊しても PR の時点では分からない。
