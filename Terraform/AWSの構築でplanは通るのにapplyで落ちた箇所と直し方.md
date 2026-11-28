# AWS の構築で plan は通るのに apply で落ちた箇所と直し方

ECS・Step Functions・SQS・ALB・Lambda などを Terraform で作ったときに、ダミーの入力での検証や plan では見つからず、実際の state への plan・apply で初めて落ちた箇所をまとめる。

（AWS プロバイダ 6 系で確認）

## 同じ apply で作る値で `count` を決めると落ちる

Cloud Map のサービス（`aws_service_discovery_service`）を作るかどうかを、名前空間の ID が null かどうかで `count` と `for_each` に渡していた。名前空間も同じ apply で作る場合、plan の時点ではその ID が決まっておらず、`Invalid count argument` になる。リテラルの真偽値の変数で決める形に変えた。

## ARN を命名規則から組み立てると、名前が変わったときに合わない

IAM ポリシーで SQS のキューの ARN を命名規則から組み立てていた。古い命名を使うかどうかの変数を切り替えると実際のキュー名が変わり、`CreateEventSourceMapping` が `sqs:ReceiveMessage` の権限不足で落ちた。`aws_sqs_queue.<名前>[0].arn` のように、リソースの属性を参照する形にした。

## 逆に、自分の ARN を属性で参照すると循環して落ちる

ステートマシンのロールのインラインポリシーで、重複起動を検出するために、そのステートマシン自身の ARN を属性で参照していた。Terraform はポリシーをステートマシンの後に作ろうとするが、`CreateStateMachine` は作成時にログの出力先への権限を検証する。ポリシーがまだ無いので、作成はログの出力先への権限不足（`not authorized to access the Log Destination`）で失敗する。ポリシーだけを `-target` で apply しても同じだった。

ポリシーの中の ARN を名前から組み立て、ステートマシンにポリシーへの `depends_on` を付けた。権限は変わらない。すでに作ってある環境にも同じ潜在的な不具合が残り、作り直すと再発する。

## ALB の Lambda ターゲットの登録が権限より先に走る

`RegisterTargets` が、ALB に Lambda の呼び出しを許す `aws_lambda_permission` より先に走り、`AccessDenied` で落ちた。もう一度 apply すると通った。登録に、許可への `depends_on` を付ける。

## import は設定全体を評価する

VPC を作り直して Aurora と Secret の版を import しようとしたら、関係のない data source（CloudFront の VPC オリジンが作るセキュリティグループ）がまだ無いために import が落ちた。import は設定全体を評価するので、参照先がそろってから行う。

## ECR のリポジトリ名を変えるときは state から外してから作る

ECR のリポジトリ名を変えると作り直しになる。動いているタスク定義は古い URI を参照しているので、新しい定義が出る前にタスクが入れ替わると pull に失敗する。次の順にした。

1. 動いているイメージを控える
2. 古いリポジトリとポリシーを `terraform state rm` する（plan の削除が 0 になる）
3. 保存した plan ファイルで新しいリポジトリを作る
4. `docker pull --platform linux/amd64` で最新のイメージを取り、新しいリポジトリへ push してダイジェストを比べる
5. 新しい URI で CD を流す
6. 安定を確かめてから、古いリポジトリを `aws ecr delete-repository --force` で消す

この後は、古いリポジトリを参照するタスク定義へは戻せない。

## 名前を変えると作り直しになるものは `moved` で避ける

クラスタ・サービス・タスク定義のファミリー・ロググループの名前を変えると作り直しになる。モジュールへ移すだけなら `moved` ブロックで、作り直さずにクラスタとロググループを移せた。`ignore_changes = all` のタスク定義を作り直したいときは、`-replace` を付けないと作り直されない。

## そのほか

- **モジュールの参照をコミット SHA に固定すると、`depth=1` が使えない。** go-getter が `depth requires a branch or tag` で落とす
- **apply の途中でパイプラインが動くと失敗する。** CD のパイプラインを作った直後や、apply の途中に CD が起動すると、依存するリソース（ElastiCache や Secret の値）がまだ無いので失敗した。apply が終わってから流し直す
- **AZ ごとの上限で NAT ゲートウェイを作れないことがあった。** EIP の上限の表示は使用数より小さい値が出るなど当てにならなかったので、実際に1つ割り当てて確かめた

手元の plan がプロバイダの起動で止まった件は [.terraform.lock.hcl の zh と h1](プロバイダのロックファイルのzhとh1.md) に書いた。
