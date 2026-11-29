# Windows アプリから Serilog の Datadog シンクでログを送ると、オフラインのときに終了処理で画面が止まる

Windows のデスクトップアプリ（UWP）のログを遠隔で見るために、Serilog の Datadog シンク（Serilog.Sinks.Datadog.Logs）でエージェントを置かずに送ったときに起きたことと対処。ネットワークにつながっていない PC で、ログを書く箇所のたびに画面が固まったように見えた。

## 送り先を選んだ経緯

モバイル版はクラッシュとログを Firebase で見ていたが、Firebase は Windows のアプリに対応していない。Windows 版のクラッシュ報告に使っていた Visual Studio App Center は、サービスの終了が告知されていた（終了日はその後延びている。[Visual Studio App Center Retirement](https://learn.microsoft.com/en-us/appcenter/retirement)、2026-11-28 確認）。

代わりを比べたときの観点は次のとおり。

- クラッシュだけでなく任意のログを送れること。New Relic・Dynatrace・Datadog はログ管理の製品で、Raygun・Countly はクラッシュ報告が中心だった
- Windows（.NET）のクラッシュ報告に対応しているか。調べた範囲では、ログ管理の 3 製品とも Windows 向けのクラッシュ報告の手順が見つからず、ログを送る形で代えることにした
- ログの中の機微な値を、取り込む前に隠せるか。3 製品とも、正規表現や既知の形式でマスクする機能があった
- 送ったログをクラウドのストレージへ自動で転送して、長期に残せるか

最終的に Datadog を選んだ。決め手は、ほかの監視でも Datadog を使う予定があり、管理を一本にできることだった。Datadog はサイト（US1・AP1 など）ごとに提供される。どのサイトがどの準拠の範囲に入るかは、[Datadog Trust Center](https://trust.datadoghq.com/) の資料で確かめてから決める。公開のドキュメントには、サイトごとの準拠の範囲までは書かれていない（2026-11-28 確認）。

## using で囲むと、オフラインのときに最大で数分止まる

最初は、ログを 1 件書くたびに `using` でロガーを作っていた。

```csharp
using (var log = new LoggerConfiguration()
    .WriteTo.DatadogLogs(apiKey: apiKey, host: hostName,
        configuration: new DatadogConfiguration() { Url = url })
    .CreateLogger())
{
    log.Information(message + ": {@common}, {@values}", common, values);
}
```

`using` を抜けるときにロガーが破棄され、そこで送信待ちのキューを送り切るまで待つ（`CloseAndFlush()` と同じ動き）。ネットワークにつながっていると数秒で終わるが、つながっていないと送信が失敗し続け、手元の測定では 3 分 30 秒ほど戻ってこなかった。送信自体は非同期でも、破棄で待つので、利用者には処理中の画面が出たまま固まって見える。

## 共有のロガーにして、アプリの終了時にだけ CloseAndFlush する

ロガーを `Log.Logger` に 1 つだけ作り、書くたびには閉じないようにすると、固まる動きは消えた。

```csharp
Log.Logger = new LoggerConfiguration()
    .WriteTo.DatadogLogs(apiKey: apiKey, host: hostName,
        configuration: new DatadogConfiguration() { Url = url })
    .CreateLogger();

Log.Information(message + ": {@common}, {@values}", common, values);
```

ただし、送る前にアプリが終わると、キューに残ったログは捨てられる。`CloseAndFlush()` は、アプリを閉じる操作のところにだけ置く。

- `Log.Information()` の直後に `CloseAndFlush()` を書くと、最初の実装と同じく毎回待つので意味がない
- アプリを閉じる経路が複数あるなら、そのすべてに入れる必要がある
- 単独で起動したときの閉じる操作は、`App.xaml.cs` の `OnSuspending()` に入れて拾った
- 閉じる操作のところで待つのは同じなので、オフラインで閉じると、そこでは待たされる。業務の操作の途中で止まるよりはよい、という判断にした

## オフラインのまま再起動すると、前回のログは消える

次の順で試した。

1. ネットワークにつながっていない状態で起動し、ログを送ってアプリを閉じる
2. つながっていないまま、もう一度起動してログを送り、閉じる
3. ネットワークにつなぐ

Datadog に届いたのは 2 回目のログだけで、1 回目のログは消えた。シンクのキューはメモリ上にあり、プロセスが変わると引き継がれない。オフラインの時間が長い PC で取りこぼしを避けたいなら、ファイルに書く別のシンクと組み合わせるなど、送信の前に手元へ残す仕組みが別に要る。

シンクの README には、キューの上限（`queueLimit`）とバッチの設定はあるが、ネットワークが切れているときの待ち方は書かれていない（[serilog-sinks-datadog-logs](https://github.com/DataDog/serilog-sinks-datadog-logs)、2026-11-28 確認）。上の時間は実機で測った値である。
