# サポート終了済みの CentOS 6 を CloudWatch Agent のオンプレミスモードで監視できるかを確かめた

サポートが終わった CentOS 6 のサーバーを、オンプレミス扱いの CloudWatch Agent で監視できるかを EC2 上で検証した記録。CPU・メモリ・スワップ・ディスクのメトリクスと、ログの送信までは確認できた。yum を vault へ向ける手順は [古い OS のパッケージ管理トラブル対処](../../Linux/古いOSのパッケージ管理トラブル対処.md) にある。

## 検証機の用意

AWS Marketplace の「CentOS 6 (x86_64) - with Updates HVM」を使った。古い版が要るときは、以前のバージョンを選ぶ画面で Software version を指定する。1704 で CentOS 6.9、1602 で 6.7 になった。ログインユーザーは `ec2-user` ではなく `centos` だった。

6.7 以前（とされる版）は TLS 1.2 に対応しておらず https の取得に失敗するので、yum の参照先には http で配っている vault のミラーを指定した。

## 資格情報はプロファイル名を決め打ちで置く

オンプレミスとして動かすので、インスタンスプロファイルではなく IAM ユーザーのアクセスキーを使う。root の `~/.aws/credentials` と `~/.aws/config` に、`AmazonCloudWatchAgent` というプロファイル名で置き、リージョンも同じプロファイルに書いた。

```ini
[AmazonCloudWatchAgent]
aws_access_key_id = <access_key_id>
aws_secret_access_key = <secret_access_key>
```

## 導入と起動はモードを明示する

centos/amd64 版の `amazon-cloudwatch-agent.rpm` を `rpm -ivh` で入れ、ウィザード（`amazon-cloudwatch-agent-config-wizard`）では「EC2 or On-Premises」で On-Premises を選ぶ。設定は `metrics_collected` に cpu・disk・swap・mem、`logs` の `collect_list` に `/var/log/secure` と `/var/log/messages` を書いた。disk は `ignore_file_system_types` に sysfs・devtmpfs・tmpfs・nfs4・vfat を入れ、`drop_device: true` にした。

読み込みと起動は `-m onPremise` を付けて行う。以後の起動・停止もモードを明示する。

```sh
amazon-cloudwatch-agent-ctl -a append-config -m onPremise -c file:<config.json> -s
amazon-cloudwatch-agent-ctl -m onPremise -a stop
amazon-cloudwatch-agent-ctl -m onPremise -a start
```
