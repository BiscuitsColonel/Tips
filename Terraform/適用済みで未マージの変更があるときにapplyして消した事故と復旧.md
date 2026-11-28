# 適用済みで未マージの変更があるときに apply して消した事故と復旧

複数の PR を開発環境へ先に apply してからマージする運用で、`-target` が外れた apply が、別の PR で作ったリソースを消した事故と、その復旧の記録。似た事故がほかにも何度か起きたので、防ぎ方もまとめる。

（AWS プロバイダ 6 系で確認）

## 起きたこと

複数行のコマンドを端末に貼り付けたら、`-target` の行が抜け、`terraform apply -auto-approve` が対象を絞らずに走った。作業ツリーは「main + 新しい PR」で、開発環境へ apply 済みだが未マージだった別の PR の変更を含んでいなかった。Terraform は、その PR で作ったリソースを「定義に無い」として消した。

| 消えたもの | 影響 |
| --- | --- |
| Secrets Manager の Secret 2つ（削除予約になり state からも消えた） | 削除の猶予期間なので値は残っていた |
| タスクの実行ロールのポリシーから Secret の ARN | 新しく起動するタスクが Secret を読めず起動しない（動いているタスクは動き続けた） |
| CodeBuild の環境変数 4 つ | デプロイのスクリプトが止まる |

## 復旧の手順

1. `aws secretsmanager restore-secret` で2つの Secret を戻した。`AWSCURRENT` の版は本物のパスワードを指したままだったので、値は変えなかった（Terraform が作った版はプレースホルダの値で、`ignore_changes` で守っていた）
2. 未マージの PR をすべて含む作業ツリーを作り、Secret とその版を `import {}` ブロックで state に戻した。CLI の `terraform import` は、別の `for_each` のキーを参照する箇所で失敗した
3. ロールのポリシー・CodeBuild・Secret に `-target` を付けた plan をファイルに保存した（import 4・追加 0・変更 4・削除 0）
4. 保存した plan ファイルをそのまま apply し、同じ `-target` の plan が `No changes` になることを確かめた

Secret の版を import するときは、state が持っていた版 ID が `AWSCURRENT` と違うことがあった（誰かが手で新しい版を書いていた）。import には `AWSCURRENT` の版 ID を使う。

## 同じ種類の事故

- **共有モジュールの監視を入れ替える plan に、別の未マージの PR のリソース（NACL など）の削除が混ざった。** `-target` で避け、PR は apply した順にマージした
- **main に未適用の無関係な変更があるときは、新しいリソースだけを `-target` で apply した**
- **canary を止める PR のマージ前に main から apply すると、`start_canary` が true に戻り、canary が動き出した**
- **CodeBuild の `environment_variable` の先頭に2つ足すと、既存の変数の名前が変わるように見える差分**（`~ name = "A" -> "B"`）が出た。配列の位置がずれただけで、plan は「変更 2・削除 0」だった。適用後に `aws codebuild batch-get-projects` で実物を確かめた。同じ apply に、前の未適用の PR の差分（`report_build_status true -> false`）も混ざっていた。plan は全体を読む

## 防ぎ方

- インフラの PR は、apply した日のうちにマージする。main と実環境のずれを残さない
- 手で流す apply は、1行のコマンドかスクリプトにする。複数行を端末に貼らない
- plan をファイルに保存し、その plan ファイルを apply する。`-auto-approve` で直接 apply しない
- apply の後は、同じ範囲で plan を取り直し、`No changes`（`-detailed-exitcode` が 0）を確かめる

## 参考

- [Import existing resources（import block）](https://developer.hashicorp.com/terraform/language/import)
