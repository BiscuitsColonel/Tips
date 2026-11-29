# QuickSight を Athena のカスタム SQL で運用して踏んだこと（ユーザーの自動作成・共有・更新の失敗）

Amazon QuickSight（Enterprise）を IAM ユーザーの組織で使い、Athena のカスタム SQL からデータセットとダッシュボードを作って運用したときの注意点。ユーザーの入り口、共有の権限、定期更新の失敗の切り分けをまとめる。

## コンソールから入るとユーザーが自動で作られる

AWS マネジメントコンソールから QuickSight を開くと、その IAM の ID に対応する QuickSight ユーザーが自動で作られる。ユーザー管理を QuickSight 側（メールアドレスでの招待）に寄せたいなら、QuickSight 専用のサインイン URL から入るよう案内する。

```text
https://<region>.quicksight.aws.amazon.com/sn/auth/signin?qs-signin-user-auth=false
```

ロールは管理者・作成者・閲覧者に分け、既定は閲覧者にして、ダッシュボードを作るときだけ申請で作成者に上げた。「使用する AWS リソースの選択」で付けた権限は、実体としてはサービスロール `aws-quicksight-service-role-v0` にポリシーが足されていく。

## データセットと分析で効いたこと

- 「Visualize」を押すと分析画面に移って SPICE への取り込みが始まる。その分析をすぐ消しても、画面を離れても、取り込みは裏で続く
- データセットを共有フォルダに入れるだけでは、ほかのユーザーはその SQL を直せない。直させるなら、データソースも共有グループへ「所有者」で共有する（データソースの共有は「新しいデータセット」画面の既存データソースの一覧から行う）
- 分析のフィルタは対象を「このデータセットのすべてのビジュアル」にすると、ビジュアルごとに設定し直さずに済む
- ダッシュボードは、共有フォルダへ入れたうえで「どのユーザーでも検出可能」にしないと、権限があっても一覧に出てこない

## データセットの定期更新が失敗したとき

| 失敗 | 原因 | 対処 |
| --- | --- | --- |
| Query Timeout | Athena 側が一時的に大きく遅れることがある | まず再実行する。続くなら SQL を時間内に終わるよう直し、それでも足りなければ Service Quotas で Athena の DML クエリのタイムアウトの引き上げを申請する |
| `COLUMN_NOT_FOUND` などの SQL エラー | SQL の誤り | SQL を直す |
| `SlowDown` | Athena が読む S3 へのリクエストが多すぎてスロットリングされた。別のクエリと同時に走ったときに起きやすい | 更新のスケジュールをずらして同時実行を避ける |
| データソースの権限不足 | ほかの人が作ったデータソースを使えない | 全データソースに共有グループの権限をまとめて付ける |

```sh
for id in $(aws quicksight list-data-sources --aws-account-id 123456789012 \
    --query "DataSources[].DataSourceId" --output text); do
  aws quicksight update-data-source-permissions \
    --aws-account-id 123456789012 \
    --data-source-id "$id" \
    --grant-permissions Principal=arn:aws:quicksight:<region>:123456789012:group/default/<group>,Actions=quicksight:PassDataSource,quicksight:DescribeDataSourcePermissions,quicksight:UpdateDataSource,quicksight:UpdateDataSourcePermissions,quicksight:DescribeDataSource,quicksight:DeleteDataSource
done
```

更新の失敗は管理者向けのメール通知でも分かる。更新が集中する時間帯に絞って、失敗を見張るようにした。
