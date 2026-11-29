# CodeBuild で黙って壊れていた 2 件（キャッシュキーが空のハッシュで固定、サブモジュールだけ古い認証で取得）

CodeBuild で、設定の誤りが長いあいだ表に出ず、別の変更をきっかけにビルドが落ちて初めて気づいたものが 2 件あった。どちらも、ビルドが通っているあいだは何も知らせてこない。

## キャッシュキーが「空文字列の SHA-256」で固定されていた

buildspec の S3 キャッシュのキーを、`find ... | xargs ... | shasum` で作ったファイルのハッシュにしていた。ところが `find` が対象のファイルを 1 件も拾っておらず、キーは常に空文字列の SHA-256（`e3b0c442...`）になっていた。

キーが変わらないので、`build.gradle` や Gradle Wrapper を変えても古いキャッシュが戻される。キャッシュに入っていた古い Gradle Wrapper（8.7）が、ソースの新しい Wrapper（8.14.3）を上書きし、新しい版が使われずにビルドが落ちた。

直したのは 2 点。

- キーを CodeBuild の組み込み関数 `codebuild-hash-files` で作る
- キャッシュの対象から `gradle/**/*`（Wrapper の jar と properties）を外し、キャッシュがソースを上書きしないようにする

見つけるには、キャッシュキーをビルドのログに出して、空文字列の SHA-256 と一致していないかを見る。

```sh
printf '' | sha256sum
# e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
```

この修正は `aws_codebuild_project` の buildspec をその場で更新するだけで、プロジェクトの作り直しは起きなかった。

## 主ソースは CodeConnections でも、サブモジュールの取得は別の認証だった

CodeBuild の主ソースを CodeConnections（GitHub App）でつないでいても、組み込みのサブモジュールの取得（`git_submodules_config.fetch_submodules = true`）は、アカウントの既定の OAuth トークンを使っていた。そのトークンが失効すると、サブモジュールを持つリポジトリのビルドだけが落ちる。サブモジュールの無いプロジェクトは動き続けるので、影響の範囲が見えにくい。

`git_submodules_config` を外し、buildspec の中で、主ソースと同じ CodeConnections の資格情報を使ってサブモジュールを取得するように変えた。直ったことは `aws codebuild batch-get-projects` で `source.gitSubmodulesConfig.fetchSubmodules` が無くなったことで確かめた。

## zsh で `-target` をまとめて渡すとき

対象のプロジェクトだけに絞って apply するとき、`-target` を 1 つの文字列の変数に入れると、zsh では空白で分かれない。`[0]` をクォートしないとグロブとして扱われて止まる。配列にして、1 つずつシングルクォートで囲む。

```zsh
T=('-target=module.a.aws_codebuild_project.build' '-target=module.b.aws_codebuild_project.deploy[0]')
terraform plan "${T[@]}" -out=tfplan
```
