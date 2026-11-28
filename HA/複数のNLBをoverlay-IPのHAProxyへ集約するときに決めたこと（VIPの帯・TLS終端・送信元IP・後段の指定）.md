# 複数の NLB を overlay IP の HAProxy へ集約するときに決めたこと（VIP の帯・TLS 終端・送信元 IP・後段の指定）

AWS で系統ごとに置いていた複数の NLB を、HAProxy を載せた EC2 2 台（Active/Standby）と VPC の外のアドレス（overlay IP）の VIP へ集約する検討で、構成の前に決める必要があったことを残す。Pacemaker と `aws-vpc-move-ip` でクラスタを組む部分と切り替え試験は [AWS で Pacemaker と aws-vpc-move-ip の 2 ノードクラスタを組むときに決めたことと、障害の再現で間違えたこと](AWSでPacemakerとaws-vpc-move-ipの2ノードクラスタを組むときに決めたことと、障害の再現で間違えたこと.md) にある。

## 「2 台で足りるか」は冗長性と能力に分けて答える

冗長性は 2 台で満たせるが、スプリットブレインを避けるには第三の投票者（qdevice など）が要るので、実体は「2 台と投票用の 1 台」になる。能力のほうは、Active/Standby では常に 1 台が全部の負荷を受ける。NLB が複数台に分散していたときとは別に、いまの NLB の `ActiveFlowCount` と `ProcessedBytes` から 1 台で受けきれるかを見積もる。

Keepalived を選ばなかった理由は、VRRP がマルチキャストを前提にしていて、VPC 内では使えないこと、VIP の移動を自作することになること、クォーラムの仕組みが弱いことの 3 つ。

## VIP の帯の選び方

overlay の VIP に使える帯は、VPC の CIDR の外にあること、他の VPC・オンプレ・Direct Connect の相手と重ならないこと、Transit Gateway で届くことの 3 条件を満たす必要がある。どこで使われているかは、読み取りだけの API で次の情報源を突き合わせた。

```sh
aws ec2 describe-vpcs --query 'Vpcs[].CidrBlockAssociationSet[].CidrBlock'
aws ec2 describe-route-tables --query 'RouteTables[].Routes[].DestinationCidrBlock'
aws ec2 search-transit-gateway-routes --transit-gateway-route-table-id tgw-rtb-EXAMPLE --filters Name=state,Values=active
aws ec2 get-transit-gateway-route-table-propagations --transit-gateway-route-table-id tgw-rtb-EXAMPLE
aws ec2 get-managed-prefix-list-entries --prefix-list-id pl-EXAMPLE
aws ec2 describe-vpn-connections
```

伝播はルートテーブルの側に出ない設定もあるので、TGW のルートとは別に伝播も見る。

一度、`172.16.0.0/12` を VGW へ向ける集約ルートを見て「172 系は全部使われている」と判断しかけた。ルートは「その宛先への送り方」を決めているだけで、宛先が実在する証拠にはならない。「名指しの経路が無いので、少なくとも経路の上では使われていない」は言えるが、「経路があるので使われている」は弱い推論になる。VIP は /32 で登録するので、/12 の集約ルートより最長一致で優先され、集約ルートとはぶつからない。オンプレの中での使用状況や、Direct Connect の相手側での使用と戻りの経路は AWS の API では分からないので、アドレスの管理台帳か相手先への確認で固める。

RFC1918 の帯がオンプレへの集約ルートで埋まっている環境では、消去法で RFC 6598 の `100.64.0.0/10`（Shared Address Space）が残った。PoC では 100.64 の /32 でも 172 の /32 でも同じように動き、帯の選び方を縛るのは技術ではなく既存のルートとの衝突だった。

## TCP モードでは、振り分け先ごとに VIP かポートを分ける

TCP モードの HAProxy は、同じ待ち受けポートで中身を見て複数のバックエンドに振り分けられない。TLS の SNI で分ける場合を除き、振り分け先ごとに VIP かポートを分ける。

## TLS の終端を NLB から移すとき

NLB で ACM の証明書を使って TLS を終端していた系統を HAProxy に移すと、証明書の秘密鍵を EC2 に置く必要がある。ACM のパブリック証明書は 2025-06-17 以降に作ったものならエクスポートできるが、それより前に作った証明書はエクスポートできない（[Export an AWS Certificate Manager public certificate](https://docs.aws.amazon.com/acm/latest/userguide/export-public-certificate.html)、2026-11-29 確認）。古い証明書のままなら、取り直す、鍵を自分で持てる CA の証明書をインポートする、前段に ELB を残して ACM で終端する、のどれかを選ぶ。

## 送信元 IP を残すか

NLB は `preserve_client_ip` で送信元 IP をそのまま後段に渡すが、HAProxy は既定では自分の IP で後段へつなぐ。次の順で決めた。

1. 送信元 IP が業務の要件でなければ、何もしない
2. 要件で、後段が PROXY protocol を解釈できるなら、`server` 行に `send-proxy` を付ける。後段が解釈できないと、先頭のヘッダをデータとして受け取って通信が壊れる
3. 要件だが後段を直せないなら、transparent（tproxy）にする。戻りの経路の設計まで要るので、最後の手段にする

PROXY protocol が届いているかは、後段に仮のサーバーを立てて先頭行の `PROXY TCP4 <client> <vip> ...` を表示させて確かめた。

## 後段の NLB は FQDN と resolvers で指定する

後段に NLB が残る系統では、NLB の DNS 名が AZ の数だけ IP を返し、その IP は変わることがある。IP を直書きせず、VPC のリゾルバを `resolvers` に登録して FQDN で指定した。

```text
resolvers vpcdns
    nameserver dns1 10.0.0.2:53

backend be-tcp
    server nlb1 example-nlb.elb.ap-northeast-1.amazonaws.com:443 check resolvers vpcdns init-addr libc,none
```

`init-addr libc,none` を付けると、起動時に名前を引けなくても HAProxy は起動する。この書き方では解決した IP のうち 1 つにしかつながらないので、全 AZ へ分けて流すなら `server-template` を使う（ここは試していない）。

動いている HAProxy に触らずに確かめるため、別のポートと別のプロセス（`haproxy -f test.cfg -p /run/haproxy-test.pid -D`）で起動し、文法は `haproxy -c -V -f test.cfg` で確かめた。HAProxy 経由でも NLB へ直接でも応答が無ければ、原因は NLB より後ろにあると切り分けられる。

## 操作は SSH ではなく SSM で行う

構築と試験の操作は SSM の send-command で流した。22 番ポートと鍵が要らないこと、実行の記録が CloudTrail と SSM に残ること、スクリプトにして繰り返せることの 3 点で選んだ。複数行のスクリプトは崩れないように base64 で包み、`echo <base64> | base64 -d | sudo bash` を `AWS-RunShellScript` で送って、`get-command-invocation` を終わるまで見た。
