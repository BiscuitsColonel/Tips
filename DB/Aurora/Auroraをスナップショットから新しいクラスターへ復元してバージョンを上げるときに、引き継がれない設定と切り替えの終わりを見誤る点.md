# Aurora をスナップショットから新しいクラスターへ復元してバージョンを上げるときに、引き継がれない設定と切り替えの終わりを見誤る点

Aurora MySQL のマイナーバージョンを、インプレースではなく「スナップショットを取り、上の版を指定して新しいクラスターへ復元し、接続先を切り替える」方式で上げたときの記録。旧クラスターを残したまま切り替えるので戻しやすい一方、クラスター名とインスタンス名が変わることで漏れる設定が多い。検証環境で一度通し、実測した結果をもとに本番の手順を組んだ。

## 引き継がれるもの・引き継がれないもの（検証環境で実測）

| 項目 | 復元後 | 対応 |
| --- | --- | --- |
| CloudWatch Logs へのログのエクスポート | 引き継がれない（`EnabledCloudwatchLogsExports` が `null`） | 復元時に種類を全部指定する。監査ログを出している DB では、漏れると出力されない時間帯ができる |
| タグ | 元のクラスターで `CopyTagsToSnapshot` が無効なら、スナップショットにも復元先にも付かない | 復元時に指定する |
| ロググループの保持期間 | ロググループ名にクラスター名が入るので新しく作られ、保持期間が既定（無期限）になる | 最初のログが出てロググループができてから設定する |
| CloudWatch アラーム | 旧インスタンス名を見たまま `INSUFFICIENT_DATA` で残る。消えないので気づきにくい | 新しい名前で作り直す |
| IAM DB 認証、バックアップ保持期間、ストレージ暗号化、削除保護、マスターの認証情報 | 引き継がれた | 確認だけ |

アラームを Terraform で管理していて、インスタンス名のリストを data ソースで引いている構成だと、新しいインスタンスができるまで `terraform plan` 自体が失敗する。アラームの作り直しは切り替えのあとにしか適用できない。

## コンソールの復元画面は、元の設定ではなく AWS の既定値を出す

自動マイナーバージョンアップグレード、Performance Insights、拡張モニタリングは、元のクラスターで無効にしていても、復元画面では「有効」が初期表示になる。セキュリティグループも、そのままだと新規作成になることがある。画面で一つずつ外すしかないので、作成直後にクラスターとインスタンスの設定を CLI で取り、元のクラスターの値と突き合わせてから切り替えに進むことにした。変わってよいのはエンジンバージョン、名前、タグの値だけで、それ以外の差分は復元時の指定漏れとして直す。

```sh
aws rds describe-db-clusters --db-cluster-identifier new-cluster \
  --query 'DBClusters[0].{Ver:EngineVersion,PG:DBClusterParameterGroup,Logs:EnabledCloudwatchLogsExports,SG:VpcSecurityGroups[].VpcSecurityGroupId,IAMAuth:IAMDatabaseAuthenticationEnabled,DelProt:DeletionProtection,Tags:TagList}'
aws rds describe-db-instances \
  --query 'DBInstances[?DBClusterIdentifier==`new-cluster`].{ID:DBInstanceIdentifier,Class:DBInstanceClass,AZ:AvailabilityZone,AutoMinor:AutoMinorVersionUpgrade,PI:PerformanceInsightsEnabled,Mon:MonitoringInterval,CA:CACertificateIdentifier}'
```

CLI で復元するときは、`restore-db-cluster-from-snapshot` がクラスターしか作らない。続けて `create-db-instance` でインスタンスを作り、最初に作ったものがライターになる。元と同じ AZ にライターを置きたいなら、その AZ のインスタンスを先に作る。

補足（AWS の公式ドキュメントで確認）: コンソールで復元するとライターのインスタンスも作られるが、API や CLI で復元したときはインスタンスを明示的に作る必要があり、作るまでクラスターのエンドポイントは `creating` のまま。
出典（2026-11-29 確認）: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-restore-snapshot.html

## 切り替えの終わりは、旧クラスターへの接続が 0 になったことで判定する

接続先を書いたシークレットのホスト部分を新しいライターエンドポイントに替え、ECS のサービスを強制的に再デプロイして切り替えた。ECS のデプロイが完了と表示されたあとも、旧タスクは `DEACTIVATING` のまま旧クラスターへの接続を持ち続け、止まりきるまでさらに 6 分ほどかかった。ターゲットグループの登録解除の待ち時間（`deregistration_delay.timeout_seconds = 300`）のぶんである。ECS コンソールの停止済みの一覧は `desiredStatus` で絞り込むので、そこでは止まったように見える。

そこで、旧クラスターに残る接続元を数え、自分の接続以外が 0 になるまでを切り替えの時間とした。

```sh
mysql -h old-cluster.cluster-xxxx.ap-northeast-1.rds.amazonaws.com -u admin -N -B -e \
  "SELECT SUBSTRING_INDEX(HOST,':',1) AS src, COMMAND, TIME
     FROM information_schema.PROCESSLIST ORDER BY TIME DESC;"
```

スナップショットを取ってから切り替えるまでのあいだに旧クラスターへ書かれた行は、新クラスターには無い。この方式を選べたのは、その間に失われるのが数分で自動的に書き直される状態の列だけだと、アプリの作り手に確かめられたからだ。業務データが書かれ続ける DB なら、書き込みを止めるか、論理レプリケーションで差分を流す方式にする。

## 旧クラスターを消すときの順序

切り戻し用に 1 週間ほど残してから消した。

1. CloudWatch の `DatabaseConnections` で、旧クラスターへの接続が 0 のままであることを確かめる
2. リーダーを先に消す。ライターを先に消すとフェイルオーバーが起きて時間がかかる
3. ライターを消す。Aurora のスナップショットはクラスター単位なので、インスタンスを消してもスナップショットは作られない
4. `delete-db-cluster --final-db-snapshot-identifier` で最終スナップショットを取ってクラスターを消す。切り替えまでに旧クラスターへだけ書かれた行を、ここで残しておける

旧クラスターのロググループとアップグレード前のスナップショットは、保持期間の対象なので消さない。パスワードをコマンドラインで渡す手順にしているなら、作業用の踏み台を止める前にシェルの履歴と `~/.mysql_history` を消す。
