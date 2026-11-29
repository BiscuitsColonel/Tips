# Terraform を 0.14 から 1.3 へ上げたとき、Apple シリコンで template プロバイダが入らず init が失敗した

Terraform を 0.14.9 から 1.3.7 へ上げたときに出たエラーと警告の対処。

## Apple シリコンの Mac で init が失敗する

```text
Error: Incompatible provider version
Provider registry.terraform.io/hashicorp/template v2.2.0 does not have a package available for your current platform, darwin_arm64.
```

`hashicorp/template` プロバイダ v2.2.0 には `darwin_arm64` 向けのパッケージが無い。`template_file` データソースを使うのをやめ、組み込み関数の `templatefile()` に置き換えるのが筋である（出典: [templatefile function](https://developer.hashicorp.com/terraform/language/functions/templatefile)、確認日 2026-11-29）。arm64 向けにプロバイダを自前でビルドする方法もある。

```hcl
# 置き換え前
data "template_file" "userdata" {
  template = file("${path.module}/userdata.sh.tpl")
  vars     = { env = var.env }
}

# 置き換え後
locals {
  userdata = templatefile("${path.module}/userdata.sh.tpl", { env = var.env })
}
```

## 子モジュールで「Reference to undefined provider」が大量に出る

子モジュールにプロバイダの別名を渡している箇所（`providers = { aws = aws.<alias> }`）で、`Warning: Reference to undefined provider` が大量に出た。子モジュールの側で `required_providers` に `aws`（`source = "hashicorp/aws"`）を宣言していないための警告で、動作には影響しない。子モジュールに宣言を足せば消える。

```hcl
terraform {
  required_providers {
    aws = { source = "hashicorp/aws" }
  }
}
```

## 上げ方

`.terraform-version`（tfenv が読む）と `required_version` の両方を書き換え、`terraform init -upgrade` でロックファイルとプロバイダを更新する。リリース前の版は使わない。
