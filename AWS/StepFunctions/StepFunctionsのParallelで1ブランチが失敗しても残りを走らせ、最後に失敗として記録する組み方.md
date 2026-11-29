# Step Functions の Parallel で 1 ブランチが失敗しても残りを走らせ、最後に失敗として記録する組み方

Step Functions の Parallel ステートは、既定ではどれか 1 つのブランチが失敗すると全体が失敗し、ほかのブランチも止められる。ECS タスクのような独立したジョブを並べ、1 つが落ちても残りは最後まで流したいときに使った組み方。

## 組み方

1. 各ブランチのタスクに Catch を付け、`ErrorEquals` を `States.ALL` にして、Pass ステートへ流す。Pass は `{"error": "<ジョブ名>"}` のような目印を結果として返し、どのブランチが失敗したかを後段で分かるようにする
2. Parallel のあとに Pass を置き、全ブランチの結果を 1 つの文字列にまとめる
3. Choice でその文字列に目印が含まれるかを判定し、含まれていれば Fail へ流して、実行全体を失敗として記録する

```json
"JoinResults": {
  "Type": "Pass",
  "Parameters": { "results.$": "States.JsonToString($)" },
  "Next": "AnyFailed"
},
"AnyFailed": {
  "Type": "Choice",
  "Choices": [
    { "Variable": "$.results", "StringMatches": "*\"error\"*", "Next": "MarkFailed" }
  ],
  "Default": "Done"
}
```

## ECS のタスクで併せて効いたこと

- ECS の RunTask は `.sync` の統合（コンソールでは「タスクが完了するまで待機」）にしないと、タスクを起動した直後に次のステートへ進み、失敗を拾えない
- 実行時の入力をそのまま各ブランチで使いたいときは、コンテキストオブジェクトの `$$.Execution.Input` を参照する
