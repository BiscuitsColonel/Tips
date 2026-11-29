# 自作 playbook「HAProxy + Pacemaker で冗長化した Web / SMTP 振り分け環境」の順序依存

HAProxy を Pacemaker（Corosync）で Active/Standby にし、背後の nginx（Docker）2 台へ HTTP を、postfix 2 台へ SMTP を振り分ける検証環境を作る自作プロジェクト。コード全体は置かず、Ansible 側で順序や構成に依存した点だけを残す。

（2021-09〜10 時点のメモ。CentOS 7。）

## 順序依存と、落とし穴になった点

- Pacemaker を起動したあと、60 秒待つ（`pause`）。そのあとで `crm configure load update` を **`run_once: yes`** で 1 台からだけ流す
- Pacemaker は OS 起動時に自動起動させず（`enabled: false`）、HAProxy の起動は systemd のユニットではなく Pacemaker のリソースに任せる。role に HAProxy を起動するタスクは置かない
- HAProxy で SMTP（25 番）を受けるので、同居する postfix は `stopped` かつ `enabled: false` にしておく

Pacemaker と Corosync の設定値の理由は [HAProxyをPacemaker2台で冗長化しバックエンドを手動切り戻しにする設計.md](../HA/HAProxyをPacemaker2台で冗長化しバックエンドを手動切り戻しにする設計.md) にある。ただし、そちらは HAProxy 単体のリソースで monitor `interval` を 1 秒にしており、ここの VIP は 5 秒で、`group` 構成も違う。どの値がどの理由に対応するかは、元の playbook の記述。未確認。
