# ssm start-session が 403 Forbidden で失敗したら、権限より先に手元の時刻を疑う

AWS CLI と Session Manager プラグインで踏み台へ入ろうとして、権限不足に見えるエラーで失敗したときの原因と対処。

```text
An error occurred (403) when calling the StartSession operation: Server authentication failed: <UnauthorizedRequest><message>Forbidden.</message></UnauthorizedRequest>
```

原因は手元の PC の時刻のずれだった。OS の時刻を同期してから実行し直すと接続できた。IAM の権限不足に見えるメッセージだが、リクエストの署名の時刻の検証で弾かれていたと考えられる（推定）。同じエラーが出たら、ポリシーを調べる前に手元の時刻と時刻同期の状態を見ると早い。

## 本番と開発で端末の配色を変える

接続先を取り違えないよう、踏み台への接続コマンドを包んで、接続している間だけ端末の配色を変えていた。macOS の Terminal で配色を変える関数は [setup](../../Work/PC/setup.md) にある。Windows の PowerShell では引数付きの alias を作れないので、function にして `$PROFILE` に書く。背景色は `RawUI.BackgroundColor` に Black・DarkBlue・DarkRed などのコンソールの色名を入れて変える。

```powershell
if ((Get-ExecutionPolicy -Scope CurrentUser) -ne "RemoteSigned") { Set-ExecutionPolicy RemoteSigned -Scope CurrentUser -Force }
if (-not (Test-Path $PROFILE)) { New-Item $PROFILE -Type File -Force }
Add-Content $PROFILE 'function login_prod { (Get-Host).UI.RawUI.BackgroundColor = "DarkRed"; aws --profile <prod-profile> ssm start-session --target i-0123456789abcdef0; (Get-Host).UI.RawUI.BackgroundColor = "Black" }'
. $PROFILE
```

`$PROFILE` を読み込むには、実行ポリシーを RemoteSigned（CurrentUser のスコープ）にしておく必要がある。
