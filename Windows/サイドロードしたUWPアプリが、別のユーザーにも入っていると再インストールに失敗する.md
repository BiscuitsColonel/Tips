# サイドロードした UWP アプリが、別のユーザーにも入っていると再インストールに失敗する

ストアを通さずに配った UWP アプリを、複数のユーザーで使う Windows PC で入れ直そうとして失敗したときの原因と対処。エラーの表示は元の記録に画像でしか残っておらず、エラーコードは分からない。

## 原因は、ほかのユーザーのプロファイルに残ったパッケージのフォルダだと見ている

UWP アプリはユーザーごとにインストールされる。いまログインしているユーザーでアンインストールしても、同じ PC のほかのユーザーにも入っていると、そのユーザーの分は消えずに残る。残ったのは次のフォルダで、パッケージファミリー名ごとにインストール時に作られる。

```text
C:\Users\<ユーザー名>\AppData\Local\Packages\<パッケージファミリー名>
```

`C:\Users` の下にユーザーが複数あるときに起き、このフォルダと競合して再インストールが失敗したと推定している。

## 全ユーザーから該当のフォルダを消してから入れ直す

対処として、`C:\Users` の下のすべてのユーザーについて上のフォルダを消してから、再インストールする手順にした。

消す前に、入れ直すアプリのパッケージファミリー名を確かめる。配布先ごとに分けたビルドで、ファミリー名が同じものと違うものが混ざっていたためだ。

## 補足: PowerShell で全ユーザーの分を外す方法

フォルダを手で消す代わりに、管理者の PowerShell で全ユーザーの分のパッケージを確かめて外せる。この事例では試していない。`Get-AppxPackage` と `Remove-AppxPackage` の `-AllUsers` は、どちらも管理者の権限が要る（[Get-AppxPackage](https://learn.microsoft.com/en-us/powershell/module/appx/get-appxpackage)、[Remove-AppxPackage](https://learn.microsoft.com/en-us/powershell/module/appx/remove-appxpackage)、2026-11-29 確認）。

```powershell
# 全ユーザーのうち、入っているものを確かめる
Get-AppxPackage -AllUsers -Name "<パッケージ名>"

# 全ユーザーの分を外す
Get-AppxPackage -AllUsers -Name "<パッケージ名>" | Remove-AppxPackage -AllUsers
```
