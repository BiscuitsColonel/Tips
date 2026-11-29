# Step Functions と ECS のバッチで、起動漏れと重複起動をどこで止めるか

画面の操作をきっかけに ECS Fargate のタスクで非同期のバッチを動かすときに、起動の経路の選び方と、Step Functions の定義・アプリ・DB のどこに何を任せるかの整理。ジョブ1本ごとにステートマシンを1本置き、バッチは1つのイメージにまとめる構成を例にする。

## 起動の経路: SQS + Lambda + RunTask か、Step Functions の runTask.sync か

「1回きりのジョブ起動に Step Functions は重い」として、SQS と中継の Lambda から `RunTask` を呼ぶ形が候補に挙がることがある。比べるときに見落としやすいのは、`RunTask` の失敗の形である。

| 失敗の形 | SQS の再配信で取り戻せるか |
| --- | --- |
| `RunTask` の応答に `failures` が入る（キャパシティ不足など） | 取り戻せる。呼んだその場で分かる |
| スロットリング | 取り戻せる |
| `RunTask` は成功したのに、タスクが RUNNING に達しない（イメージの pull の失敗、ENI を確保できない、Secret を読めない） | 取り戻せない。呼び出しが成功した時点でメッセージは消える |

3つ目に備えるなら、`DescribeTasks` を繰り返して RUNNING を待つコードが要る。`ecs:runTask.sync` はタスクの終了まで待ち、タスクが落ちればステートマシンの実行が失敗するので、この待ちを自分で書かずに済む。「重い」かどうかは、起動の確認と完了の待ちを自前で抱えるコードとの比較で判断する。

一方、「ジョブの行を DB に commit してから起動を呼ぶまでの間にプロセスが落ちると、起動が消える」問題は、どちらの経路でも消えない。SQS でも commit してから送るので、送る前に落ちれば同じである。経路で起動を保証しようとせず、DB のジョブの行を正本にし、「受付は済んだのに始まらない行」と「始まったのに進まない行」を定期の走査で探す形にする。

## 起動に失敗したときだけ、ClientToken を作り直して起こし直す

タスクの失敗を分ける Choice の例（状態名・キー名・数値は例）:

```json
"RouteFailure": {
  "Type": "Choice",
  "Choices": [
    { "And": [
        { "Variable": "$.failure.Cause", "StringMatches": "*TaskFailedToStart*" },
        { "Variable": "$.attempt.count", "NumericLessThan": 2 } ],
      "Next": "RenewTokenAndWait" },
    { "Variable": "$.failure.Cause", "StringMatches": "*\"ExitCode\":2,*", "Next": "NeedsOperator" }
  ],
  "Default": "Failed"
}
```

`runTask.sync` の Task に `TimeoutSeconds` と、ECS の一時的な例外への Retry を付け、`States.TaskFailed` を Catch してこの Choice へ渡す。`RenewTokenAndWait` では `States.UUID()` で ClientToken を作り直し、試行回数を増やし、少し待ってから同じ Task へ戻る。ClientToken が同じままだと、ECS は前と同じ起動要求とみなす。

コンテナが終了コード 1 で終わる業務上の失敗（`StopCode=EssentialContainerExited`）は `TaskFailedToStart` に一致しないので、起こし直されずにそのまま失敗する。

## 終了コードで終わり方を3つに分ける

| 終了コード | 意味 | ステートマシンの終わり方 |
| --- | --- | --- |
| 0 | 成功。対象が0件の回と、完了済みの対象を同じ入力でもう一度起こした回も含める | 成功 |
| 1 | 続けられない失敗で、途中でやめた | `Failed` |
| 2（例） | 最後まで処理したが、人が手を入れるまで解消しない事象が残った | `NeedsOperator` |

「人の対応が要る」を独立させるのは、失敗の件数でアラームを鳴らすと、次の回で自然に解消する一時的な失敗まで混ざって毎回鳴るためである。人の対応が要る事象は件数とは別に持ち、1件でもあれば処理を終えてから専用の終了コードで終える。同じ事象で回ごとに鳴らないよう、ERROR は最初に見つけた回だけにし、残っている間は WARN にする。

「排他のロックが取れず1件も処理しなかった」と「対象が0件だった」も分けて記録する。件数はどちらも0でも、運用側が次にすることが違う。

## 重複起動は、定義の先頭で入力を比べて止める

定義の冒頭で `listExecutions` を RUNNING で呼び、自分以外の実行の入力を `describeExecution` で取って比べ、同じ入力の実行があればタスクを起こす前に Fail で終える。定時起動のジョブは何か1本でも動いていれば止め、画面から起こすジョブは入力が一致するときだけ止める。

`StartExecution` に実行名（`name`）を渡して重複を防ぐ案は、名前が重なると `ExecutionAlreadyExists` で起動自体が拒まれ、通すべき2回目まで止まる。二重の処理を最後に止めるのはジョブの中の条件付き UPDATE（「待ちの状態のときだけ処理中へ変える」を1文で行う）とロックで、ステートマシンの検査を抜けた2本目もここで止まる。

監視で気をつける点:

- 重複として止めた実行も、メトリクスでは `ExecutionsFailed` に数えられる
- 人が `StopExecution` で止めた実行は ABORTED になり、失敗としては数えられない。実行の失敗だけを監視していると気づけない

## TimeoutSeconds で打ち切ると、タスクも止まるか

`.sync` のタスクを止めるきっかけとして、Task の `TimeoutSeconds` はドキュメントに挙がっていなかった。止まらないなら、打ち切られた後に重複起動の検査をすり抜け、同じジョブが2本並ぶ。試験用のステートマシンで、`sleep 600` だけを実行するコンテナを `TimeoutSeconds: 60` で起動して確かめた。

- 実行の結果は FAILED で、エラーは `States.Timeout` だった。`States.TaskFailed` 向けの Catch は通らなかった
- 打ち切ってすぐにタスクの停止が始まった。SIGTERM を無視するコンテナは約30秒後に SIGKILL され、1分弱でタスクが止まった。停止の理由（`stopCode`）には `UserInitiated` が入っていた
- `StopExecution` で止めたときも、ほぼ同じ時間で STOPPED になった

Catch を通らないので、タイムアウトは上の Choice に寄らず、実行の失敗としてそのままアラームに届く。

## ジョブへの入力の渡し方

- 動かすジョブの種類はステートマシンごとに固定の環境変数で渡し、処理の範囲はプログラム引数の `--key=value` で渡す。実行の入力に引数の配列を持たせ、定義の中で `ContainerOverrides[].Command` に渡す
- Web とバッチを同じイメージにしているなら、バッチのタスク定義で `entryPoint` を変える。`command` だけを指定すると、起動する JAR は Dockerfile の `ENTRYPOINT` のままで、`command` はそれに付け足す引数になる
- Spring Boot の `SpringApplication` は既定で、`--` で始まる引数を `Environment` のプロパティとして取り込み、設定ファイルより優先する。ステートマシンの入力を書き換えられる人は、`--spring.datasource.url=...` で接続先を変えられる。ジョブごとに受け付ける引数名を許可リストで持ち、それ以外があれば処理の前に終了コード 1 で終える（`SpringApplication#setAddCommandLineProperties(false)` で取り込み自体を止める手もある）

出典: [Externalized Configuration（Spring Boot リファレンス）](https://docs.spring.io/spring-boot/reference/features/external-config.html)の「Accessing Command Line Properties」（2026-11 時点）

## 定義を Terraform とアプリのどちらで持つか

ステートマシンの名前・ロール・ログの設定は Terraform で作り、定義の JSON はアプリのリポジトリで持って CD から `update-state-machine` で反映する形にすると、定義の変更をアプリの変更と同じ PR で出せる。Terraform 側は定義を `lifecycle` の `ignore_changes` に入れる。

環境ごとの値の差し込みには `envsubst` より短いスクリプトのほうが向く。知らないプレースホルダ、空の環境変数、差し込み忘れのどれかがあればその場で失敗させられる。`envsubst` は gettext の一部で、CI のイメージに必ずあるとは限らず、文字列の途中を置き換えるのか JSON の値ごと置き換えるのかも指定できない。

## 起動漏れを見つけたら、自動で起こし直すか知らせるだけにするか

| 案 | 起きること |
| --- | --- |
| 一定時間たっても始まらない行を、受付時と同じ入力で自動で起こし直す | 原因（設定・権限・依存先の障害）が直っていなければ、同じ場所でまた止まる。利用者の知らないところで、処理が進んだり止まったりを繰り返す |
| 見つけたら ERROR を出し、人の対応が要る終了コードで終える | 人が原因を直してから起こす。手で起動するための `start-execution` の入力をログに出しておけば、受付時と同じ入力で起こせる |

後者で受付時と同じ入力にしておけば、元の依頼が遅れて届いても、重複起動の検査が後の1本を止める。知らせるまでの最長時間は「起動を待つ時間 + 走査の間隔」で決まる。典型的な起動漏れは、権限の設定誤りで Secret を読めず、タスクが起動する前に落ちて行が待ちのまま残る形である。

定時のジョブを「仕事が生じたときだけアプリから起こし、残っている間はジョブが自分で次を起こす」形に変える案は、合図を出す側の改修、自分を起こし直す仕組み、待ち方と重複判定の作り直し、合図が消えたことに気づく仕組みが要り、減る仕組みより増える仕組みが多くなりやすい。定時の走査なら、合図が消えても次の回が DB の行から残りを見つける。
