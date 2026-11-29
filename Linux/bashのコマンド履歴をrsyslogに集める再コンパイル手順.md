# bash を SYSLOG_HISTORY 付きで再コンパイルし、全ユーザーのコマンド履歴を rsyslog に残す

サーバー上で実行されたコマンドを、ログに残したいときの方法。bash のソースを `SYSLOG_HISTORY` 有効でビルドし直し、履歴を syslog 経由で専用ログファイルに書く。ビルドや `chsh` の手順そのものは書かず、判断した点だけを残す。

（2019-09 時点のメモ。bash 4.4.18、RHEL 系（systemd）の OS で検証。現行の OS のパッケージ版 bash が同じオプションでビルドされているかは確認していない）

## facility を local6 に分ける

`config-top.h` で履歴の syslog 出力を有効にし、facility と level を変更する。標準では facility が `LOG_USER`、level が `LOG_INFO` で `messages` に混ざってしまうので、専用の `LOG_LOCAL6` / `LOG_DEBUG` に振る。

```diff
+ #define SYSLOG_HISTORY
- #  define SYSLOG_FACILITY LOG_USER
- #  define SYSLOG_LEVEL LOG_INFO
+ #  define SYSLOG_FACILITY LOG_LOCAL6
+ #  define SYSLOG_LEVEL LOG_DEBUG
```

rsyslog 側では、同じ facility と level を専用ファイルに振り分ける。

```conf
# It is a rule to save the HISTORY of BASH.
local6.debug /var/log/history.log
```

新しい bash を起動してコマンドを打つと、次の形式で残る。

```text
Sep 26 09:18:25 localhost /usr/local/bin/bash[3161]: HISTORY: PID=3161 UID=0 echo "test"
```

## 専用シェルは切り替えない

新しい bash（`/usr/local/bin/bash`）へのログインシェルの切り替え対象は `/etc/passwd` から `nologin` を除いて確認する。`sync`・`shutdown`・`halt` のようにログインシェルに専用コマンドが指定されているユーザーは、切り替え対象にしない。
