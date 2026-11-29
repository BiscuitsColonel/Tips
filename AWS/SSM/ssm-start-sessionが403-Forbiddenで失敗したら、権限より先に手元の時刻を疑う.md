# ssm start-session が 403 Forbidden で失敗したら、権限より先に手元の時刻を疑う

AWS CLI と Session Manager プラグインで踏み台へ入ろうとして、権限不足に見えるエラーで失敗したときの原因と対処。

```text
An error occurred (403) when calling the StartSession operation: Server authentication failed: <UnauthorizedRequest><message>Forbidden.</message></UnauthorizedRequest>
```

原因は手元の PC の時刻のずれだった。OS の時刻を同期してから実行し直すと接続できた。IAM の権限不足に見えるメッセージだが、リクエストの署名の時刻の検証で弾かれていたと考えられる（推定）。同じエラーが出たら、ポリシーを調べる前に手元の時刻と時刻同期の状態を見ると早い。
