# EC2（RHEL / Amazon Linux）の初期構築で、ロケール・タイムゾーン・ホスト名を cloud-init の初期化対象から外す

払い出し直後の EC2 に、ロケールとタイムゾーンとホスト名を設定するときの手順。cloud-init の初期化処理の対象から、ロケール・タイムゾーン・ホスト名を外しておく。

（2021-11 時点のメモ。RHEL と Amazon Linux で使った手順）

`/etc/cloud/cloud.cfg` の初期化モジュールの一覧から `locale` と `timezone` を外し、ホスト名は `preserve_hostname: true` で固定する。

```sh
# sed -i -e 's/ - locale/# - locale/g' -e 's/ - timezone/# - timezone/g' /etc/cloud/cloud.cfg
# echo "preserve_hostname: true" >> /etc/cloud/cloud.cfg
```
