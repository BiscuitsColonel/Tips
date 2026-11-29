# .terraform.lock.hcl の zh と h1 の違いと、複数プラットフォームで checksum が合わないときの考え方

Terraform 0.14 で入った `.terraform.lock.hcl` に記録されるハッシュには `zh` と `h1` の2種類がある。手元は macOS で CI は Linux のような環境で起きる checksum の不一致を、ミラー経由で入れたときの観測と合わせて残す。zh と h1 の定義と `terraform providers lock -platform=...` の使い方は公式の [Dependency Lock File](https://developer.hashicorp.com/terraform/language/files/dependency-lock) にある。

（2021-11 時点のメモ。Terraform 0.14 系で確認）

## ミラーやキャッシュから入れた場合

ローカルミラー（`terraform providers mirror` で作る）やキャッシュから入れると、`zh` は記録されず `h1` だけが記録されるように見えた。公式ドキュメントも、ミラーなど別の方法で最初に入れると、`init` を実行したプラットフォームの分しか検証・記録できないと説明している。

## 迷って選んだこと

複数ディレクトリがあるリポジトリで、全ディレクトリのロックファイルを効率よく複数プラットフォーム対応で作る方法を考えた。

- ディレクトリごとに `terraform providers lock` や `init -upgrade` を回すと、プロバイダのダウンロードが重複する
- ミラーを作る時点でバイナリの署名は検証される。その時点で生成された `h1` をロックファイルに書き込めば、`zh` を使わなくても実害はないと判断した。`zh` は記録せず `h1` だけを使うのが現実的な最適解、というのが当時の結論だった

## 気になった挙動

`h1` だけが記録され、キャッシュも何もない状態で `terraform init`（`-upgrade` なし）を実行すると、ロックファイルに `zh` が追記された。バグか仕様か判断できなかった。

## キャッシュのプロバイダがロックファイルと合わないと、plan がプロバイダの起動で止まった

macOS arm64 の手元で `terraform plan` がプロバイダの起動で止まり、スキーマの読み込みがプラグインの起動待ちのタイムアウトで失敗した（2026-11 時点。AWS プロバイダ 6 系）。プロバイダのプロセスが `UE` の状態（`kill -9` でも消えない）でいくつも残り、コピーした `/bin/ls` まで止まったので、OS 側の問題もありそうだった。

プラグインのキャッシュ（`plugin_cache_dir`）の AWS プロバイダがロックファイルのハッシュと合っていなかったのが疑わしく、キャッシュを使わずに取り直すと止まらなくなった。原因は断定できないので、同じ症状ではまずキャッシュを外して取り直す。

```sh
# 空の CLI 設定を指定して、キャッシュの設定を無効にする
$ : > /tmp/empty.tfrc
$ export TF_CLI_CONFIG_FILE=/tmp/empty.tfrc
$ rm -rf .terraform   # コミットしている .terraform.lock.hcl は消さない
$ timeout 600 terraform init
```

`UE` のプロセスは再起動するまで残った。
