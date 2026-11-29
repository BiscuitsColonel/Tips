# Android Studio の「署名付き APK の作成」でデバッグ用の署名が付いた APK ができたので、渡す前に証明書を確かめる

Android Studio の「Generate Signed APK」で、指定したリリース用の鍵ではなく、デバッグ用の鍵で署名された APK ができたことがある。リリース用の APK を配布先へ渡す前に、どの証明書で署名されているかを確かめる手順を残す。

## 起きたこと

リリース用の鍵ストアを指定して署名付き APK を作ったのに、できた APK にはデバッグ用の証明書が付いていた。ビルドは成功し、ファイル名もいつもどおりなので、見た目では区別がつかない。

再現の手順は特定できていない。直前に同じビルドバリアントでデバッグ用の APK を作り、続けて署名付き APK を作ったときに起きた可能性がある。

## 確かめ方

署名した証明書の所有者を表示し、デバッグ用の証明書でないことを見る。デバッグ用の証明書なら、所有者が `C=US, O=Android, CN=Android Debug` になる。リリース用なら、鍵を作ったときに指定した組織名などが出る。

当時は JDK の keytool で確かめた。

```sh
keytool -printcert -jarfile app-release.apk
```

Android SDK Build Tools の apksigner でも、署名の検証と一緒に証明書を表示できる。`--print-certs` は、APK の署名証明書の情報を表示するオプションである（出典: [apksigner](https://developer.android.com/tools/apksigner)、2026-11 確認）。

```sh
apksigner verify --print-certs app-release.apk
```

本番用とテスト用の派生版（パッケージ名の違う版）を別の鍵で署名している場合は、証明書と一緒にパッケージ名も確かめた。Android SDK Build Tools の aapt で、APK に入っているパッケージ名を表示できる。Windows のコマンドプロンプトでは次のように絞り込んだ。

```bat
aapt.exe l -a app-release.apk | find "A: package"
```

本番用の APK は本番用の鍵の証明書と本番のパッケージ名、テスト用の APK はテスト用の鍵の証明書とテスト用のパッケージ名、という組み合わせになっていることを、APK ごとに見る。

## 渡す前の確認

リリース用の APK を配布先やストアへ渡す前に、毎回、証明書の所有者を確かめる。ビルドが成功したことは、意図した鍵で署名されたことの確認にならない。
