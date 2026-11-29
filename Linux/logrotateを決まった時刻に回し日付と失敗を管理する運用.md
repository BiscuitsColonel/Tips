# logrotate を 0 時に回すとローテート後の日付が当日になる問題と、失敗を syslog の ALERT に一本化した判断

複数サーバーのログローテーションを Ansible で配布していたときの工夫のうち、ローテート後のファイル名の日付を前日にそろえる点と、失敗を `logger` に残す点を残す。アプリ名・パスは載せず、仕組みだけ書く。

（2021-10 時点のメモ。RHEL 系の OS。playbook 本体は載せない）

## ローテート後のファイル名の日付を前日にそろえる

0 時に回すと、ローテートされるのは前日分のログなのに、`dateext` が付ける日付は当日になる。`lastaction` でファイル名の日付を前日に付け替えていた。

```conf
/var/log/example/*.log {
  daily
  rotate 7
  missingok
  dateext
  dateformat .%Y%m%d
  sharedscripts
  lastaction
    for LOG_FILE in $1
    do
      /bin/mv -f ${LOG_FILE}.`date +%Y%m%d` ${LOG_FILE}.`date +%Y%m%d --date '1 days ago'`
    done
  endscript
}
```

logrotate の man には `dateyesterday`（`dateext` の日付に昨日の日付を使う）という設定値もある。このメモの時点でこちらを使っていたか、CentOS 7 の logrotate で使えるかは確認していない。

## 失敗を syslog の ALERT に一本化する

logrotate をラッパーで呼び、異常終了なら `logger` で ALERT を出す。`/etc/cron.daily00/logrotate` に置く。

```sh
#!/bin/sh

/usr/sbin/logrotate -s /var/lib/logrotate/logrotate.status /etc/logrotate.conf
EXITVALUE=$?
if [ $EXITVALUE != 0 ]; then
    /usr/bin/logger -t logrotate "ALERT exited abnormally with [$EXITVALUE]"
fi
exit 0
```

最後を `exit 0` にしているので、cron のジョブとしては常に成功扱いになり、失敗の通知は syslog の ALERT に一本化される。
