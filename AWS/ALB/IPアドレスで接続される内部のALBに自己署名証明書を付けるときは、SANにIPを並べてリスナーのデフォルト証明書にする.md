# IPアドレスで接続される内部のALBに自己署名証明書を付けるときは、SANにIPを並べてリスナーのデフォルト証明書にする

閉域の相手が DNS 名ではなく IP アドレスで HTTPS 接続してくる内部の ALB に、自己署名証明書を作って ACM にインポートし、リスナーに付けるときの勘所。

## 作る証明書

- CN には IP ではなく FQDN が要る。接続先の IP アドレスは SAN（`subjectAltName = IP:…`）に並べる
- SAN に入れる IP は、クライアントが実際に接続する先のアドレスにする。間に NAT があり、相手からはこちらの内部アドレスが見えない構成なら、相手から見た変換前のアドレスを入れる。こちらの内部アドレスで作ると、相手の検証で名前が合わない
- ALB が複数の AZ にまたがる場合は、相手が接続しうる IP をすべて SAN に入れる

```sh
openssl genrsa -out server.key 2048

cat > san.cnf <<'EOF'
[req]
distinguished_name = dn
req_extensions = ext
prompt = no
[dn]
CN = internal.example.com
[ext]
subjectAltName = IP:192.0.2.10, IP:192.0.2.11, IP:192.0.2.12, DNS:internal.example.com
EOF

openssl req -new -key server.key -out server.csr -config san.cnf
openssl x509 -req -in server.csr -signkey server.key -out server.crt -days 3650 -extfile san.cnf -extensions ext
openssl x509 -in server.crt -noout -text | grep -A1 'Subject Alternative Name'
```

## リスナーのデフォルト証明書にする

IP アドレスでの接続では、クライアントは SNI でホスト名を送らない。TLS の SNI に IP アドレスを入れることは仕様で認められていないためである（[RFC 6066 §3](https://www.rfc-editor.org/rfc/rfc6066#section-3)）。ALB は SNI が無い接続にはデフォルト証明書だけを返すので（[SSL certificates for your Application Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/https-listener-certificates.html)、2026-11-29 確認）、自己署名証明書をリスナーの証明書リストに追加しただけでは使われない。デフォルト証明書を差し替える。

## インポートした後に確かめること

- ACM の `describe-certificate` の `SubjectAlternativeNames` には DNS 名しか出ず、IP は表示されない。表示だけで判断せず、実際に返る証明書をクライアントの側から確かめる。IP での検証が通らないなら、ALB で TLS を終端せず、後段のサーバーで終端する構成を検討する

```sh
openssl s_client -connect 192.0.2.10:443 </dev/null 2>/dev/null \
  | openssl x509 -noout -ext subjectAltName
```

- インポートした証明書は ACM の自動更新の対象にならない（`RenewalEligibility` が `INELIGIBLE`。[ImportCertificate](https://docs.aws.amazon.com/acm/latest/APIReference/API_ImportCertificate.html)、2026-11-29 確認）。有効期限を長く取る場合も、期限の監視と入れ替えの手順を用意しておく
- Terraform で管理しているリスナーの `certificate_arn` を手で差し替えた場合は、定義側も同じ ARN に合わせてから `plan` で差分が出ないことを確かめる。合わせないと、次の `apply` で元の証明書に戻る
