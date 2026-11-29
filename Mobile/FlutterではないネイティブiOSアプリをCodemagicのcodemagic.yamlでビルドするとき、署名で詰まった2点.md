# Flutter ではないネイティブ iOS アプリを Codemagic の codemagic.yaml でビルドするとき、署名で詰まった 2 点

Codemagic は Flutter のプロジェクトなら Workflow Editor で設定できるが、ネイティブの iOS プロジェクトはリポジトリ直下の `codemagic.yaml` で書く。動いた構成（Xcode 14.2、CocoaPods 1.11.3 を指定）と、署名で詰まった点の記録。

## 動いた構成

```yaml
workflows:
  ios-build:
    environment:
      xcode: 14.2
      cocoapods: 1.11.3
      vars:
        SCHEME: <scheme>
        ARCHIVE_PATH: ./build/App.xcarchive
        EXPORT_OPTION_PATH: ./build/<configuration>/ExportOptions.plist
        CONFIGURATION: <configuration>
      ios_signing:
        provisioning_profiles:
          - <profile-reference>
        certificates:
          - <certificate-reference>
    triggering:
      events:
        - push
      branch_patterns:
        - pattern: <branch-regex>
          include: true
          source: true
      cancel_previous_builds: true
    scripts:
      - name: Install dependencies
        script: pod install
      - name: Set up code signing settings on Xcode project
        script: xcode-project use-profiles
      - name: Build Archive
        script: |
          xcodebuild -workspace "App.xcworkspace" -scheme $SCHEME -destination "generic/platform=iOS" -configuration $CONFIGURATION archive -archivePath $ARCHIVE_PATH
      - name: Build IPA
        script: |
          xcodebuild -exportArchive -archivePath $ARCHIVE_PATH -exportPath "./build" -exportOptionsPlist $EXPORT_OPTION_PATH
    publishing:
      app_store_connect:
        api_key: $APP_STORE_CONNECT_PRIVATE_KEY
        key_id: $APP_STORE_CONNECT_KEY_IDENTIFIER
        issuer_id: $APP_STORE_CONNECT_ISSUER_ID
        submit_to_testflight: false
```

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

## そのほか

- ブランチのトリガーを使うには、Codemagic の Webhook タブで GitHub の Webhook を設定しておく
- App Store Connect の API キーなどの秘密の値は Environment Variables に暗号化して登録し、yaml からは変数で参照する
