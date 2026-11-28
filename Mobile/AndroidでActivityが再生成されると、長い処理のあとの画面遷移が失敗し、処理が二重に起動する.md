# AndroidでActivityが再生成されると、長い処理のあとの画面遷移が失敗し、処理が二重に起動する

時間のかかる処理（通信など）をしてから次の画面へ進む Activity で、処理の途中に Activity が作り直されると、処理は成功しているのに次の画面へ進めなかった。同じ作りの Activity を洗い出して直したときの原因・直し方・再現のしかたをまとめる。

## 起きたこと

- 別スレッドで処理を走らせ、終わったら `registerForActivityResult` で作った launcher から次の Activity を起動する作りだった。処理中に Activity が作り直されると、Runnable は作り直す前の Activity とその launcher を参照したままで、起動に失敗した（`LifecycleOwner ... is attempting to register while current state is DESTROYED`）。利用者には処理が終わらないように見え、やり直すと同じ処理がもう一度走る
- 別の Activity では、作り直しのたびに `onCreate` が処理のタスクを起動し直し、先に走っているタスクと重なって「すでに実行中」のエラーになった

作り直しは、画面の回転、メモリ不足による破棄、言語の変更、マルチウィンドウの切り替えで起きる。処理が数秒で終わるときは出にくく、通信が遅いときや待ちが長いときに出やすい。

原因は寿命のずれだった。内部クラスの Runnable は外側の Activity を暗黙に参照していて、Runnable は処理が終わるまで生き、Activity は作り直しで入れ替わる。

## 直し方

公式の説明では、結果のコールバックは Activity が作られるたびに無条件で登録しなければならず、`registerForActivityResult` は Activity が作られる前に呼ぶ必要がある。また `launch()` から結果が返るまでの間にプロセスや Activity が破棄されうるので、結果の処理に要る状態は別に保存して戻す（[Get a result from an activity](https://developer.android.com/training/basics/intents/result)、2026-11-28 確認）。

これに沿って、次のように直した。

- launcher をメソッド内のローカル変数で作っていたのを、フィールドの宣言で `registerForActivityResult` するように変えた。登録が作り直しのたびに行われる
- 要求の内容、今どの画面を出しているか、処理の結果を `onSaveInstanceState` で保存し、`onCreate` の `savedInstanceState` から戻す
- `savedInstanceState != null` のとき（作り直しのとき）は、開始時のアニメーションや処理タスクの起動を飛ばす。初回だけ起動する
- 新しい要求で起動されたときは `savedInstanceState` が null になるので、前回のデータは使われない

採らなかった案と、その理由は次のとおり。

| 案 | 結果 |
| --- | --- |
| 変数を `final` にする | 再代入を防ぐだけで、旧インスタンスを参照し続ける問題は変わらない |
| `onDestroy` で処理をキャンセルする | やり直しの利かない処理が完了した直後に止めると、結果を取れなくなる |
| null チェックを外して毎回登録する | 同じ launcher が2回登録される |
| static の `AtomicReference` に最新の launcher を入れて、処理の終わりに取り出す | 動いた。ただし旧 Activity の参照が残らないか、複数のインスタンスが同時に生きる場合はどうなるかは検討していない |

launcher が取れないときに備えて、処理が成功していれば成功として完了させ、失敗なら異常として終わらせる分岐も入れた。

## 同じ作りを洗い出す

Activity を継承するクラスを抜き出し、次の4語で grep した。前の2つがあるのに後ろの2つが無いクラスが、同じ問題を持つ候補になる。

```sh
grep -rlE 'startActivityForResult|registerForActivityResult' app/src | while read f; do
  grep -qE 'onSaveInstanceState|savedInstanceState' "$f" || echo "$f"
done
```

候補は、すぐ直すもの（launcher をローカル変数で登録している、重要な処理で `savedInstanceState` を見ていない、`onDestroy` でキャンセルしている）、検討するもの（保存はしているが戻していない、フィールドだが毎回作り直している）、推奨にとどめるもの（非推奨の API）に分けて、上から順に見た。

## 再現のしかた

開発者向けオプションの「アクティビティを保持しない」を有効にして、処理の途中で別の画面へ移ってから戻る。画面から離れるたびに Activity が破棄されるので、まれにしか起きない作り直しを毎回起こせる。結合テストの手順書には、コードを変えずに作り直しを起こす手順として載せた。
