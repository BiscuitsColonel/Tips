# サポート終了済みの CentOS 6 を CloudWatch Agent のオンプレミスモードで監視できるかを確かめた

サポートが終わった CentOS 6 のサーバーを、オンプレミス扱いの CloudWatch Agent で監視できるかを EC2 上で検証した記録。CPU・メモリ・スワップ・ディスクのメトリクスと、ログの送信までは確認できた。yum を vault へ向ける手順は [古い OS のパッケージ管理トラブル対処](../../Linux/古いOSのパッケージ管理トラブル対処.md) にある。

## TLS 1.2 非対応の旧 OS の場合は、yum の参照先に http の vault を使う

6.7 以前（とされる版）は TLS 1.2 に対応しておらず https の取得に失敗するので、yum の参照先には http で配っている vault のミラーを指定した。

## 資格情報はプロファイル名を決め打ちで置く

オンプレミスとして動かすので、インスタンスプロファイルではなく IAM ユーザーのアクセスキーを使う。root の `~/.aws/credentials` と `~/.aws/config` に、`AmazonCloudWatchAgent` というプロファイル名で置き、リージョンも同じプロファイルに書いた。

```ini
[AmazonCloudWatchAgent]
aws_access_key_id = <access_key_id>
aws_secret_access_key = <secret_access_key>
```

## 導入と起動はモードを明示する

読み込みと起動は `-m onPremise` を付けて行う。以後の起動・停止もモードを明示する。

```sh
amazon-cloudwatch-agent-ctl -a append-config -m onPremise -c file:<config.json> -s
amazon-cloudwatch-agent-ctl -m onPremise -a stop
amazon-cloudwatch-agent-ctl -m onPremise -a start
```
