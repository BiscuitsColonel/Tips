# Cost Optimization Hub と Compute Optimizer を組織全体で Terraform から有効にするときに選んだ設定と、IAM 変更の監視が鳴る点

AWS Organizations の管理アカウントから、配下の全アカウントに Cost Optimization Hub と Compute Optimizer を Terraform で有効にした。無料の範囲に収めつつ「割り引き後の実額でどこに削れる余地があるか」を見るために選んだ設定と、適用で起きたことを残す。

## 選んだ設定

| リソース | 設定 | 理由 |
| --- | --- | --- |
| `aws_costoptimizationhub_enrollment_status` | メンバーアカウントも含める | 管理アカウントだけにすると、各アカウントの推奨が出ない |
| `aws_costoptimizationhub_preferences` | 見積もりは割り引き後（`AfterDiscounts`）、メンバーの割引も表示 | RI・Savings Plans を買っているので、割り引き前の額では削減効果を過大に見積もる。既定は割り引き前 |
| `aws_computeoptimizer_enrollment_status` | 組織の全アカウントでオプトイン | 同上 |
| `aws_computeoptimizer_recommendation_preferences`（EC2・RDS） | 振り返り期間 32 日、割り引き後、スコープは組織、拡張メトリクスは無効 | 無料で選べる最長の期間にした。93 日は拡張インフラメトリクス（有料）が要るので使わない |

振り返り期間は 14 日（既定）・32 日・93 日（有料、拡張インフラメトリクスが要る）から選べる（[Lookback period](https://docs.aws.amazon.com/help-panel/compute-optimizer/latest/console/rightsizing-lookback.html)、2026-11-29 確認）。拡張インフラメトリクスは画面から有効にするダイアログが出ることがあるので、Terraform 側で無効に固定し、手順書にも「有効にしない」と書いた。

## 適用で起きたこと

- 有効にすると、全アカウントにサービスリンクロール（`AWSServiceRoleForCostOptimizationHub`・`AWSServiceRoleForComputeOptimizer`）が作られる。IAM の変更を検知するアラームを置いているアカウントでは、これで 1 回鳴る。対象のアカウントすべてで、適用の間だけオンコールの通知を止めた
- メンバーアカウントへの反映は非同期で、初回の apply で `ResourceNotFoundException` が出ることがある。数分おいてもう一度 apply すると収まった
- 監査系のリソースと同じ state に置いていたので、`-target` で対象の 4 リソースに絞って plan し、`destroy` が 1 件でも出たら止める手順にした
- 推奨が出るのは 24〜48 時間後。適用した日に画面が空でも失敗ではない

切り戻しも Terraform で行う。コンソールで無効化・オプトアウトすると state とずれる。
