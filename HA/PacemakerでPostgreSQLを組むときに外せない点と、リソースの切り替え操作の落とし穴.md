# Pacemaker で PostgreSQL を組むときに外せない点と、リソースの切り替え操作の落とし穴

Linux-HA Japan のリポジトリで Pacemaker を入れ、DRBD のうえに PostgreSQL を載せる構成と、`pgsql` リソースエージェントでストリーミングレプリケーションを組む構成で、公式手順だけでは見落としやすい点。手でリソースを動かすときの落とし穴も合わせて残す。

（2020-03〜2021-11 時点のメモ。CentOS 7、PostgreSQL 11、Pacemaker 1.1 系（Linux-HA Japan のリポジトリ）、DRBD 9.0。）

Pacemaker / Corosync の systemd ユニットと `corosync.conf` の値と理由は [HAProxyをPacemaker2台で冗長化しバックエンドを手動切り戻しにする設計.md](HAProxyをPacemaker2台で冗長化しバックエンドを手動切り戻しにする設計.md) の表にまとめてある。

## CentOS 7 標準パッケージとの混在を避ける

`/etc/yum.repos.d/CentOS-Base.repo` の `[base]` と `[updates]` に除外を入れる。入れないと、標準リポジトリ側のバージョンが混ざって入る。

```text
exclude=pacemaker* corosync* resource-agents* crmsh* cluster-glue* libqb* fence-agents* pcs*
```

CentOS 7 だけの作業として、`NetworkManager-config-server` を入れて NetworkManager を再起動する（元メモでは RHEL では不要と書いている）。

## DRBD のうえに載せる場合

- ファイルシステム（Filesystem）: monitor 5s、`on-fail=restart`。stop は `on-fail=block`
- group の順は、ファイルシステム、VIP、`pgsql`
- 初期同期は、片側を `drbdadm primary --force` で Primary にし、`drbdsetup status --verbose --statistics` で out-of-sync が 0 になるまで待つ
- ボリュームを広げるときの `create-md` の拒否と回避は [DRBDのディスクを拡張するときcreate-mdが拒否される場合の回避.md](DRBDのディスクを拡張するときcreate-mdが拒否される場合の回避.md)

DRBD 9 のマウントは、Pacemaker の Filesystem リソースに任せて切り替える（OS 側で自動マウントしない）。

## ストリーミングレプリケーションを組む場合

- スタンバイの初期化で `pg_basebackup` に `-R` を付けない。`recovery.conf` は Pacemaker が作るので、付けると食い違う

```sh
pg_basebackup -h <primary> -U rep -D $PGDATA --progress
```

- 故障したノードをクラスタへ戻す前に、ロックファイルを消す。残っていると、そのノードがマスタへ昇格できない状態のままになる

```sh
rm -f /var/lib/pgsql/tmp/PGSQL.lock
```

## move は制約を残す

`crm resource move` / `pcs resource move` は、リソースを移せても「元のノードでは動かさない」制約を残す。消し忘れると、障害時にフェイルオーバーされない。`crm` では `crm configure show` を見ないと、この制約に気付けない。

```sh
pcs resource move <resource> <node>
pcs constraint location show
#   Enabled on: <node> (score:INFINITY)
#   Disabled on: <other> (score:-INFINITY)
pcs resource clear <resource>     # 制約を解除
```

そのため、クラスタの切り替え操作は `move` ではなく、ノードの standby / online で行う。

```sh
crm node standby <node>
crm node online  <node>
```

standby にしたノードは Primary にならない。standby にしたら必ず online に戻す。

## cleanup は再起動を伴うことがある

| コマンド | 何が消えるか |
| --- | --- |
| `crm_failcount -D -r <resource>` | fail-count だけ |
| `crm resource cleanup <resource> <node>`（`pcs resource cleanup`） | fail-count と故障履歴。消したあとにリソースの状態が再評価され、状態によっては再起動される（必ず再起動されるとは限らない） |

`cleanup` は状態の再評価で再起動を伴うことがあるので、稼働中のリソースに安易に打たない。
