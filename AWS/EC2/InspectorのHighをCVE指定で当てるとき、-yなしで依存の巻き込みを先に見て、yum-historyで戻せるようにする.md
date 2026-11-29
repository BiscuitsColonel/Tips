# Inspector の High を CVE 指定で当てるとき、`-y` なしで依存の巻き込みを先に見て、`yum history` で戻せるようにする

Amazon Linux 2 の EC2 で Amazon Inspector が High の CVE を出したときに、その CVE だけを手で当てた手順の勘所。Patch Manager で当てても検出が消えない理由は [Patch Manager でパッチを当てても Inspector の検出が消えない 2 つの理由](../SSM/PatchManagerでパッチを当ててもInspectorの検出が消えない2つの理由.md) にある。

## `-y` を付けずに流して、巻き込まれるパッケージを見る

`yum update --cves` を `-y` なしで実行すると、確認のプロンプトで止まるので実際には入らない。このとき「依存性関連でのインストールをします」の欄に何が出るかで、CVE の対応に巻き込まれる追加のパッケージが事前に分かる（例: grub2 の更新で fuse-libs が追加された）。依存が出たら、アプリへの影響も見てから当てる。

```sh
yum list installed | grep <package>
yum update --cves CVE-XXXX-XXXXX      # プロンプトで N を選ぶ
```

適用後は、再起動が要るか、版が上がったかを確かめ、Inspector をもう一度流して High が消えたことで終える。

## 戻し方を先に確かめておく

手で当てた分も Patch Manager で当てた分も、yum の履歴に残る。戻すときは履歴の ID で取り消す。

```sh
yum history list all
yum history info <ID>
yum history undo <ID>
```

`undo` で戻らない場合に備えて、スナップショットからの復元手順も用意しておく。

## 止めにくいサーバーはクローンで先に試す

夜間バッチなどが動いていて止めにくいサーバーは、スナップショットからクローンを別のサブネットに立て、クローンで CVE 指定の更新・再起動の要否・動作を確かめてから本番に当てた。本番に当てた日は、その夜のバッチが正常に流れたかまで見る。
