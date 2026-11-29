# LVS（NAT 方式）+ Keepalived で負荷分散と冗長化を組むときの前提と注意点

CentOS 7 で LVS（ipvsadm）と Keepalived を使い、2 台のバックエンドへ振り分けつつ、LVS 自体も VRRP で冗長化したときに、手を動かして分かったこと。

（2021-08〜10 時点のメモ。CentOS 7.9、ipvsadm 1.27、keepalived 1.3.5、NAT 方式。）

## track_script で LVS 自身の疎通を見る

LVS ノード自体のネットワーク断を検知して切り替えるため、`track_script` を書いた。

1. 外部（公開 DNS など）へ `ping` を 1 回、バックエンド 2 台へ `ping` を 1 回ずつ
2. 自分が MASTER のときだけ、VIP への `ping` も足す。MASTER かどうかは、`USR2` を送って keepalived の状態をダンプし、`Became master: 1` かどうかで判定した
3. 各 `ping` の戻り値の合計を `exit` コードにし、0 以外を失敗とする。`interval 1`、`timeout 1`、`rise 3`、`fall 3`

## 振り分けは接続単位

任意の TCP ポートの確認では、`nc -kl` で待ち受けを立てた 2 台に、クライアント 2 台から 3 回ずつ接続した。1 回目の接続は 1 台目、2 回目は 2 台目に着き、1 回目のクライアントが再接続するとまた 1 台目に戻った。振り分けは接続ごとで、メッセージごとではない。

## 手動で切り離すと、その場のノードにしか効かない

`ipvsadm -d` で real server を切り離すと、実行したノードの `ipvsadm -Ln` から該当の real server が消える。ただし、もう一方のノードの `ipvsadm -Ln` には 2 台とも残っていた。手動の変更はノード間で同期されないので、LVS が切り替わると切り離したはずの real server が復活する。切り離したあとの既存コネクションは `InActConn` として残る（71 件残った例がある）。
