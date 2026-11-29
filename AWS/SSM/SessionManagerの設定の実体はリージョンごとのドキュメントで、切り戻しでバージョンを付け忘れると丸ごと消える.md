# Session Manager の設定の実体はリージョンごとのドキュメントで、切り戻しでバージョンを付け忘れると丸ごと消える

Session Manager の無操作タイムアウトを 15 分に変えたときに、設定がどこに保存されていて、どう切り戻すかを調べた。切り戻しのコマンドに、引数を 1 つ落とすと設定ごと消える落とし穴があった。

## 設定はリージョンごとの Session ドキュメント

無操作タイムアウトやログの出力先などの Session Manager の設定は、リージョンごとの SSM ドキュメント `SSM-SessionManagerRunShell` に入っている。リージョンごとに設定する必要がある。既にある設定は、Terraform の `aws_ssm_document` に import して管理に取り込める。

値を変えるとドキュメントのバージョンが上がる（1 から 2）。適用の前にバージョンが 1 であることを、適用のあとにバージョンが 2 になり、`idleSessionTimeout` 以外の値が前と同じであることを確かめた。

## 切り戻しの順序

既定のバージョンを先に戻し、そのあとで新しいバージョンを消す。

```sh
aws ssm update-document-default-version --name SSM-SessionManagerRunShell --document-version 1
aws ssm delete-document --name SSM-SessionManagerRunShell --document-version 2
```

`delete-document` から `--document-version` を落とすと、特定のバージョンではなくドキュメントそのものが消える。Session Manager の設定が全部なくなるので、切り戻しの手順書ではこの引数を必ず書き、実行前に読み合わせる。

Terraform の管理から外して戻すときは、revert の PR をマージする前に `terraform state rm` で state から外しておく。外さずに apply すると、Terraform がドキュメントを消しにいく。

## 効いたかの確かめ方

設定を変えたあとに新しいセッションを開き、16 分ほど何もせずに置いて、切断されることを確かめた。変更前から開いていたセッションで試しても確かめにならない。
