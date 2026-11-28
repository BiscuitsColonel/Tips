# Slack 通知を API Gateway・SQS・Lambda の中継に集め、API 定義の公開順を Terraform でそろえた

バッチや Lambda がそれぞれ別のやり方で Slack に通知していたのを、1つの中継 API に集めたときの判断と、API 定義書の公開が API の更新より先に走る問題を Terraform で解いた方法をまとめる。

## 中継に集めた理由

集める前は、通知の方式がバッチごとに違い、Slack 側の構成が変わるたびにバッチ側を直していた。いちばん困っていたのは、バッチの処理と Slack 通知が同じ処理の中にあり、Slack への通知に失敗するとバッチ自体が異常終了扱いになるケースがあったことだ。

中継の構成は次のとおり。

- API Gateway（HTTP API）に、メッセージ送信とファイル送信の2つの API を置く。呼び出し側の認証は IAM ロールで行う
- API ごとに SQS と Lambda（Slack SDK for Python）を1組ずつ持たせる。API は受け付けた時点で応答を返し、Slack への送信は SQS の後ろで非同期に行う
- 新しい種類の通知を足すときは、API と SQS・Lambda の組を1つ足す

バッチ側は中継 API にリクエストを送るだけになるので、Slack の一時的な失敗がバッチの成否に影響しなくなる。要件として決めたのは、ファイル添付、チャンネル指定、メンションができることと、毎秒 100 件程度を送れることだった。

## API 定義書の公開が API の更新より先に走る

API 定義（OpenAPI の yml）を GitHub に push すると、CodePipeline が yml と、そこから作った Redoc の HTML を S3 に置き、Terraform で API Gateway を作る流れにした。最初の形では、HTML の公開と API Gateway の更新が別の段で動くので、API Gateway の設定が変わる前に定義書だけが新しくなってしまった。本当は、API Gateway に実際に適用した yml から作った定義書を公開したい。

そこで、次の形に設計し直した（資料は設計段階のもので、運用した結果の記録は無い）。

1. yml と Redoc の HTML を、S3 の `source/` に置く
2. Terraform の `aws_apigatewayv2_api` は、`source/` の yml を `body` に読み込んで作る
3. `null_resource` に `lifecycle { replace_triggered_by = [aws_apigatewayv2_api.<name>.body] }` を付け、その中で `source/index.html` を `deploy/index.html` へコピーする
4. 公開用の静的ウェブサイトホスティングは `deploy/` を見る

`body` が変わったときだけ `null_resource` が作り直されるので、定義書のコピーは API Gateway の更新と同じ apply の中で、更新のあとに走る。

`replace_triggered_by` は、参照したリソースかその属性が変わるとリソースを作り直す lifecycle の設定で、参照できるのは管理対象のリソースのアドレスだけである。ローカル値や変数を直接は書けないので、それらを引き金にしたいときは `terraform_data` を挟む（[lifecycle meta-argument](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)、2026-11 時点で確認）。
