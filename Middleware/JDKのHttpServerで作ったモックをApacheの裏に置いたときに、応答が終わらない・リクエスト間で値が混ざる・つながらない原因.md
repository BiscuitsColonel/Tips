# JDKのHttpServerで作ったモックをApacheの裏に置いたときに、応答が終わらない・リクエスト間で値が混ざる・つながらない原因

外部の API を真似る試験用のモックを、JDK に入っている `com.sun.net.httpserver.HttpServer` で作り、TLS の終端を Apache（mod_ssl + mod_proxy_http）に任せて裏に置いたときに踏んだ点をまとめる。XML のメッセージは JAXB で変換した。

## sendResponseHeaders の長さに 0 を渡すとチャンク転送になる

ブラウザから叩くと応答が返った後も読み込み中のままになり、Apache 経由ではヘッダーと XML がまとめて本文に入ったように見えた。原因は `sendResponseHeaders` の第1引数（ステータス）に 0 を渡していたことだった。ステータスを 200 にしたら直った。

```java
// 誤り: ステータスに 0 を渡していた
exchange.sendResponseHeaders(0, body.length);
// 修正後
exchange.sendResponseHeaders(200, body.length);
```

第2引数の応答の長さにも罠がある。0 を渡すと「長さ不定のチャンク転送」になり、-1 で「本文なし」、正の値でその長さちょうどを書く約束になる（[HttpExchange の API ドキュメント](https://docs.oracle.com/en/java/javase/21/docs/api/jdk.httpserver/com/sun/net/httpserver/HttpExchange.html)、2026-11-29 確認）。本文が空のつもりで 0 を渡すと、本文なしにはならない。

## HttpHandler のフィールドはリクエストをまたいで残る

`createContext` に渡した `HttpHandler` は1つのインスタンスが使い回されるので、フィールドに置いた値が別のリクエストに持ち越された。ハンドラーでは受け付けだけを行い、リクエストごとに処理用のオブジェクトを new して委譲する形に直した。

```java
server.createContext("/api", exchange -> new RequestProcessor(exchange).handle());
```

ほかに、巨大な本文を送られたときに拒否する上限を入れていなかったので後から足した。モックでも、試験で異常系のメッセージを投げるなら入れておく。

## 80 番以外で待ち受けると Apache から転送できなかった

モックを 80 番以外のポートで起動すると、Apache の `ProxyPass` から転送できなかった。SELinux を Enforcing から Permissive に変えると通ったので、SELinux が Apache から任意のポートへの接続を止めていたと切り分けた。Permissive のまま残すのではなく、Enforcing に戻して、監査ログで拒否された操作を確かめてから必要な許可だけを足す。

```apache
ProxyRequests Off
ProxyPass        /mock http://localhost:18080/mock
ProxyPassReverse /mock http://localhost:18080/mock
```

## JAXB で親クラスのプロパティが二重に出た

親クラスにある抽象のアクセサーと同じ名前のフィールドが、XML に2回出力された。`@XmlAccessorType(XmlAccessType.FIELD)` を指定していたのにアクセサー経由でも拾われているように見えた。親クラス（後にクラス自体）に `@XmlTransient` を付けて重複は止まった。なぜアクセサーが拾われたのか、子でオーバーライドしたときにどうなるかは確かめきれていない。

逆向き（XML からオブジェクト）では、ルート要素名とクラス名が一致していなくても、同じ名前のフィールドに値が入ってしまった。受け取ったメッセージの種類の判定を JAXB の変換の成否に頼らず、ルート要素名を自分で確かめる。
