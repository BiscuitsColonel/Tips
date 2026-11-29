# terraform plan の並列度を上げて実行時間を半分にした実測

`-parallelism`（既定は 10）は、同時に API を呼ぶリソースの数。リソースが多い構成では上げると速くなる。上げすぎると AWS の API がスロットリングを返してエラーやリトライが増えるので、20〜30 くらいから試す。

まずは比較のために、素の状態の実行時間を計測した。

```sh
$ time terraform plan

terraform plan  14.48s user 4.79s system 27% cpu 1:09.17 total
```

1分ぐらいかかった。並列度を30にあげると次のようになった。

```sh
$ time terraform plan -parallelism=30

terraform plan -parallelism=30  13.82s user 4.10s system 57% cpu 30.962 total
```

30秒ぐらいで終わり、これだけで2倍高速化できた。

毎回指定するのは面倒なので、環境変数 `TF_CLI_ARGS_plan` に設定できる。

```sh
$ export TF_CLI_ARGS_plan="-parallelism=30"
$ time terraform plan

terraform plan  13.88s user 3.98s system 56% cpu 31.868 total
```

環境変数でも同じように効いた。apply の場合は環境変数 `TF_CLI_ARGS_apply` を使う。

並列度で足りないときは、state を分割して1回の plan で読むリソースを減らす。`-refresh=false` で既存リソースの読み直しを省く手もあるが、実環境とのずれに気づけなくなるので、確認用の plan に限る。
