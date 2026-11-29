# Amazon Linux 2 の log4j ホットパッチが失敗を繰り返すサーバーでは、対象外を確かめてサービスを止める

Amazon Linux 2 の EC2 で、パッチの自動適用の後から `log4j-cve-2021-44228-hotpatch` が動き始め、適用の失敗を繰り返していた。CloudWatch のカスタムメトリクスの数が増え続けて料金が上がったことで気づいた。そのサーバーの Java アプリは CVE-2021-44228 の対象の log4j を使っていなかったので、ホットパッチのサービスを止めた。

```sh
sudo systemctl disable log4j-cve-2021-44228-hotpatch
sudo systemctl stop log4j-cve-2021-44228-hotpatch
sudo systemctl status log4j-cve-2021-44228-hotpatch
```

失敗のたびに `/tmp` に `tmp.` で始まるディレクトリが作られていた。止めた後に新しいディレクトリが増えていないことで、止まったことを確かめた。

```sh
ls -ltr /tmp/ | grep tmp. | tail -n 10
```

- 止める前に、そのサーバーで動く Java プロセスが使う log4j の版を確かめ、対象外であることを根拠として残す。対象の版を使っているなら、止めるのではなく log4j を上げる
- ホットパッチは、log4j を対策済みの版へ上げるまでの時間稼ぎとして配られたもので、更新の代わりにはならない。AL2 では非推奨、AL2023 には入っていない（[Removal of log4j hotpatch](https://docs.aws.amazon.com/linux/al2023/ug/log4j-hotpatch.html)、2026-11-29 確認）。AL2023 へ移すサーバーでは、この対処自体が要らなくなる
