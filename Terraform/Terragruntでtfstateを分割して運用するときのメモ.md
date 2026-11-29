# Terragrunt で tfstate をリソース単位に分割して運用するときの勘所

tfstate をネットワーク・セキュリティ・アプリのように粒度を分けて持ち、Terragrunt で全体を一度に操作するときに踏みやすい点をまとめる。

（2021-11 時点のメモ。Terragrunt 0.31〜0.32 で確認）

## プラグインのディスク使用量を減らす

tfstate を分割すると、ディレクトリごとに `.terraform` 配下へプロバイダがダウンロードされる。AWS プロバイダは Mac で 200MB 以上あり、ディスクを使う。`~/.terraformrc` に `plugin_cache_dir` を設定すると、プラグインの実体が1か所にまとまり、各ディレクトリはそこへのリンク（103 byte）になった。ディレクトリは自動作成されないので先に作る。

```sh
$ cat ~/.terraformrc
plugin_cache_dir = "$HOME/.terraform.d/plugin-cache"
$ mkdir -p $HOME/.terraform.d/plugin-cache
```

ミラーやキャッシュ経由で入れるとロックファイルに記録されるハッシュが変わる点は、[プロバイダのロックファイルのzhとh1.md](プロバイダのロックファイルのzhとh1.md) を参照。

## ほかの点

- `terragrunt graph-dependencies` の出力を `dot` に渡すと、`[INFO]` のログ行が混ざって構文エラーになる。`grep -vF '[INFO]'` で取り除く（`grep -v "[INFO]"` の `[INFO]` は文字クラスとして解釈され、`I`・`N`・`F`・`O` のどれかを含む行がすべて消えてしまう。`-F` で固定文字列にする）
- Terragrunt のリポジトリの `.gitignore` には `.terraform.lock.hcl` が書かれているが、Terraform 公式ではコミットが推奨されている。ignore から外したほうがよい
