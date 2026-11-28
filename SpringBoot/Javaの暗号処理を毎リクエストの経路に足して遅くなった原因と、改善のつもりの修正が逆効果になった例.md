# Javaの暗号処理を毎リクエストの経路に足して遅くなった原因と、改善のつもりの修正が逆効果になった例

マルチスレッドで動く Java 8 のサーバーに、保存前の項目を AES-GCM で暗号化する処理を足したところ、負荷試験で応答時間が延びた。プロファイラ（CPU とアロケーション）とコミット履歴で原因を切り分けたときに分かった、JCE まわりの書き方の落とし穴と、劣化の見え方の型をまとめる。

前提: Java 8。固定長のスレッドプールで、1リクエストを1スレッドが処理する。負荷試験のスレッド数は、本番のプールより少なかった。

## 遅くした書き方

| 書き方 | 何が起きたか | 直し方 |
| --- | --- | --- |
| 暗号化のたびに `Cipher.getInstance("AES/GCM/NoPadding")` を呼ぶ | 毎回プロバイダの検索とインスタンス生成が走る | `ThreadLocal<Cipher>` でスレッドごとに持ち、呼ぶたびに新しい IV で `init` し直す |
| 暗号化のたびに `new SecretKeySpec(...)` を作る | 変わらない鍵のオブジェクトを毎回作る | 一度作ってフィールドに持つ（`SecretKeySpec` は不変） |
| 暗号オブジェクトを返すファクトリのメソッド全体が `synchronized` | 初期化済みでキャッシュを返すだけの呼び出しでも、全スレッドがクラスのロックを待つ | `volatile` のフィールドとダブルチェックロッキングにする |
| IV を作る `SecureRandom` を `static final` の1インスタンスにして全スレッドで共有 | `nextBytes` の排他で順番待ちになる。ロック待ちは CPU 時間に出ないので、CPU プロファイラには現れず、応答時間だけが延びる | `ThreadLocal<SecureRandom>` にする |
| 暗号文を16進文字列にする処理が、`StringBuffer` に1バイトずつ足す実装 | `char[]` と `String` を大量に作り、Young GC が増える | 長さ `n*2` の `char[]` に直接書いて `new String` する |
| `log.debug(dump(data))` のように、ログの引数でダンプとマスクを組み立てる | ログレベルが DEBUG でなくても、引数は呼び出し前に評価される。CPU プロファイルの上位2位がこれだった | `if (log.isDebugEnabled())` で囲む |

`Cipher` はスレッドセーフではないので、スレッドごとに持つ。

```java
private final ThreadLocal<Cipher> cipher = ThreadLocal.withInitial(() -> {
    try {
        return Cipher.getInstance("AES/GCM/NoPadding");
    } catch (GeneralSecurityException e) {
        throw new IllegalStateException(e);
    }
});
private static final ThreadLocal<SecureRandom> RANDOM = ThreadLocal.withInitial(SecureRandom::new);

byte[] encrypt(byte[] plain) throws GeneralSecurityException {
    byte[] iv = new byte[12];
    RANDOM.get().nextBytes(iv);
    Cipher c = cipher.get();
    c.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(128, iv)); // key は一度だけ作った SecretKeySpec
    byte[] body = c.doFinal(plain);
    byte[] out = new byte[iv.length + body.length];
    System.arraycopy(iv, 0, out, 0, iv.length);
    System.arraycopy(body, 0, out, iv.length, body.length);
    return out;
}
```

## 改善のつもりのコミットが2回逆効果になった

1. 最初の実装は、IV を作るたびに `new SecureRandom()` していた。「初期化コストを無くす」として `static final` の1インスタンスに変えたところ、最初の100件の平均応答時間が約1.35倍になった。応答時間の閾値を超える最初の1件は、変更前は開始から約5分後だったのが、変更後は約30秒後に出た。ログでは、同じリクエスト内の2回の暗号化の間に約300msのロック待ちが入っていた
2. 毎回 DB から鍵を引いてオブジェクトを作っていたのを、「初回だけ作ってキャッシュする」ためにファクトリをメソッドごと `synchronized` にした。初期化が済んだあとも、全スレッドがロックを取り合う形になった

どちらも、1回の呼び出しのコストは確かに下がる。並行して呼ばれたときの排他を見ていなかった。オブジェクトをスレッド間で共有する改修は、スレッド数を本番に近づけた負荷で前後を比べてから入れる。排他による待ちはスレッド数に比例して増えるので、試験のスレッド数が本番より少ないと、影響を小さく見積もってしまう。

`SecureRandom` の排他は版で扱いが違う。Java 9 以降は「`SecureRandom` のオブジェクトは複数のスレッドから同時に使ってよい」と明記され、プロバイダが `ThreadSafe` 属性を宣言していない場合は、`SecureRandom` 側が SPI の呼び出しを同期する（[SecureRandom（Java SE 21）](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/security/SecureRandom.html)、2026-11-28 確認）。どの版でも、1インスタンスを数百スレッドで共有するなら、待ちが出ないかを実測で確かめる。

`ThreadLocal<SecureRandom>` にすると、各スレッドで最初に使うときに `new SecureRandom()` がシードを取る。エントロピーの少ないコンテナでここが止まらないかは、JVM の乱数源の設定と合わせて確かめてから入れる。止まるとしても各スレッドの初回だけで、毎回ではない。

## 劣化の見え方には4つの型があった

「今回の変更で遅くなった」と「元から遅かった」を分けるために、変更前、自分たちの変更の後、別の改修が入った後の3時点で同じ試験を流し、その間のコミットを並べた。プロファイラの上位に出たものは、次の4つに分かれた。

| 型 | 中身 | 例 |
| --- | --- | --- |
| 呼び出し回数が増えた | 既存の非効率な実装を、毎リクエスト必ず通る経路から呼ぶようになった | 16進変換。前は一部の処理だけが使っていた |
| 計測して初めて見えた | 元から毎回コストが掛かっていたが、負荷試験とプロファイラで初めて上位に出た。変更前の基準値にすでに含まれていて、前後差の原因ではない | ガードの無いデバッグログ |
| 隣が重くなって目に入った | 同じ呼び出し元のメソッドが重くなり、その中にある既存のコストも一緒に上位に出た。呼び出し回数は変わっていない | 変わらない鍵なのに毎回鍵オブジェクトと `Cipher` を作る、別の既存の処理 |
| 主因を消すと次に出る | 主因より小さいため、今は上位に出ていない既存の処理 | 外部への HTTP 接続、正規表現と `DecimalFormat` を毎回作る処理 |

「計測して初めて見えた」型は、直しても変更前との差は縮まらないが、応答時間そのものは下がる。直す手間が小さく効果が大きかったので、前後差の原因より先に直す候補にした。

経路が2つあり、片方だけ大きく遅くなっていた件は、3時点の比較で絞り込めた。自分たちの変更の後は2経路とも同じ程度で、別の改修の後に片方だけ悪化していた。その間のコミットを見ると、別の改修が片方の経路に足した処理が、上の表の2つ目と同じ「ガードの無いデバッグログ」だった。
