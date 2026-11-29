# Inspector の High を CVE 指定で当てるとき、`-y` なしで依存の巻き込みを先に見る

Amazon Linux 2 の EC2 で Amazon Inspector が High の CVE を出したときに、その CVE だけを手で当てた手順の勘所。Patch Manager で当てても検出が消えない理由は [Patch Manager でパッチを当てても Inspector の検出が消えない 2 つの理由](../SSM/PatchManagerでパッチを当ててもInspectorの検出が消えない2つの理由.md) にある。

## Amazon Linux 2 の場合は、`-y` を付けずに流して巻き込まれるパッケージを見る

`yum update --cves` を `-y` なしで実行すると、確認のプロンプトで止まるので実際には入らない。このとき「依存性関連でのインストールをします」の欄に何が出るかで、CVE の対応に巻き込まれる追加のパッケージが事前に分かる（例: grub2 の更新で fuse-libs が追加された）。依存が出たら、アプリへの影響も見てから当てる。

適用後は、再起動が要るか、版が上がったかを確かめ、Inspector をもう一度流して High が消えたことで終える。

## `yum.conf` の `exclude` があると、カーネルの CVE だけ黙って当たらない

`/etc/yum.conf` に `exclude=kernel*` のような行があると、`yum update` も `yum update --cves` も、そのパッケージを対象から黙って外したまま正常に終わる。エラーは出ないので、パッチを当てたつもりでも、脆弱性スキャンを流し直すまでカーネルの CVE が残っていることに気づけない。DB のパッケージなど、カーネル以外を外していることもある。

当てる前に `grep exclude /etc/yum.conf` で外しているものを確かめる。カーネルを上げると決めたら、`yum.conf` を退避してから `exclude` の行をコメントにし、`yum update` の確認のプロンプトでカーネルが入っていることを見てから `y` を押す。終わったら `needs-restarting -r` で再起動が要るかを確かめ、再起動のあとにもう一度流して `Reboot is probably not necessary.` が出ることを見る。戻すときは `yum history` で今回の ID を確かめ、`yum history undo <ID>` で取り消す。

```sh
grep exclude /etc/yum.conf
cp -p /etc/yum.conf /tmp/yum.conf.$(date +%Y%m%d)
# exclude=kernel* の行をコメントにしてから
yum update
needs-restarting -r
```

再起動で監視のアラートが鳴るので、作業の前にアラートの通知を一時的に止め、作業の連絡を流しておく。

## 止めにくいサーバーはクローンで先に試す

夜間バッチなどが動いていて止めにくいサーバーは、スナップショットからクローンを別のサブネットに立て、クローンで CVE 指定の更新・再起動の要否・動作を確かめてから本番に当てた。本番に当てた日は、その夜のバッチが正常に流れたかまで見る。
