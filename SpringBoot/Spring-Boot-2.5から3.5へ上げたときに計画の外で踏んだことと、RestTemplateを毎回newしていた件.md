# Spring Boot 2.5 から 3.5 へ上げたときに計画の外で踏んだことと、RestTemplate を毎回 new していた件

Spring Boot 2.5.10 の API を 3.5.12 へ上げたときに、移行計画に無かったのに出てきたことと、同じ時期に見つかった「HTTP クライアントのメモリリーク」の中身を残す（版の対応は 2026-11 時点）。javax から jakarta への置き換えのような一般的な手順は公式の移行ガイドにあるので書かない。

## 計画の外で出てきたこと

| 起きたこと | 原因 | 対応 |
| --- | --- | --- |
| Gradle のビルドが `class file major version 69` で失敗 | Gradle 7.5 は Spring Boot 3.5 に対応していない | Gradle 8.10 へ上げた |
| Gradle 8.10 でも同じエラー | 手元の JDK が 25 で、Gradle 8.10 が対応するのは 23 まで | `JAVA_HOME` を 17 に固定した（direnv や sdkman で恒久化する） |
| JaCoCo の `xml.enabled` が不明なプロパティ | Gradle 8 で `*.enabled` が `*.required` に変わった | 書き換えた |
| 404 のときの独自エラー応答が返らなくなる | Spring Framework 6 では、ハンドラが見つからないときに `NoHandlerFoundException` ではなく `NoResourceFoundException` が投げられる場面がある | 例外ハンドラに `NoResourceFoundException` を足した |
| `ResponseEntity#getStatusCode()` の型不一致 | 戻り値が `HttpStatus` から `HttpStatusCode` に変わった。`getRawStatusCode()` は削除 | 下の節 |
| `RestTemplateBuilder#setConnectTimeout` と `@SpyBean` が非推奨 | 3.4 以降の変更 | `connectTimeout`・`@MockitoSpyBean` に置き換えた |
| Springfox が動かない | Spring Boot 3 に対応していない | SpringDoc OpenAPI へ移した |

テストが実 DB に書き込み、`@FixMethodOrder` で実行順に頼っていたので、JUnit 5 の `@TestMethodOrder` への置き換えを漏らすと順序が崩れ、DB に不整合なデータが残る。移行作業の間は、テスト用の DB を専用に分けた。

マルチモジュールの Gradle で、共有モジュールの `resolutionStrategy.force` で Jackson の版を固定していたが、その指定は共有モジュール自身の依存解決にしか効いておらず、API のモジュールでは Spring Boot の BOM が決めた版になっていた。本番に載る jar の版は、`./gradlew :api:dependencies --configuration runtimeClasspath` と jar の中身で確かめる。

## HttpStatusCode を HttpStatus に戻すときの挙動

呼び出し元が `Pair<HttpStatus, String>` を受け取る作りだったので、まず `HttpStatus.valueOf(response.getStatusCode().value())` で変換して型を保った。`HttpStatus.valueOf(int)` は、対応する定数が無い数値で `IllegalArgumentException` を投げる。null を返すのは `HttpStatus.resolve(int)` のほうである（[HttpStatus の Javadoc](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/http/HttpStatus.html)、2026-11-28 確認）。

このため、戻り値の型を `HttpStatusCode` に変えると、相手が規格外のステータスを返したときの分岐が変わる。変換しているあいだは例外になって汎用のエラー処理へ落ちるが、`HttpStatusCode` のまま扱うと例外にならず、`HttpStatus.OK.equals(...)` が偽になって「相手のエラー応答」の分岐へ進む。既知のコードでは `HttpStatusCode.valueOf(200)` が `HttpStatus.OK` を返すので、`equals` の結果は変わらない。型をそろえる変更は、相手が返しうるステータスを確かめてから行うことにし、このときは見送った。

## 「HTTP クライアントのメモリリーク」の中身

リクエストのたびに `new RestTemplate()`（タイムアウト付きのものは `new RestTemplateBuilder()...build()`）を作っていた。コメントに「Autowired できない」とあり、注入を試みて諦めた跡だった。`RestTemplate` は Spring Boot の 2 系でも 3 系でも Bean として自動登録されないので、注入するには `@Bean` の定義が要る。

調べると、参照が残り続ける本来のリークではなく、短命のオブジェクトを大量に作ることで GC の負担が増えるのが主な問題だった。既定の `SimpleClientHttpRequestFactory` はコネクションプールを持たないので、接続の使い回しは JDK の HTTP keep-alive に頼ることになる。

比べた案は次のとおり。

| 案 | 中身 | 変更範囲 |
| --- | --- | --- |
| A | `RestTemplate` をコンストラクタで 1 回だけ作り、フィールドに持つ | 1 ファイル。挙動は変わらない |
| B-1 | `RestClient` へ移す。戻り値の型は保つ | 1 ファイル。例外の経路に差が出うる |
| B-2 | `RestClient` へ移し、戻り値も `HttpStatusCode` にする | 6 ファイル。上の節の分岐が変わる |

`RestTemplate` はスレッドセーフで、使い回すのが前提の作りなので、案 A で GC の負担は解消する。並行して進めていた別の改修と同じファイルに触らずに済むことも決め手になり、案 A を採った。`RestClient` への移行と、明示的なコネクションプール（Apache HttpClient 5）の導入は、別の作業に切り出した。`RestClient.Builder` は Spring Boot 3.2 以降で自動登録されるので、移行すれば「Autowired できない」の問題も消える。
