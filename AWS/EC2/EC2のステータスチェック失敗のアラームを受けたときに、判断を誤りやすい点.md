# EC2 のステータスチェック失敗のアラームを受けたときに、判断を誤りやすい点

EC2 の `StatusCheckFailed` のアラームを受けたときに、取り違えやすい点と確かめ方。実際の対応から整理した判断の基準。

## まず基盤側か OS 側かを分ける

`StatusCheckFailed` は、`StatusCheckFailed_System`（基盤側）と `StatusCheckFailed_Instance`（OS 側）のどちらかが 1 なら 1 になる。アラーム名からはどちらか分からないので最初に分ける。通知を見た時点で OK に戻っていると `describe-instance-status` では分からないので、ALARM だった時間帯の個別のメトリクスを引く。

```sh
aws cloudwatch get-metric-statistics --namespace AWS/EC2 \
  --metric-name StatusCheckFailed_System --dimensions Name=InstanceId,Value=i-0123456789abcdef0 \
  --start-time <start> --end-time <end> --period 60 --statistics Maximum
```

## 基盤側の失敗

- reboot では同じ物理ホストに留まるので直らない。stop → start で別のホストへ移す
- 簡易の自動復旧や recover アラームが効くので、まず 15 分ほど待つ（それまでの事例では数分で戻った）。待つ間に同じ AZ のほかのインスタンスも見て、ホスト 1 台の障害か AZ 全体かを分ける
- 基盤の障害の最中は stop が `stopping` のまま進まないことがある。10 分を超えたら `--force` を付ける
- Elastic IP の無いインスタンスはパブリック IP が変わる
- クラスターを組んでいるノードは、止める前にクラスターの状態と切り替え先を確かめる
- EC2 が起動してもアプリのプロセスが戻らないことがあるので、プロセスまで確かめる

## OS 側の失敗

自動復旧は効かない。再起動すると消えるので、その前にコンソールの出力と画面を取っておく。

```sh
aws ec2 get-console-output --instance-id i-0123456789abcdef0 --latest
aws ec2 get-console-screenshot --instance-id i-0123456789abcdef0 --query ImageData --output text | base64 -d > screen.jpg
```

## 何が起きたかの確かめ方

- 自動復旧が動いたかは CloudTrail に残らなかった。recover アラームの `describe-alarm-history --history-item-type Action` で見る。
- 止まった理由は、先に `StateTransitionReason` と `StateReason.Message` を見る。OS の中からの shutdown は CloudTrail に出ない
- 誰が止めたかを CloudTrail の `lookup-events` で引くと、1 日分でも件数が多く `--max-results` では届かない。JSON に保存してから `StopInstances`・`StartInstances`・`RebootInstances` に絞る

## 取り違えやすいこと

- 欠落データを `breaching` で扱う設定だと、止めているインスタンスはメトリクスが来ないので 2 周期で ALARM になる。通知文は `no datapoints were received for 2 periods`。意図して止めているなら、起動するまで ALARM のままになる
- 同じ時刻に鳴ったほかのアラーム（プロセスの監視など）を原因と決めつけない。EC2 が止まれば連鎖して鳴るが、前から止まっていたプロセスのアラームが偶然同じ時刻に並ぶこともある。いつから ALARM かを履歴で確かめてから結び付ける
- keepalived などで仮想 IP を切り替える 2 台を NLB のターゲットにしている構成では、待機系は平常時から unhealthy になっている。ヘルスチェックの状態では切り替わったかを判断できないので、後段への疎通で確かめる
- 冗長化していない台でバッチが動いているなら、止まっていた時間ではなく、後段の処理の締め切りに間に合うかで、復旧の確認だけで済ませるか業務影響として扱うかを決める

## 繰り返すとき

同じインスタンスで繰り返すなら、物理ホストか OS に続いている問題の兆しなので、2 回目で AWS サポートに問い合わせる。retirement などの予定イベントは次で見つけ、予定日時より前の都合のよい時間に前倒しで対処する。

```sh
aws ec2 describe-instance-status --include-all-instances --query 'InstanceStatuses[?Events]'
```
