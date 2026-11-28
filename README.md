# Tips

少しググっただけでは見つけにくい IT の知識をメモする。

書き方のルールは [.claude/rules/writing.md](.claude/rules/writing.md) にある。

## AWS

- ALB / [ALB のリスナールールの優先度を入れ替えてメンテナンス画面へ切り替える](AWS/ALB/ALBのリスナールールの優先度を入れ替えてメンテナンス画面へ切り替える.md)
- APIGateway / [Slack 通知を API Gateway・SQS・Lambda の中継に集め、API 定義の公開順を Terraform でそろえた](AWS/APIGateway/Slack通知をAPIGatewayとSQSとLambdaの中継に集め、API定義の公開順をTerraformでそろえた.md)
- Backup / [EBS スナップショットから EC2 を復旧する手順と、AWS Backup から EFS を復元したときの置き場所](AWS/Backup/AWS-Backupからの復元手順（EC2のEBSとEFS）.md)
- CDK / [CDK（TypeScript）の L1 コンストラクトで ALB と Auto Scaling グループを組み、userdata に設定ファイルを埋め込む](AWS/CDK/CDKのL1でALBとASGを組み、userdataへ設定ファイルを埋め込む.md)
- CloudWatch / [AWS の監視で決めたアラートのしきい値・通知レベルと、CloudTrail 由来アラートを受けたときの初動](AWS/CloudWatch/AWSの監視で決めたアラート基準と通知レベル、CloudTrail系アラートの初動.md)
- CloudWatch / [CloudWatch Synthetics の canary を改ざん検知に使って踏んだこと](AWS/CloudWatch/CloudWatch-Syntheticsのcanaryを改ざん検知に使って踏んだこと.md)
- CloudWatch / [CloudWatch Agent の設定ウィザードで詰まる点（collectd の types.db エラーとパラメータストア名）](AWS/CloudWatch/CloudWatchAgentの設定ウィザードで詰まる点.md)
- CloudWatch / [CloudWatch Logs を Firehose と Lambda で加工して S3 へ出力する（gzip の扱い）](AWS/CloudWatch/CloudWatchLogsをFirehoseとLambdaで変換してS3へ出力する.md)
- DirectConnect / [ホスト型接続から Transit VIF の専有 Direct Connect へ移したときの経路設計と監視の判断](AWS/DirectConnect/ホスト型接続からTransitVIFの専有DXへ移したときの経路設計と監視の判断.md)
- EC2 / [Amazon Linux 2 で OpenSSL 1.1.1 を自前ビルドし、httpd の mod_ssl だけを作り直して差し替える](AWS/EC2/AmazonLinux2でhttpdのmod_sslだけOpenSSL1.1.1でビルドし直す.md)
- EC2 / [インターネットアクセスの無い EC2 で yum を使う（S3 の Gateway 型 VPC エンドポイント）](AWS/EC2/インターネットアクセス無しでyumを使う.md)
- ECR / [本番へはステージングで確かめたイメージを ECR から昇格させ、コンポーネントごとのタグでデプロイする](AWS/ECR/本番へはステージングで確かめたイメージをECRから昇格させ、コンポーネントごとのタグでデプロイする.md)
- ECS / [ECS のブルーグリーンを CodeDeploy で組もうとして見送った理由](AWS/ECS/ECSのブルーグリーンをCodeDeployで組もうとして見送った理由.md)
- ECS / [ECS タスクの踏み台を中継に SSM のポート転送で DB へ繋ぐときの勘所](AWS/ECS/ECSタスクの踏み台を中継にSSMのポート転送でDBへ繋ぐときの勘所.md)
- ECS / [ECS のサービス間通信：ELB と Cloud Map（サービス検出）の違い](AWS/ECS/ELBとCloudMapの違い.md)
- ECS / [Fargate のタスクを固めるときに順序を誤ると止まる箇所](AWS/ECS/Fargateのタスクを固めるときに順序を誤ると止まる箇所.md)
- ECS / [FireLens から Firehose へのログがスロットリングされると、バッチ自体が遅くなる](AWS/ECS/FireLensからFirehoseへのログがスロットリングされるとバッチ自体が遅くなる.md)
- EventBridge / [EventBridge のイベントパターンを `aws events test-event-pattern` で確認する](AWS/EventBridge/test-event-patternでイベントパターンを確認する.md)
- Glue / [Glue ジョブのネットワーク設計とワーカー数の落とし穴（VPC・サブネット・S3 エンドポイント・IP 枯渇）](AWS/Glue/Glueジョブのネットワークとワーカー数の落とし穴.md)
- Lambda / [業務ごとのCSV取込と出力のLambdaを1本にまとめ、工程ごとの処理はRegistryで振り分けた判断](AWS/Lambda/業務ごとのCSV取込と出力のLambdaを1本にまとめ、工程ごとの処理はRegistryで振り分けた判断.md)
- SES / [メール OTP の MFA で届かないメールがバウンス率を押し上げるかを見積もり、対策を選んだ記録](AWS/SES/メールOTPのMFAで届かないメールがバウンス率を押し上げるかを見積もり、対策を選んだ記録.md)
- SSM / [Session Manager を IP 制限する IAM ポリシーと、Patch Manager でインスタンスを一時的に対象外にする方法](AWS/SSM/SessionManagerのIP制限とPatchManagerの対象外指定.md)
- VPC / [NLB はクロスゾーン負荷分散が無効だと、稼働中のターゲットが無い AZ に振られて通信が失敗する](AWS/VPC/NLBのクロスゾーン負荷分散を有効にしないとAZ間で偏る.md)
- VPC / [VPC の CIDR を作り直しで変えたときの順序と所要時間](AWS/VPC/VPCのCIDRを作り直しで変えたときの順序と所要時間.md)

## Ansible

- [自作 playbook「HAProxy + Pacemaker で冗長化した Web / SMTP 振り分け環境」の構成と順序依存](Ansible/ansible-haproxy_HAProxyとPacemakerとnginxとpostfixの構築playbook.md)
- [自作 playbook「PostgreSQL + Zabbix 構築」: 何をするものか、冪等にした書き方、bash 履歴の syslog 化](Ansible/ansible-zabbix_PostgreSQLとZabbixを冪等に構築するplaybook.md)
- [Ansible の ignore_errors・failed_when・check_mode・Gathering Facts を実際に動かして確かめた挙動](Ansible/ignore_errorsとfailed_whenとcheck_modeの挙動の違い.md)

## Container

- [Debian bullseye の devcontainer が apt-get の 404 で落ちたときに、bookworm へ上げて踏んだこと](Container/Debian bullseyeのdevcontainerがapt-getの404で落ちたときにbookwormへ上げて踏んだこと.md)
- [VirtualBox + Vagrant で CentOS 6/7 の検証 VM を複数台立てる Vagrantfile の構成](Container/VirtualBoxとVagrantで複数台の検証VMを立てる構成メモ.md)
- [Windows で Rancher Desktop と VS Code の Dev Container を動かすときに詰まった点](Container/WindowsでRancher-DesktopとDev-Containerを動かすときに詰まった点.md)
- [useradd の無いベースイメージで Java アプリを非 root で動かすときのユーザーの作り方](Container/useraddの無いベースイメージでJavaアプリを非rootで動かすときのユーザーの作り方.md)

## DB

- Aurora / [Aurora PostgreSQL が Swap の増加から OOM で落ちたあと、shared_buffers を下げずに監視と接続数の対処を先にした判断](DB/Aurora/Aurora-PostgreSQLがSwapからOOMで落ちたあとにshared_buffersを据え置いた判断.md)
- Aurora / [Aurora PostgreSQL の ZDP とフェイルオーバーでアプリ側に出たエラーと、HikariCP が旧ライターをつかみ続けた件](DB/Aurora/Aurora-PostgreSQLのZDPとフェイルオーバーでアプリ側に出たエラーと、HikariCPが旧ライターをつかみ続けた件.md)
- Aurora / [Aurora のバージョンアップ・スペック変更・パラメータ適用で測ったダウンタイムと、手順の選び方](DB/Aurora/Auroraのバージョンアップとスペック変更で測ったダウンタイムと手順の選び方.md)
- Aurora / [Aurora PostgreSQL のマスターユーザーは、FORCE ROW LEVEL SECURITY のテーブルでも RLS を受けない](DB/Aurora/AuroraのマスターユーザーはFORCE_ROW_LEVEL_SECURITYのテーブルでもRLSを受けない.md)
- Aurora / [Aurora PostgreSQL のリーダーインスタンスを変更すると、リーダー接続はどうなるか](DB/Aurora/リーダーインスタンス変更中の接続の挙動.md)
- MySQL / [MySQL のトリガー・シーケンステーブル・イベントで予約枠の整合性をデータベース側に持たせる設計例](DB/MySQL/トリガーとシーケンステーブルとイベントで予約枠を管理する設計例.md)
- PostgreSQL / [psql の COPY をファイル分割とテーブル分割で並列実行する投入シェルの設計と落とし穴](DB/PostgreSQL/COPYを並列実行してデータ投入を速くするシェルの設計.md)
- PostgreSQL / [Flyway のマイグレーションを基線にまとめ、既存環境は履歴の行だけ書き換えた手順](DB/PostgreSQL/Flywayのマイグレーションを基線にまとめ履歴の行だけ書き換えた手順.md)
- PostgreSQL / [Flyway の版番号とチェックサムで踏んだ事故と、build で落とすようにした検査](DB/PostgreSQL/Flywayの版番号とチェックサムで踏んだ事故と防ぎ方.md)
- PostgreSQL / [PGroonga のインデックスを、レプリケーション構成で別テーブルに作ってから名前を入れ替えて作り直す手順](DB/PostgreSQL/PGroongaのインデックスをレプリケーション構成で作り直す手順.md)
- PostgreSQL / [PGroonga のインデックスを持つテーブルを入れ替えて更新する運用と、壊れたときの掃除、レプリカへの WAL 反映待ち](DB/PostgreSQL/PGroongaのテーブル入れ替え運用とWAL反映待ちのプロシージャ設計.md)
- PostgreSQL / [Pgpool-II の運用で分かった、マニュアルだけでは気づきにくい挙動](DB/PostgreSQL/Pgpool-IIの運用で分かった挙動.md)
- PostgreSQL / [PostgreSQL 12 のレプリケーションで試した、フェイルオーバー後の切り戻しと、論理レプリケーションが競合で止まったときの読み飛ばし](DB/PostgreSQL/PostgreSQL12のレプリケーションで試した切り戻しと論理レプリケーションの競合対応.md)
- PostgreSQL / [PowerGres（PostgreSQL 派生製品）の運用で踏んだ問題と対処](DB/PostgreSQL/PowerGresの運用で踏んだ問題と対処.md)
- PostgreSQL / [RLS の下で行を書くマイグレーションは、テナントの束縛を忘れても黙って通る](DB/PostgreSQL/RLSの下で行を書くマイグレーションは束縛漏れでも黙って通る.md)
- PostgreSQL / [RPM と systemd で PostgreSQL・pgpool-II を運用するときに踏みやすい点（daemon-reload、contrib、pgpool_status）](DB/PostgreSQL/RPMとsystemdで運用するときに踏みやすい点とpgpoolのstatus復旧.md)
- PostgreSQL / [VACUUM のログの読み違えと、ロック・排他まわりの挙動メモ](DB/PostgreSQL/VACUUMとロックで分かった挙動.md)
- PostgreSQL / [WAL の書き込み量を測る方法と、pg_waldump で中身を覗くときの注意](DB/PostgreSQL/WALの書き込み量を測り中身を覗く.md)
- PostgreSQL / [effective_io_concurrency をビットマップヒープスキャンで試した結果（1 → 0 で 20.9 秒が 3.6 秒）](DB/PostgreSQL/effective_io_concurrencyの効果を計測した.md)
- PostgreSQL / [join_collapse_limit は結合全体ではなく、結合ツリーの塊ごとに効く](DB/PostgreSQL/join_collapse_limitは結合ツリーの塊ごとに効く.md)
- PostgreSQL / [json 列に \u0000 が入っていて ->> や -> がエラーになるときの対処と、json/jsonb を NoSQL 的に使うときの注意](DB/PostgreSQL/jsonの列にNULL文字が入っていて取り出せないときの対処.md)
- PostgreSQL / [pg_dump / pg_restore の -c と -C の挙動、DB・テーブル複製の手順](DB/PostgreSQL/pg_dumpとpg_restoreのオプション挙動の検証.md)
- PostgreSQL / [pg_hint_plan の Leading ヒントが効かないときは join_collapse_limit を疑う](DB/PostgreSQL/pg_hint_planで結合順を指定できないときの対処.md)
- PostgreSQL / [pg_rman でフルと増分を回す運用の勘所（保持期間の数え方・PITR の注意）](DB/PostgreSQL/pg_rmanによる日次バックアップ運用の勘所.md)
- PostgreSQL / [pg_statsinfo と pg_dbms_stats で踏んだ点（リポジトリ肥大・不正文字のループ・スキーマ不在）](DB/PostgreSQL/pg_statsinfoとpg_dbms_statsで踏んだ点.md)
- PostgreSQL / [COPY から INSERT 文を作る、ログの実行時間を SQL ごとに集計する、継承パーティションを一括で作るシェルのメモ](DB/PostgreSQL/psqlとシェルで作った小さな運用スクリプトのメモ.md)
- PostgreSQL / [PostgreSQL のサポート問い合わせで分かった、マニュアルを読んだだけでは気づきにくい挙動](DB/PostgreSQL/サポート問い合わせで分かった挙動メモ.md)
- PostgreSQL / [主キーの重複・インデックス破損・truncate の Permission denied を切り分ける](DB/PostgreSQL/データ破損と主キー重複の切り分け.md)
- PostgreSQL / [データ移行時に 2 つの PostgreSQL の定義を突き合わせる方法と、dblink を使うビューの接続先を一括で付け替える方法](DB/PostgreSQL/データ移行時のDB定義の突き合わせとdblink接続先の付け替え.md)
- PostgreSQL / [PostgreSQL のパーティションテーブルを使うべき場面と、実クエリでの速度比較](DB/PostgreSQL/パーティションテーブルの使いどころと速度比較.md)
- PostgreSQL / [マイグレーションをアプリの起動から CD へ移し、イメージと DB の版を照合する](DB/PostgreSQL/マイグレーションをアプリ起動からCDへ移しイメージとDBの版を照合する.md)
- PostgreSQL / [PostgreSQL 9.2 から 12 へ上げるときに、既存の SQL・スクリプト・設定が壊れる変更と調べ方](DB/PostgreSQL/メジャーバージョンアップ時に確認する非互換変更と調べ方9.3から12.md)
- PostgreSQL / [メモリ消費・バックアップ・クライアント接続まわりで分かった挙動（サポート問い合わせより）](DB/PostgreSQL/メモリ消費とバックアップと接続で分かった挙動.md)
- PostgreSQL / [PostgreSQL のレプリケーションで WAL が足りなくなる・同期が切れる・切り替えで迷うときの挙動メモ](DB/PostgreSQL/レプリケーションとWAL保持で分かった挙動.md)
- PostgreSQL / [保持期限を過ぎたデータの定期削除バッチで、バックアップした行と削除した行をそろえる](DB/PostgreSQL/保持期限を過ぎたデータの定期削除バッチでバックアップと削除の対象をそろえる.md)
- PostgreSQL / [PostgreSQL の性能・運用に効く Linux カーネル設定と postgresql.conf の値の選び方](DB/PostgreSQL/性能と運用に効くOS設定とpostgresql.confの設定値の目安.md)
- PostgreSQL / [自作ベンチマークスクリプトの作り方: 設定値を総当たりで変える pgbench、並列 INSERT、PostgreSQL と MongoDB の比較](DB/PostgreSQL/自作ベンチマークスクリプトの作り方_設定値スイープと並列INSERTとMongoDB比較.md)
- SQLServer / [SQL Server のバックアップを別サーバーにリストアするときに出たエラー二つ（排他アクセスが取れない、ファイルを復元できない）](DB/SQLServer/SQLServerのバックアップを別サーバーにリストアするときに出たエラー二つ.md)

## Design

- [AWS 環境の保守と障害一次対応を外部へ委託するときに先に決めておくこと](Design/AWS環境の保守と一次対応を外部へ委託するときに決めておくこと.md)
- [DDD とクリーンアーキテクチャ まとめ](Design/DDDとクリーンアーキテクチャの整理.md)
- [DR を作り込む前に、要求の出どころを確かめて範囲を決めた判断](Design/DRを作り込む前に、要求の出どころを確かめて範囲を決めた判断.md)
- [OpenAPI を機能ごとのファイルに分割して `$ref` で束ねたときの落とし穴](Design/OpenAPIを機能ごとのファイルに分割してrefで束ねたときの落とし穴.md)
- [Step Functions と ECS のバッチで、起動漏れと重複起動をどこで止めるか](Design/Step FunctionsとECSのバッチで起動漏れと重複起動をどこで止めるか.md)
- [TODO アプリのシステム設計を AWS で組む（負荷見積もりから通知・リマインドまで）](Design/TODOアプリのシステム設計をAWSで組む.md)
- [仕様書のExcelからDDLと設計書を生成する流れで、手で直した値が再生成で戻った件と防ぎ方](Design/仕様書のExcelからDDLと設計書を生成する流れで、手で直した値が再生成で戻った件と防ぎ方.md)
- [業務ルールの不変条件をマージ前に機械で止める検査の作り方](Design/業務ルールの不変条件をマージ前に機械で止める検査の作り方.md)
- [画面の二重送信と API の再送を、同じ冪等キーで止める](Design/画面の二重送信とAPIの再送を同じ冪等キーで止める.md)
- [要件が変わる前提で「変えやすさ」を設計の評価軸にし、上限値を設定値と物理上限に分ける](Design/要件が変わる前提で変えやすさを設計の評価軸にし、上限値を設定値と物理上限に分ける.md)
- [重い検索で共有の接続プールが埋まるときに、接続を増やさず検索条件を絞る判断](Design/重い検索で共有の接続プールが埋まるときに、接続を増やさず検索条件を絞る判断.md)

## HA

- [DRBD の下の LVM を拡張したあと create-md が「Device size would be truncated」で拒否されるときの回避](HA/DRBDのディスクを拡張するときcreate-mdが拒否される場合の回避.md)
- [HAProxy を Pacemaker で冗長化し、バックエンドは自動で切り戻さない構成の設計と設定値の理由](HA/HAProxyをPacemaker2台で冗長化しバックエンドを手動切り戻しにする設計.md)
- [LVS（NAT 方式）+ Keepalived で負荷分散と冗長化を組むときの前提と注意点](HA/LVSとKeepalivedの構築で押さえる点.md)
- [NLB 配下の HAProxy 冗長化（Pacemaker）を障害種別ごとに落として確認した結果と、切り替え時間の見積もり](HA/NLB配下のHAProxy冗長化のフェイルオーバー試験とダウンタイム見積もり.md)
- [Pacemaker で PostgreSQL ストリーミングレプリケーションを組むときに外せない点と動作確認の見方](HA/PacemakerでPostgreSQLレプリケーションを組むときの注意点.md)
- [Pacemaker + DRBD + PostgreSQL（CentOS 7）で先にやっておく systemd 修正とリポジトリ除外](HA/PacemakerとDRBDでPostgreSQLを組むときのsystemdユニット修正とリポジトリ除外.md)
- [Pacemaker の切り替え操作で制約が残る問題と、fail-count・cleanup の扱い](HA/Pacemakerのリソース移動で制約が残る問題とfail-countの扱い.md)

## IDE

- Eclipse / [Eclipse の設定](IDE/Eclipse/設定.md)
- IntelliJ / [IntelliJ IDEA で XML を整形すると SQL に差分が出るのを防ぐ](IDE/IntelliJ/設定.md)

## Linux

- [Ansible のインベントリで、ホストが STAGING か PRODUCTION のどちらか一方だけに属しているか事前チェックする](Linux/Ansibleでホストが本番とステージングの両方に属していないか事前チェックする.md)
- [EC2（RHEL / Amazon Linux）の初期構築で、ロケール・タイムゾーン・ホスト名を cloud-init の初期化対象から外す](Linux/EC2初期構築でcloud-initに初期設定を上書きさせない.md)
- [Windows のイベントログを nxlog で Linux の rsyslog に UDP 転送する](Linux/WindowsイベントログをnxlogでrsyslogにUDP転送する.md)
- [bash を SYSLOG_HISTORY 付きで再コンパイルし、全ユーザーのコマンド履歴を rsyslog に残す](Linux/bashのコマンド履歴をrsyslogに集める再コンパイル手順.md)
- [cron だけで N 世代を使い回すバックアップ（日数を N で割ったあまりをサフィックスにする）](Linux/cronでN世代を使い回すバックアップ.md)
- [logrotate を決まった時刻に回し、ローテート後の日付を前日にそろえ、失敗を syslog に残す](Linux/logrotateを決まった時刻に回し日付と失敗を管理する運用.md)
- [Ubuntu・CentOS 7 のデスクトップへ VNC で接続するときの暗号化エラーと再起動時の対処](Linux/デスクトップ環境へVNCで接続するときの落とし穴.md)
- [DB サーバーのバックアップ先に CIFS/NFS 共有をマウントするときの勘所（マウント先の作り方と UID/GID の揃え方）](Linux/バックアップ用の共有ストレージをfstabでマウントするときの勘所.md)
- [EOL した CentOS の yum 復旧・旧バージョン導入と、Ubuntu の dpkg 上書きエラー対処](Linux/古いOSのパッケージ管理トラブル対処.md)

## Middleware

- [Apache 2.2 の httpd.conf を 2.4 に持ち込んだときに出るエラーと対処](Middleware/Apache2.2から2.4へhttpd.confを持ち込んだときのエラーと対処.md)
- [Log4j 1.2 から 2 へブリッジで移すと、JSON ログの形が変わり、位置情報の出力が重くなる](Middleware/Log4j1.2から2へブリッジで移すと、JSONログの形が変わり、位置情報の出力が重くなる.md)
- [Spark 2.4 の SQL で日本語の列名を書くと ParseException になる（バッククォートで回避）](Middleware/Spark2.4のSQLで日本語の列名がParseExceptionになるときの回避.md)
- [rsyslog の標準スキーマを PostgreSQL のパーティションテーブルにするときに変える点](Middleware/rsyslogのログをPostgreSQLのパーティションテーブルに入れるときの変更点.md)

## Mobile

- [Android アプリでデータの保存先を変えた版を切り戻すと、古い保存先に残った古いデータが読まれる](Mobile/Androidアプリでデータの保存先を変えた版を切り戻すと、古い保存先に残った古いデータが読まれる.md)
- [取引先の MDM へ iOS アプリを配るときに、取引先の署名鍵を預からない方式を選ぶ](Mobile/取引先のMDMへiOSアプリを配るときに、取引先の署名鍵を預からない方式を選ぶ.md)
- [業務用 Android 端末へ OS パッチとアプリを遠隔配信して踏んだこと](Mobile/業務用Android端末へOSパッチとアプリを遠隔配信して踏んだこと.md)
- [業務用モバイルアプリの毎年のOS対応で、iPadのマルチタスク表示と最低iOSとストア掲載停止で踏んだこと](Mobile/業務用モバイルアプリの年次OS対応とストア要件で踏んだこと.md)

## Monitoring

- [CloudWatch Logs のフィルターパターンで、時刻とホストの組み合わせを除外する](Monitoring/CloudWatch-Logsのフィルターパターンで時刻とホストを指定して除外する.md)
- [CloudWatch アラームの発報試験で分かった、届かない経路と鳴りすぎる条件](Monitoring/CloudWatchアラームの発報試験で分かった、届かない経路と鳴りすぎる条件.md)
- [Pacemaker・DRBD・corosync の異常を、重み付きの整数 1 つにして Zabbix へ送る](Monitoring/Pacemaker・DRBD・corosyncの異常を1つのZabbix項目に重み付き整数で載せる.md)
- [Zabbix のアクティブチェックが動かないときのエラーメッセージ別の確認点](Monitoring/Zabbixのアクティブチェックが動かないときの確認点.md)
- [Zabbix のグラフを日本語にする設定と、pg_monz で PostgreSQL / Pgpool-II を監視する前提設定](Monitoring/Zabbixのグラフの日本語化とpg_monzの前提設定.md)
- [rsyslog の停止を、ログの更新と cron の生存の 2 項目で見張って自動再起動する](Monitoring/rsyslogの停止をログの更新とcronの生存の2項目で見張る.md)

## Security

- [CSP を Report-Only から始めるか最初から強制するかと、各ディレクティブの選び方](Security/CSPをReport-Onlyから始めるか最初から強制するかと、各ディレクティブの選び方.md)
- [Cognito と自前 DB の両方に利用者の状態を持つときの、停止・再開・休眠処理の落とし穴](Security/Cognitoと自前DBの両方に利用者の状態を持つときの停止・再開・休眠処理の落とし穴.md)
- [Cognitoのカスタムログイン画面では、パスワードを伴う経路をAdmin系APIに寄せ、プール側の許可フローと対で変える](Security/Cognitoのカスタムログイン画面では、パスワードを伴う経路をAdmin系APIに寄せ、プール側の許可フローと対で変える.md)
- [Cognitoのパスワード履歴を入れると、同じ値でChangePasswordを呼ぶ再認証が壊れる](Security/Cognitoのパスワード履歴を入れると、同じ値でChangePasswordを呼ぶ再認証が壊れる.md)
- [IP 制限を特定のホスト名だけに掛けるなら、ロールとログインできるホストを結び付ける](Security/IP制限を特定のホスト名だけに掛けるなら、ロールとログインできるホストを結び付ける.md)
- [バッチで KMS のデータキーを使い、AES-CTR で項目を暗号化する](Security/KMSのデータキーとAES-CTRでバッチの項目を暗号化する.md)
- [パスワード再設定リンクのトークンはアクセスログのクエリに残るので、開いた時点で使い切ってセッションへ移す](Security/パスワード再設定リンクのトークンはアクセスログのクエリに残るので、開いた時点で使い切ってセッションへ移す.md)
- [複数サーバーのパスワード定期変更を、管理用 DB 1つから一括で反映する](Security/パスワード定期変更を管理用DBで一括反映する.md)
- [パスワード欄の表示切り替えを、CSP で nonce 付きの1本のスクリプトだけ許して足す](Security/パスワード欄の表示切り替えを、CSPでnonce付きの1本のスクリプトだけ許して足す.md)
- [メール MFA を使う Cognito のプールで、パスワード再設定をどう持つか](Security/メールMFAを使うCognitoのプールでパスワード再設定をどう持つか.md)
- [メール OTP だけの MFA で受信箱を失った利用者の戻し方と、Cognito で登録メールを付け替えるときの落とし穴](Security/メールOTPだけのMFAで受信箱を失った利用者の戻し方と、Cognitoで登録メールを付け替えるときの落とし穴.md)
- [招待するアカウントの「宛先の保存」と「発行」を分けるときの置き場と、Cognito と自前 DB の失敗順](Security/招待するアカウントの宛先の保存と発行を分けるときの置き場と、Cognitoと自前DBの失敗順.md)
- [認証基盤の一過性の失敗と資格情報の失効を別の例外に分けないと、Cognitoのスロットリングだけでログアウトされる](Security/認証基盤の一過性の失敗と資格情報の失効を別の例外に分けないと、Cognitoのスロットリングだけでログアウトされる.md)
- [転送ヘッダーを信頼する設定の悪用のされ方と、前段のフィルタを通さないテストの空振り](Security/転送ヘッダーを信頼する設定の悪用のされ方と、前段のフィルタを通さないテストの空振り.md)

## SpringBoot

- [Java 8 から Java 21 へ上げた HTTP アプリで、同じ負荷の応答時間と CPU 使用率を比べた](SpringBoot/Java8からJava21へ上げたHTTPアプリで、同じ負荷の応答時間とCPU使用率を比べた.md)
- [Spring Boot 4 と Java 25 で新規にバックエンドを組んで踏んだ非互換](SpringBoot/Spring Boot 4とJava 25で新規に組んで踏んだ非互換.md)
- [Spring Modulith の verify を後から入れるために、パッケージの循環を凍結して減らす](SpringBoot/Spring Modulithのverifyを後から入れるためにパッケージの循環を凍結して減らす.md)
- [Thymeleaf SSR で JavaScript を使わずに確認モーダルを組む](SpringBoot/Thymeleaf SSRでJavaScriptを使わずに確認モーダルを組む.md)
- [Spring Boot のコンテキストパスを設定する](SpringBoot/コンテキストパスの設定.md)

## Terraform

- [AWS の構築で plan は通るのに apply で落ちた箇所と直し方](Terraform/AWSの構築でplanは通るのにapplyで落ちた箇所と直し方.md)
- [Terraform が持たないものを一覧にして構築と引き継ぎの漏れを防ぐ](Terraform/Terraformが持たないものを一覧にして構築と引き継ぎの漏れを防ぐ.md)
- [Terraform の設計ガイドラインで決めたことと、本番適用で踏んだこと](Terraform/Terraformの設計ガイドラインで決めたことと本番適用で踏んだこと.md)
- [Terragrunt で tfstate をリソース単位に分割して運用するときの勘所](Terraform/Terragruntでtfstateを分割して運用するときのメモ.md)
- [Terraform の ignore_changes で RDS の再作成や秘密値の上書きを避ける](Terraform/ignore_changesで再作成と値の上書きを避ける.md)
- [.terraform.lock.hcl の zh と h1 の違いと、複数プラットフォームで checksum が合わないときの考え方](Terraform/プロバイダのロックファイルのzhとh1.md)
- [本番の定義を使い捨て環境へ流して初回リリースを通しで試した結果](Terraform/本番の定義を使い捨て環境へ流して初回リリースを通しで試した結果.md)
- [適用済みで未マージの変更があるときに apply して消した事故と復旧](Terraform/適用済みで未マージの変更があるときにapplyして消した事故と復旧.md)
- [terraform plan・apply を速くする](Terraform/高速化.md)

## Windows

- [PC を経由して PS4 などの機器をインターネットに繋ぐ（ブリッジ接続と ForceCompatibilityMode）](Windows/PCからPS4へLANを繋ぐブリッジ接続とForceCompatibilityMode.md)
- [PowerShell と VBScript で、スヌーズ付きの Windows トースト通知（リマインダー）を出す](Windows/PowerShellとVBScriptでスヌーズ付きトースト通知を出す.md)
- [Tera Term マクロで SSH に自動ログインする（パスワード認証・鍵認証・踏み台経由）](Windows/TeraTermマクロでSSH自動ログイン.md)

## Work

- AI開発 / [AI にソースを静的解析させて不具合を調べるときのレポートの型と、そこで見つかった直し方の落とし穴](Work/AI開発/AIにソースを静的解析させて不具合を調べるときのレポートの型と、そこで見つかった直し方の落とし穴.md)
- AI開発 / [Claude Code に任せる操作の境界を permissions の ask で引く](Work/AI開発/Claude Codeに任せる操作の境界をpermissionsのaskで引く.md)
- AI開発 / [Claude Code の rules を paths で必要なときだけ読ませる](Work/AI開発/Claude Codeのrulesをpathsで必要なときだけ読ませる.md)
- AI開発 / [GitHub Projects の工程管理を、人ではなく Claude Code に更新させる運用の勘所](Work/AI開発/GitHub-Projectsの工程管理をClaude-Codeに更新させる運用の勘所.md)
- AI開発 / [PR の AI レビューを CI で回して踏んだ落とし穴](Work/AI開発/PRのAIレビューをCIで回して踏んだ落とし穴.md)
- AI開発 / [チーム共通の設定リポジトリをstash付きのpullで更新すると個人のファイルが消える](Work/AI開発/チーム共通の設定リポジトリをstash付きのpullで更新すると個人のファイルが消える.md)
- PC / [PC のセットアップ（macOS）](Work/PC/setup.md)
- テスト / [Checkstyle と SpotBugs を違反 0 件で止めるときの設定の穴](Work/テスト/CheckstyleとSpotBugsを違反0件で止めるときの設定の穴.md)
- テスト / [E2E で Cognito の共有ユーザーとメールを使うときの落とし穴](Work/テスト/E2EでCognitoの共有ユーザーとメールを使うときの落とし穴.md)
- テスト / [テスト計画のレビューで指摘された観点](Work/テスト/テスト計画のレビューで指摘された観点.md)
- テスト / [デプロイ後の E2E を CD に載せて起きた版ずれと時間切れ](Work/テスト/デプロイ後のE2EをCDに載せて起きた版ずれと時間切れ.md)
- テスト / [フレームワークの版上げ前後を性能試験で比べたときに、測り直しになった原因](Work/テスト/フレームワークの版上げ前後を性能試験で比べたときに測り直しになった原因.md)
- テスト / [人が触る結合テストを最小にして網羅を E2E へ移す](Work/テスト/人が触る結合テストを最小にして網羅をE2Eへ移す.md)
- テスト / [結合テストの前に複数観点の AI レビューを収束するまで回す](Work/テスト/結合テストの前に複数観点のAIレビューを収束するまで回す.md)
- テスト / [結合テストの品質をテスト密度とバグ密度で判定し、外れたら工程別に強化テストを組む](Work/テスト/結合テストの品質をテスト密度とバグ密度で判定し、外れたら工程別に強化テストを組む.md)
- テスト / [緑のまま何も検査していないテストを見抜く](Work/テスト/緑のまま何も検査していないテストを見抜く.md)
- 業務自動化 / [業務自動化の優先度の付け方と、GAS・Jira・AI の相談窓口で踏んだこと](Work/業務自動化/業務自動化の優先度の付け方と、GASとJiraとAIの相談窓口で踏んだこと.md)
- 開発プロセス / [Four Keys を自社で計測するときに決めた定義と、集計で踏んだ落とし穴](Work/開発プロセス/Four-Keysを自社で計測するときに決めた定義と集計の落とし穴.md)
- 開発プロセス / [変更・リリース管理を専用の ITSM ツールから Jira へ移したときに、残した承認と外した項目](Work/開発プロセス/変更管理をITSMツールからJiraへ移したときに残した承認と外した項目.md)
- 開発プロセス / [工程判定のクライテリアとリリース判定をチェックシートで回すときに決めたこと](Work/開発プロセス/工程判定のクライテリアとリリース判定をチェックシートで回すときに決めたこと.md)
- 開発プロセス / [期日が固定の改修で、振り返りから分かった進め方](Work/開発プロセス/期日が固定の改修で、振り返りから分かった進め方.md)
- 開発プロセス / [組み込んだ SaaS の SDK が終了するときに、放置か削除かを運用中の実績で判断した記録](Work/開発プロセス/組み込んだSaaSのSDKが終了するときに、放置か削除かを運用中の実績で判断した記録.md)
- 開発プロセス / [要件が固まらないときに仮決めで進める判断と、仮決めを管理する形](Work/開発プロセス/要件が固まらないときに仮決めで進める判断と、仮決めを管理する形.md)
