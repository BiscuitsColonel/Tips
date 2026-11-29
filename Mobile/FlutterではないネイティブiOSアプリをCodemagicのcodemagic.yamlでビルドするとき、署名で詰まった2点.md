# Flutter ではないネイティブ iOS アプリを Codemagic の codemagic.yaml でビルドするとき、署名で詰まった 2 点

Codemagic は Flutter のプロジェクトなら Workflow Editor で設定できるが、ネイティブの iOS プロジェクトはリポジトリ直下の `codemagic.yaml` で書く。Xcode 14.2、CocoaPods 1.11.3 を指定して動いた構成での、署名で詰まった点の記録。

## 詰まった点

- `ios_signing` で証明書とプロファイルを指定しただけでは、xcodebuild がプロファイルを認識しなかった。アーカイブの前に `xcode-project use-profiles` を実行し、Xcode プロジェクトの署名設定を取り込んだプロファイルに書き換える必要があった
- 自前で `xcodebuild -exportArchive` するとき、`ExportOptions.plist` の `provisioningProfiles` には、バンドル ID ごとにプロファイルの名前か UUID を書く（`xcodebuild -help` の説明で、どちらも認められている。写しは [xcodebuild -help の出力](https://gist.github.com/DanBodnar/020e7a10bc286dc3e5946e7ccc20dd7b)、2026-11-29 確認）。名前を書くときは、プロファイルを開いたときの `Name` の値と完全に一致させる（Codemagic の参照名やファイル名ではない）。UUID はプロファイルを作り直すたびに変わる。手動署名なら `signingStyle` を `manual` にし、`method` は配布の種別（例: `development`）に合わせる

```xml
<key>provisioningProfiles</key>
<dict>
  <key>com.example.app</key>
  <string>xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx</string>
</dict>
<key>signingStyle</key>
<string>manual</string>
```

## 証明書とプロファイルを更新するときは、同じ参照名で登録し直す

Codemagic のチームの Code signing identities に、更新した証明書（`.p12`）とプロビジョニングプロファイルを登録し直すとき、前と同じ Reference name を使うと、`codemagic.yaml` の `ios_signing` を書き換えずに済む。新しい名前で登録したなら、`certificates` と `provisioning_profiles` の名前を直す。用途ごと・本番とテストごとにプロファイルが分かれていると、どの名前を直すかを取り違えやすいので、参照名に用途と受け取った年を入れた。

社内配布（`method` が `enterprise`）のビルドでは、`ExportOptions.plist` の `provisioningProfiles` に、プロファイルの UUID ではなく名前（プロファイルを開いたときの `Name` の値）を書いて通っていた。
