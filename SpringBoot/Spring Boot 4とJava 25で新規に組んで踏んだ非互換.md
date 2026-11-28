# Spring Boot 4 と Java 25 で新規にバックエンドを組んで踏んだ非互換

Spring Boot 4・Java 25・Gradle マルチモジュールでバックエンドを新しく組んだときに踏んだものの記録。ビルドも起動も通るのに中身が動かない、という形のものが多かった。（Spring Boot 4 系 / Spring Framework 7 系 / Spring Modulith 2.x / Flyway 12 系 / Gradle 9 系 / Amazon Corretto 25 で確認）

## 版の選び方

着手した時点で 3.5 系は保守のラインに移っていた。新規開発には移行するコードが無いので、上げるなら最初が一番安い。リリース直後から移行の課題を抱えないよう 4.x にした。Spring Modulith は Boot のメジャー版に従うので、Boot 4 を選んだ時点で 2.x に決まる。

Java は「採用する時点で EOL が一番遠い LTS」を基準にし、21 ではなく 25 にした。Java 25 には Gradle 9 が要る（Gradle 8 系が対応する Java は 24 まで）。

## ビルドも起動も通るのに動かないもの

### Flyway のライブラリだけを足すと、マイグレーションが一度も実行されない

Boot 4 で auto-configuration が技術ごとのモジュールに分かれた。`org.flywaydb:flyway-core` を直接書いても Flyway の自動設定が classpath に入らない。アプリは正常に起動し、マイグレーションだけが実行されない。起動に失敗しないので、デプロイのパイプラインでも異常に気づけない。`spring-boot-starter-flyway` を使う。

同じ分割は他の技術にもあるので、Boot 4 ではライブラリ本体を直接書くのをやめ、starter を通すのを基本にした。

出典: [Modularizing Spring Boot](https://spring.io/blog/2025/10/28/modularizing-spring-boot/)（Flyway に starter が要ること、`spring-boot-starter-web` が `spring-boot-starter-webmvc` に改名されたこと）

### 改名された starter は、旧名のままだと版を解決できない

`spring-boot-starter-web` は `spring-boot-starter-webmvc` に、`spring-boot-starter-aop` は `spring-boot-starter-aspectj` に改名された。旧名は BOM の管理から外れていて、版を書かないと依存の解決に失敗する。aop の改名は手元のビルドで確かめたもので、上の記事には例として載っていない。

### BOM の import は configuration ごとに要る

BOM は Spring の依存管理プラグインを使わず、Gradle の `platform(...)` で `spring-boot-dependencies` を読み込んだ。この形で、依存の解決が2か所で失敗した。

- BOM を `implementation` に入れても、注釈プロセッサ用（`annotationProcessor`）や開発時だけの configuration（`developmentOnly`）には効かない。Lombok と devtools の版が決まらなかった
- ライブラリのモジュール（`java-library`）で `api platform(...)` として公開した BOM は、Spring Boot プラグインを当てた実行モジュールの依存解決には使われなかった

どちらも、使う側の configuration ごとに BOM を書いて直した。

```groovy
dependencies {
    def bom = platform("org.springframework.boot:spring-boot-dependencies:${springBootVersion}")
    implementation bom
    annotationProcessor bom
    developmentOnly bom
    testImplementation bom

    implementation project(':shared')
    implementation 'org.springframework.boot:spring-boot-starter-webmvc'
    implementation 'org.springframework.boot:spring-boot-starter-flyway'
}
```

### JSON の小数が整数の項目で切り捨てられて通る

API の日付・数値の項目を `Long`・`Integer` で受けていたところ、`1000.9` が `1000`、`15.5` が `15` として通っていた。Jackson の `DeserializationFeature.ACCEPT_FLOAT_AS_INT` は既定で有効で、有効なら切り捨て、無効なら例外になる。Jackson 3 でも既定は有効である。小数を断りたい項目は、文字列で受けて自分で検査するか、この機能を無効にする。

出典: [jackson-databind 3.x の DeserializationFeature](https://github.com/FasterXML/jackson-databind/blob/3.x/src/main/java/tools/jackson/databind/DeserializationFeature.java)

## Java 25 で ScopedValue が正式版になったときに踏んだこと

テナントの情報をスレッドに持たせるのに、`ThreadLocal` ではなく `ScopedValue` を使っていた。Virtual Threads での pinning とメモリリークを避けるためである。Java 21 ではプレビュー API だった。

### プレビュー版のクラスは、依存する側のモジュールにも `--enable-preview` を求める

プレビュー API を使ったクラスだけがプレビュー版のクラスファイル（`65.65535`）になり、実行時に `--enable-preview` が無いとロードできない。共通ライブラリのモジュールの1クラスがこうなっていたため、それに依存するバッチのモジュールが起動時に `UnsupportedClassVersionError` で落ちた。

この失敗はテストでは再現しなかった。バッチのテストはそのクラスを通らない組み立てで DB に触れていて、本番の構成でだけ最初の DB アクセスでクラスがロードされた。テストが全部通っても `bootRun` では落ちた。プレビュー API を使うなら、実行モジュールのすべてと、コンテナの起動コマンドに同じフラグが要る。

### 正式版で API の形が変わった

`--enable-preview` を外せば済むと見ていたが、呼び出し側を書き換える必要があった。

| プレビュー版 | 正式版（Java 25） |
| --- | --- |
| `ScopedValue.runWhere(key, value, op)` | `ScopedValue.where(key, value).run(op)` |
| `ScopedValue.getWhere(key, value, supplier)` | `ScopedValue.where(key, value).call(op)` |
| `KEY.orElse(null)` が通る | `null` を渡すと `NullPointerException` |

`Carrier.get(key)` は束縛済みの値をキーで取り出すメソッドで、処理を実行しない。コンパイルエラーから推測して `get` に書き換え、間違えた。値を返す実行は `call(CallableOp)` である。

`orElse(null)` の NPE は、コンパイルでも、`ScopedValue` そのものを見る単体テストでも見つからなかった。束縛していない状態で DB に触れたときにだけ起き、落ちたのは DB を通るテストだけだった。束縛しているかどうかは `isBound()` で分ける。

```java
public static Optional<TenantContext> currentOrEmpty() {
    return CURRENT.isBound() ? Optional.of(CURRENT.get()) : Optional.empty();
}
```

出典: [ScopedValue（Java SE 25）](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/ScopedValue.html)（クラスの説明に、特記の無い限り null の引数は `NullPointerException` になるとある）

## 周辺のツール

- 雛形から持ってきた Checkstyle 設定は、`LineLength` を `TreeWalker` の子に置いていた。Checkstyle 8 系の途中からこの配置は許されず、10 系では設定の読み込み自体が失敗した。`Checker` の直下へ移して直した
- jOOQ のコード生成のために Flyway の Gradle プラグインを入れる案は採らなかった。プラグインの最新は 13 系で、Boot の BOM が管理する flyway-core（12 系）とメジャー版が違い、マイグレーションのエンジンの版を2か所で持つことになるため。スキーマの適用はアプリの starter の経路に一本化した
- jOOQ のコード生成は DB 接続を求めるので、`compileJava` に連動させず、必要なときに手で実行する形にした。DB を起動していない環境でコンパイルが止まるのを避けるためである
- コード生成のための configuration（jOOQ の generator 用）には BOM が掛からず、書いた版がそのまま入る。実行時の JDBC ドライバは BOM で新しくなっていたのに、生成用の configuration には脆弱性のある古い版が残っていた
