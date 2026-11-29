# Flutter ではないネイティブ iOS アプリを Codemagic の codemagic.yaml でビルドするとき、署名で詰まった 2 点

Codemagic は Flutter のプロジェクトなら Workflow Editor で設定できるが、ネイティブの iOS プロジェクトはリポジトリ直下の `codemagic.yaml` で書く。Xcode 14.2、CocoaPods 1.11.3 を指定して動いた構成での、署名で詰まった点の記録。

## 詰まった点

- `ios_signing` で証明書とプロファイルを指定しただけでは、xcodebuild がプロファイルを認識しなかった。アーカイブの前に `xcode-project use-profiles` を実行し、Xcode プロジェクトの署名設定を取り込んだプロファイルに書き換える必要があった
- 自前で `xcodebuild -exportArchive` するとき、`ExportOptions.plist` の `provisioningProfiles` は「バンドル ID → プロファイルの UUID」で書く。プロファイル名では通らなかった。手動署名なら `signingStyle` を `manual` にし、`method` は配布の種別（例: `development`）に合わせる

```xml
<key>provisioningProfiles</key>
<dict>
  <key>com.example.app</key>
  <string>xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx</string>
</dict>
<key>signingStyle</key>
<string>manual</string>
```
