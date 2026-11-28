# Aurora PostgreSQL が Swap の増加から OOM で落ちたあと、shared_buffers を下げずに監視と接続数の対処を先にした判断

Aurora PostgreSQL のライターがメモリ不足で再起動した障害のあと、「shared_buffers を下げるか、スペックを変えるか」を検討した記録。Aurora の shared_buffers の既定値は RDS より大きいので、同じ判断を迫られる場面は多い。

（Aurora PostgreSQL のライター 1 台・リーダー 1 台の構成）

## 何が起きたか

Enhanced Monitoring の OS メトリクスを障害当日の朝から並べて見ると、次の順に悪化していた。

1. 日中ずっと Swap が使われていた
2. 障害の直前に Swap が急に増え、Swap の読み書きで CPU 使用率が上限に張り付いた
3. 空きメモリがほぼ無くなり、メモリ確保に失敗して OOM でインスタンスが再起動した

メモリを圧迫していたのは、shared_buffers の外側で使われる領域（接続ごとのメモリや、クエリ実行時の work_mem）だった。shared_buffers は既定値（インスタンスのメモリの 7 割強）のままだった。

補足（公式の Knowledge Center で確認）: shared_buffers の既定値は、RDS PostgreSQL ではメモリの 25%、Aurora PostgreSQL ではインスタンスクラスに応じて 50〜75% になっている。Aurora はストレージ層の作りから OS のファイルキャッシュとの二重バッファを持たないためで、AWS は 75% の既定値を推奨している。接続数が多い、work_mem を大きく使う、といったワークロードでは下げる必要がある場合もある。
出典: https://repost.aws/knowledge-center/rds-aurora-postgresql-shared-buffers

## shared_buffers を下げなかった理由

shared_buffers を下げれば、接続とクエリに回せるメモリは増える。それでも据え置いたのは、下げたときの影響が読めなかったためだ。

- pg_buffercache で shared_buffers に何が載っているかは見られる。ただ、載っているページは押し出されて入れ替わるだけなので、「全部埋まっている」ことは「全部が効いている」ことを意味しない。下げたときにどのクエリが遅くなるかを、この数字からは見積もれなかった
- shared_buffers のおかげで速く返っているクエリがあれば、下げるとスロークエリとして表に出る。DB 全体が落ちるよりはよいが、それを本番で初めて知ることになる
- 下げるなら、dev 環境で極端に小さくして遅くなるクエリを洗い出す、という事前の確認ができる。これは後の段階に回した

## 先にやると決めたこと

1. Swap 使用量の監視を入れる。この障害の直接の兆候だったので、平常時の使用量より十分上にしきい値を置く。検知しても下がるのを待つしかない指標なので、空きメモリと組み合わせると異常を拾いやすい
2. スロークエリを定期的に改善まで持っていく。分析しやすいよう、DB ユーザーをアプリ単位に分ける
3. アプリごとの接続数に上限を設ける。上限の無いアプリが1つあれば、接続ごとのメモリでほかの対処が打ち消される
4. 1〜3 の効果を Swap の監視で確かめてから、スペックダウンや shared_buffers の調整に進む

ほかの案として、管理画面の読み取りをリーダーへ寄せ、リーダーだけスペックを上げる形がある。ライターが落ちたときの影響が大きいので負荷をリーダーへ逃がせるが、管理画面の重い処理の影響を、同じリーダーを使うアプリがそのまま受けるというトレードオフがある。

## 関連: アプリ側のコネクションプール

DB の接続先を DNS 名（FQDN）で切り替えられるようにするには、各アプリの接続ライブラリを HikariCP のような再接続の設定を持つものにそろえる。設定の例は次のとおり。`max-lifetime` を短めにして、接続先の切り替え後に古い接続が残り続けないようにしている。

```yaml
spring:
  datasource:
    url: jdbc:postgresql://${DBHOST}:5432/${DBNAME}?connectTimeout=5000&socketTimeout=10000
    hikari:
      minimum-idle: 5
      maximum-pool-size: 10
      connectionTimeout: 10000
      idle-timeout: 120000
      keepaliveTime: 60000
      max-lifetime: 120000
      leakDetectionThreshold: 10000
```
