# PostgreSQL のストリーミングレプリケーションと keepalived を新しい 2 台に組むとき、一時 VIP で切替試験をしてから本番 VIP へ書き換える順序

旧系が本番の仮想 IP（VIP）を使っている間に、新しいサーバー 2 台へ PostgreSQL 9 系のストリーミングレプリケーションと keepalived の VIP 切替を組み、切替試験まで済ませておく手順。順序に意味がある点だけを残す。

以下は PostgreSQL 11 以前の場合の手順で、`recovery.conf` を使う。

## 組むときの順序

1. 両系とも keepalived が止まっていることを確かめてから PostgreSQL を止め、データディレクトリを作り直す。keepalived が動いたまま PostgreSQL を止めると、ヘルスチェックの結果で VIP が動いてしまうと推定している（確かめていない）
2. keepalived の設定には、本番の VIP ではなく一時 VIP を入れる。本番 VIP は旧系が使っているので、試験中に新系が同じ VIP を名乗ると衝突する。一時 VIP は、事前に ping で応答が無いことを確かめた空きアドレスにする
3. プライマリに、PostgreSQL が落ちたら keepalived を止める死活監視スクリプトを置く。スタンバイには、keepalived の `notify_master` から呼ぶ昇格スクリプトを置く
4. スタンバイは `pg_basebackup` で複製し、設定ファイルと `recovery.conf` を置いてから起動する
5. keepalived はプライマリ、スタンバイの順に起動し、`ip addr` で一時 VIP がプライマリにだけ付いていることを見る

```sh
pg_basebackup -U <replication_user> -h 192.0.2.11 -D <data_dir>
```

## 切替試験は 2 経路で行う

各試験の前に、`pg_stat_replication` の `state` が `streaming` で、プライマリの変更がスタンバイに届くことを確かめる。

- プライマリの keepalived を止め、VIP がスタンバイへ移り、スタンバイでテーブルの作成・削除が通ることを見る
- 元に戻してから、プライマリの PostgreSQL を止める。死活監視が keepalived を止め、十数秒で VIP がスタンバイへ移ることを見る（目安）

## 試験のあとに戻す順序

昇格したノードはそのままスタンバイに戻せない。1 回目の試験のあとは、昇格したスタンバイのデータを捨て、keepalived をスタンバイ → プライマリの順に止め、プライマリ → スタンバイの順に起動し直し、`pg_basebackup` で作り直してから 2 回目に進む。昇格スクリプトがトリガーファイルを作る方式なら、残ったトリガーファイルも消す。

最後に両系の keepalived を止め、一時 VIP を本番 VIP に書き換えて配置し直す。スタンバイのデータは本番の切替のときに作り直すので、この時点で捨てておく。
