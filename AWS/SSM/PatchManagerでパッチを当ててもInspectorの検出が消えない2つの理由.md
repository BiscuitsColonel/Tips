# Patch Manager でパッチを当てても Inspector の検出が消えない 2 つの理由

Amazon Linux の EC2 に SSM Patch Manager（`AWS-RunPatchBaseline`）で定期的にパッチを当てているのに、Amazon Inspector が同じ脆弱性を報告し続けた。サポートへの問い合わせで分かった理由と、確かめ方を残す。

`AWS-RunPatchBaseline` が当てるのは、メンテナンスウィンドウの時点までに公開され、パッチベースラインで承認されたパッチだけである。各インスタンスに実際に何が入ったかは、コンソールより `yum history list all` のほうが追いやすい。

## 理由 1: 古い版のパッケージが OS に残っている

kernel など一部のパッケージは、新しい版を入れても古い版を残す。Inspector は、使われているかどうかに関係なく、OS の中に古い版があれば報告する。新しい kernel で起動していても、古い kernel のパッケージが残っている限り検出は消えない。

## 理由 2: 重要度の判定の基準が違う

パッチベースラインの承認ルールを「分類が Security、重要度が Critical と Important」にしていると、ディストリビューション側の重要度が Medium の CVE は適用の対象にならない。一方、Inspector は CVSS のスコアで重要度を決めるので、同じ CVE が Inspector では HIGH として出ることがある。パッチは公開されているのに、ベースラインの条件で当たっていない、という状態になる。

## 確かめ方

Inspector が出した CVE を、ディストリビューション側の重要度で引き直す。

```sh
yum updateinfo cves | grep CVE-2024-XXXXX
```

`medium/Sec.` のように出れば、承認ルールの対象外で当たっていないと分かる。承認ルールを広げるか、その CVE だけを手で当てるかを決める。
