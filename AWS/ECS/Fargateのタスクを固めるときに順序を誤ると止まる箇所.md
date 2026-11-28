# Fargate のタスクを固めるときに順序を誤ると止まる箇所

ECS（Fargate）で動く Web とバッチのタスクを、読み取り専用のルートファイルシステム・非 root・ロールの分割・Secret の整理で固めたときに、順序や前提を誤ると止まった箇所をまとめる。

（Java 25 の Spring Boot アプリ、Amazon Linux 2023 のベースイメージ）

## 読み取り専用のルートファイルシステムと非 root

タスク定義で `readonlyRootFilesystem: true` にし、書き込みが要るパス（`/tmp` とアプリのユーザーのホーム）にだけタスクレベルの `volumes`（ホストのパスを指定しない、Fargate のエフェメラルストレージ）をマウントした。

- **Dockerfile にも同じパスの `VOLUME` を書かないと、非 root では書けない。** イメージが `VOLUME` を宣言していないパスにマウントすると、Fargate はそのボリュームを root 所有・0755 で作る。`VOLUME` を宣言しておくと、イメージのそのパスの所有者とパーミッションがボリュームに引き継がれる（[Use bind mounts with Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/bind-mounts.html) の Considerations）。`/tmp` はアプリのユーザーの所有で 1777 にした
- **書き込みが要ったのは、** Tomcat の作業ディレクトリとマルチパートの一時ファイル、エクスポートの一時ディレクトリ、JVM の `hsperfdata`、クラッシュ時の `hs_err_pid*.log`（ホームに出る）だった。`/tmp` まで読み取り専用にすると、Tomcat が `Unable to create tempDir. java.io.tmpdir is set to /tmp` で起動しない
- **手元では `docker run --read-only` で同じ挙動を確かめられる。** Docker は `VOLUME` のパスに書き込める匿名ボリュームを付けるので、Fargate とほぼ同じになる
- **非 root は UID・GID を固定（65532）して `USER` で指定した。** ベースイメージに `useradd` が無いので、別の方法でユーザーを作った。タスク定義は変えなくてよい
- **サイドカーも書き込み先が要る。** aws-for-fluent-bit の init 版は `/init` に書けないと `/tmp/init` を使い、`/tmp` にも書けないと起動しない。Datadog Agent も専用のボリュームが要る
- タスク定義のフラグ、`volumes`、Dockerfile の `VOLUME` の3つがずれないよう、CI のテストで突き合わせた

## Amazon Linux 2023 のパッケージは `--releasever=latest` で上げる

Amazon Linux 2023 はパッケージの版をイメージのリリースに固定するので、`dnf update` だけではそのリリースの中でしか上がらない。`dnf upgrade -y --releasever=latest` にすると、修正版のある OS パッケージ（openssl-libs、libX11 など）の HIGH が trivy で検出されなくなった。

SSL 検査をするプロキシの内側で同じ Dockerfile をビルドすると、リポジトリに届かず upgrade が何もしないまま終わり、検出が減らない。判定は CI（CodeBuild）のビルドで測る。ECR の基本スキャンは数え方が trivy と違うので、合否に使うツールは1つに決める。

## タスクロールと実行ロールを分ける順序

アプリが使う権限（タスクロール）と、イメージの pull・ログ・Secret の取得（実行ロール）を分けるときは、次の順にした。

1. 実行ロールを作る。Step Functions から `ecs:runTask.sync` で起動しているなら、Step Functions のロールにその実行ロールへの `iam:PassRole` を足す
2. Web とバッチのタスク定義の `executionRoleArn` を CD で切り替える
3. その後で、タスクロールから ECR・ログの権限と使っていないアクションを外す
4. CD をもう一度流し、ファミリーの最新リビジョンを CD が登録したものにする。Terraform がプレースホルダのタスク定義を持っていると、その apply でプレースホルダのリビジョンが最新になる

3 の後は、2 より前のタスク定義へ戻すと起動できない。古いリビジョンは古いロールを実行ロールに使っていて、その権限を外したためである。

バッチ専用のタスクロールを分けたときも同じ形にした。新しいロールを作る → バッチのタスク定義を出す → KMS のキーポリシーを足す → Web のロールからバッチ専用の権限を外す、の順で、各 apply の後に plan が差分なしになることを見た。外す前に確かめたのは次の2つである。

- 動いているバッチのタスクが 0 であること
- Step Functions の定義がタスク定義をリビジョン無しのファミリー名で参照していて、次の実行から最新リビジョン（新しいロール）が使われること

KMS のキーポリシーを絞る前には、`aws kms list-grants` で grant が無いことと、直近3日の CloudTrail でキーを使った主体を数え、締め出される主体が無いかを確かめた。

## Secret を消す前に、動いているタスク定義の参照を確かめる

Secret を統合して古い Secret を消す変更を、ステージング環境で Web とバッチのタスク定義を入れ替える前に apply してしまった。バッチは起動時に Secret を解決できず、Web のタスクが入れ替わっていたら起動できない状態になった。新しいタスク定義を先に出して復旧した。

Secret を消す apply の前には、Web とバッチの `aws ecs describe-task-definition` を見て、`valueFrom` がその Secret を参照していないことを確かめる。順序は「新しいキーを足して値が同じか確かめる → 新しいキーを読むタスク定義を出す → 新しいリビジョンだけが動いていることを確かめる → 古い Secret と実行ロールの権限を消す → `--force-new-deployment` で入れ替えて正常を見る」にする。

## 手で `--force-new-deployment` を掛けると、走っている CD のデプロイが落ちる

別の PR の CD がデプロイ中に `aws ecs update-service --force-new-deployment` を手で掛けたら、CD 側のデプロイが `Service deployment failed STOPPED` で失敗した。手でサービスを入れ替える前に、CD が走っていないことを確かめる。

## 計画停止から手で戻すときは Aurora を先に起こす

夜間に Aurora を止め、ECS のタスク数を 0 にする開発環境で、手で戻すときの順序を誤ると止まる。

- `aws rds start-db-cluster` で Aurora が `available` になるのを待ってから、ECS のタスク数を戻す。先にタスクを起こすと DB に繋がらず、デプロイのサーキットブレーカーがロールバックする
- 計画停止で止めたものはすべて起こす。外部 API のモックを動かす別の ECS サービスを起こし忘れ、外部 API の呼び出しがすべて 503 になり、E2E の大半が失敗・未実行になった。止める側の一覧と同じ一覧を、起こす手順にも持つ
- 停止中にマージすると、止まった環境へデプロイされ、デプロイ後の E2E が最初の入力のタイムアウトで全滅する。個々のテストではなく最初の操作で一斉に落ちたら、まず環境が止まっていないかを疑う
