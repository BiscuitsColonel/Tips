# SNS のメール型の購読は、通知を表示した画面の unsubscribe リンクを押されるだけで止まる

SNS トピックをメールで購読し、そのメールをインシデント管理サービスで受けていると、誰かがリンクを押すだけで通知の経路が止まる。気づき方と戻し方の記録。

## 起きること

SNS のメール通知の本文末尾には「If you wish to stop receiving notifications from this topic, please click or visit the link below to unsubscribe」と、購読解除の URL が付く。インシデント管理サービスがこの本文をそのまま履歴に表示していると、閲覧した誰かがリンクを押しただけで購読が解除され、そのトピックからの通知が届かなくなる。

## 気づき方と戻し方

解除されると、SNS から「AWS Notification - Unsubscribe Confirmation」という通知が届く。運用ではこれを別の経路で拾うようにしていた。通知の画面にある Resubscribe から購読し直し、SNS コンソールの購読の一覧でステータスが「確認済み」に戻ったことを確かめて復旧とする。

## 予防

購読を確認するときに `ConfirmSubscription` の `AuthenticateOnUnsubscribe` を true にしておくと、認証なしでは購読を解除できなくなる（出典: [Use ConfirmSubscription with an AWS SDK or CLI](https://docs.aws.amazon.com/sns/latest/dg/example_sns_ConfirmSubscription_section.html)、確認日 2026-11-29）。
