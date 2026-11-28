# SQS FIFO の MessageGroupId を固定値にして Lambda の同時実行を 1 にしたときに変わること

API Gateway から SQS FIFO キューを経由して Lambda で処理する構成で、ある処理だけを 1 件ずつ順番に流したかった。Lambda 側の設定では同時実行を 1 にできず、キューへ入れるときの MessageGroupId を固定値にして直列にした。そのときの判断と、挙動として変わったことを残す。

## Lambda 側の設定では 1 にできない

SQS のイベントソースマッピングの最大同時実行数（`ScalingConfig.MaximumConcurrency`）は 2〜1,000 の範囲で、1 は指定できない。FIFO キューでは、同時に動く Lambda の数は MessageGroupId の種類の数と最大同時実行数の小さいほうで決まる（[Configuring scaling behavior for SQS event source mappings](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html)、2026-11-28 確認）。

そこで、API Gateway の統合でキューへ入れるときの MessageGroupId を、リクエストごとに一意な `$context.requestId` から固定の文字列に変えた。グループが 1 種類になるので、同時に動くのは 1 つだけになる。

| | 変更前 | 変更後 |
| --- | --- | --- |
| MessageGroupId（対象のパスだけ） | `$context.requestId` | 固定値（例 `mgid-0`） |
| Lambda の予約同時実行数・ESM の最大同時実行数 | 2 以上 | 変えない（直列化後は上限として効かない） |

同じ統合のテンプレートを他のパスも共有していたので、直列化していないパスの処理時間が変わっていないことも確かめた。巻き込みが起きるならそこに出る。

## 変わること

- 複数件を同時に投げても 1 件ずつ処理されるので、処理時間は件数に比例して伸びる
- 先頭のメッセージが失敗している間は、後続が配信されない。先頭が最大受信回数まで試されて DLQ へ移るまで、後続は「可視性タイムアウト × 最大受信回数」のあいだ待つ（300 秒 × 3 回なら最大 15 分）。DLQ へ移ったあとに後続の処理が再開し、メッセージが失われないことは開発環境で確かめた

この待ちが業務で許されるかを、想定する流量を前提に依頼元へ先に確かめてから入れた。
