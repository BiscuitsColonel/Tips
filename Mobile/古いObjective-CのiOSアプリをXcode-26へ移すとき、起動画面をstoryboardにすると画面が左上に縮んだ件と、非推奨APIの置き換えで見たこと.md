# 古い Objective-C の iOS アプリを Xcode 26 へ移すとき、起動画面を storyboard にすると画面が左上に縮んだ件と、非推奨 API の置き換えで見たこと

固定サイズのレイアウトで作られた古い Objective-C の iOS アプリ（最低 iOS 12、iPhone と iPad の両対応）を Xcode 26 でビルドできるようにしたときに、起動画面の移行で踏んだ表示の不具合と、非推奨 API を置き換えるときに挙動を変えないよう確かめたことを残す（2026-11 時点）。

## 起動画面を LaunchImage から storyboard に替えたら、全画面が左上に縮んだ

非推奨の LaunchImage（アセットカタログの PNG）をやめ、`UILaunchStoryboardName` と `LaunchScreen.storyboard` に替えたところ、iOS 12〜26 のすべてで、アプリの画面が実際の画面の 8〜9 割の大きさで左上に表示され、残りが黒くなった。storyboard を設計した機種（393×852 pt）だけが正しく表示され、小さい機種でははみ出した。

画面の部品は `flexibleMaxX`・`flexibleMaxY` の固定サイズ（375×812）で組まれていた。試した案と結果は次のとおり。

| 案 | 結果 |
| --- | --- |
| `UILaunchStoryboardName` は残し、storyboard ファイルだけをプロジェクトから外す | 直らない。キーがあるだけで挙動が変わる |
| storyboard を汎用のフレーム（390×844）で作り直す | 直らない。device の指定は関係なかった |
| AppDelegate で `window.frame` を画面の大きさに合わせる | 効果なし |
| `UILaunchStoryboardName` を消す（起動画面の宣言が無い状態） | 上下に黒帯が出る（古いアプリとして扱われる） |
| `UILaunchScreen`（辞書の形式）だけにする | iOS 12・13 は非対応。iOS 26 でも正しく表示されなかった |
| LaunchImage に戻す | 全版で直った |

非推奨のまま LaunchImage に戻した。Xcode の警告は出るが、App Store の審査は通った。「`UILaunchStoryboardName` があると、storyboard のフレームの値で画面の座標空間が決まる」という見立てはあるが、Apple の文書で裏付けたものではない。LaunchImage のときも画面の部品は 375×812 の固定のままで、余白がアプリの背景色で目立たなかっただけだった。根本の対処は、最低 iOS を 14 以上にして `UILaunchScreen` を使うことと、レイアウトを Auto Layout に移すことで、別の作業にした。

## 非推奨 API の置き換えで、挙動が変わらないかを確かめた点

### NSKeyedArchiver の失敗で、UserDefaults のキーが消える

`archivedDataWithRootObject:` を `archivedDataWithRootObject:requiringSecureCoding:error:` に、`unarchiveObjectWithData:` を `unarchivedObjectOfClass:fromData:error:` に置き換えた。モデルクラスの `NSCoding` の実装を変えずに済むよう、`requiringSecureCoding:NO` にした。

置き換えの前に、呼び出し箇所ごとに「結果が nil だったら何が起きるか」を表にした。保存の側では、アーカイブの結果が nil のまま `[userDefaults setObject:nil forKey:]` に渡ると、キーそのものが消え、次に読んだときに nil が返ってデータが失われる箇所が多かった。読み込みの側では、nil の配列の先頭に即座にアクセスして落ちる箇所があった。新しい API はエラーを返すので、全箇所でエラーをログに出すようにした。

### 使われていない古い分岐は、消さずに印を付けた

`if (version >= 8.0f)` で新しい API を使い、`else` に古い `UIActionSheet` を残している箇所があった。最低 iOS が 12 なので `else` は実行されないが、非推奨 API が残っているのでビルドで警告が出る。経緯を残すために消さず、実行されないことをコメントに書き、クラス宣言の `UIActionSheetDelegate` だけを外した。`UIActionSheetDelegate` は非公式のプロトコルなので、宣言を外してもデリゲートのメソッドは残せる。

### 引数が無視されているのに、廃止 API で値を作っていた

画面の向きを渡す自前の部品が、iOS 7.1 より新しい OS では引数の値を使わず固定値を返していたのに、呼び出し側は廃止された `statusBarOrientation` で値を作って渡していた。PCH にヘルパーを置いて、呼び出し側をまとめて置き換えた。

```objc
static inline UIInterfaceOrientation CurrentInterfaceOrientation(UIView *view) {
    if (@available(iOS 13.0, *)) {
        return view.window.windowScene.interfaceOrientation;
    }
    return [[UIApplication sharedApplication] statusBarOrientation];
}
```

### 旧 API と同じ動作かは、引数ごとに確かめる

`CFURLCreateStringByReplacingPercentEscapesUsingEncoding` は、第 3 引数が `CFSTR("")`（すべてデコード）で UTF-8 なら `stringByRemovingPercentEncoding` と同じ動作になるので置き換えた。

`getBytes:` は書き込む長さを指定しない古い形だったので、スタックの配列に `getBytes:length:sizeof(buff)` で上限を付けた。

### 外部アプリを開くとき、canOpenURL で確かめるのをやめた

他のアプリを URL スキームで開く前に `canOpenURL:` で確かめていると、開く先のスキームを Info.plist の `LSApplicationQueriesSchemes` に書いておく必要があり、呼び出す先が増えるたびに plist を直すことになる（書ける数の上限は 50 とされている）。`openURL:options:completionHandler:` を直接呼び、completionHandler の成否で開けなかった場合を扱うようにして、plist に書かずに済むようにした。

URL を受け取る側では、古い `application:openURL:sourceApplication:annotation:` と新しい `application:openURL:options:` の両方を実装していても、iOS 9 以降で呼ばれるのは新しいほうだけだった。最低 iOS が 12 なので、古いほうは呼ばれない。

### どこまで置き換えるかの決め方

非推奨 API の件数は、ソースを grep で数えたものとビルドの警告の一覧を突き合わせて数えた。`-Wdeprecated-implementations`（非推奨のメソッドを自分で実装している箇所の警告）は既定で無効なので、grep で見つけても警告には出ない。置き換えずに先送りにするものは、同じ作りの別のアプリが置き換えずに審査を通り、運用できている実績を根拠に決めた。

### Xcode 26 で storyboard を保存すると変わる値

storyboard を Xcode 26 で開いて保存すると、`toolsVersion`、プロトタイプセルの y 座標、iPad の分割画面の幅が自動で書き換わり、差分に出る。どれも実行時の表示には影響しないので、差分のレビューではこれらを除いて見た。
