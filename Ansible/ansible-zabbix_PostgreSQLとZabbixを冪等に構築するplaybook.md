# 自作 playbook「PostgreSQL + Zabbix 構築」: 冪等にした書き方で踏んだ点

PostgreSQL（Zabbix のバックエンド）、Zabbix サーバ、エージェント、PostgreSQL 監視用の設定を、`site.yml` から role を並べて適用する自作プロジェクト。コード全体は置かず、設定を書き換えるときに順序や重複で踏む点だけを残す。

（2022-10〜11 時点のメモ。Ansible 2.9、パッケージは `dnf` で導入。）

## 設定の書き換えで踏む点

- 監視用ユーザーの `pg_hba.conf` には `insertbefore: BOF` で先頭に 1 行足す。`pg_hba.conf` は先に一致した行が効くので、順序に意味がある。接続元は `127.0.0.1/32` に限る
- PHP の `date.timezone`（`Asia/Tokyo`）は `php.ini` と `php-fpm.d/zabbix.conf` の 2 か所ある。片方だけ直しても効かない
- auditd の syslog プラグインは `active = yes`、`args = LOG_LOCAL5` にする。rsyslog 側で local5 を auditd の出力先に足す（local6 は bash 履歴で、local3 の用途は、元の playbook の記述。未確認）

## bash のコマンド履歴を syslog に残す

履歴を syslog に出す機能は bash のコンパイル時オプションなので、ソースから再ビルドする。手順は [bashのコマンド履歴をrsyslogに集める再コンパイル手順.md](../Linux/bashのコマンド履歴をrsyslogに集める再コンパイル手順.md) にある。
