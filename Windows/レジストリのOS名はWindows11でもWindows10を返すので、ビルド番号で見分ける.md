# レジストリの OS 名は Windows 11 でも「Windows 10」を返すので、ビルド番号で見分ける

Windows のアプリからログを送るときに OS 名を付けたら、Windows 11 の PC でも「Windows 10」と記録されていた。見分け方の記録。

レジストリ（`HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion` の `ProductName` など）から OS 名を取ると、Windows 11 でも「Windows 10」が返る。ビルド番号が 22000 以上なら Windows 11、22000 未満なら Windows 10 と判定する。

```csharp
var build = int.Parse((string)Microsoft.Win32.Registry.GetValue(
    @"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "CurrentBuildNumber", "0"));
var os = build >= 22000 ? "Windows 11" : "Windows 10";
```

ログには OS 名とは別に、ビルド番号のフィールドも持たせておく。あとから判定の誤りに気づいても、ビルド番号から引き直せる。

全アプリ・全環境のログを 1 つのログ基盤に集めるなら、service・env・プラットフォーム・アプリの種別・アプリの版を必ず項目として付けて送り、見るときはそれで絞る前提にした。
