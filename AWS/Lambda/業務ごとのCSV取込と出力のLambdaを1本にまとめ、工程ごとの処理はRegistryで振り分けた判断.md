# 業務ごとのCSV取込と出力のLambdaを1本にまとめ、工程ごとの処理はRegistryで振り分けた判断

複数の業務手続きごとに CSV の取込と出力を Lambda で作る設計で、Lambda を手続きごとに分けるか、1本にまとめるかを決めた記録。あわせて、出力の SQL を工程ごとに分けるか、状態フラグを Lambda でも確かめるかの判断も残す。

前提: Java の Lambda を SAM でデプロイ。DB は Aurora。PoC まで実装し、コールドスタートの増え方は実測前。

## 前提

- 業務手続きは複数あり、それぞれに CSV の取込（S3 に置かれたファイルを読んで DB に入れる）と出力（画面のワークフローから API Gateway 経由で呼ばれ、DB から CSV を作って S3 に置く）がある
- 1つの手続きの中にも、取込・出力の形が違う工程が複数ある。工程は S3 のキーの途中（`…/<工程コード>/…`）で区別する

## Lambda を1本にまとめた

手続きごとに Lambda を分ける案と比べて、取込・出力とも Lambda を1本にし、工程コードから処理クラスを引く形にした。

| 観点 | 手続きごとに分ける | 1本にまとめる（採用） |
| --- | --- | --- |
| 起動の振り分け | S3 イベント通知のフィルタは、キーの先頭（prefix）と末尾（suffix）しか指定できない。キーの途中の工程コードでは振り分けられないので、バケットを分けるか、工程ごとの prefix を運用で守る必要がある | キーから工程コードを取り出してコードで振り分ける |
| 共通部品 | S3 クライアント、コネクションプール、通知、CSV パーサを Lambda ごとに初期化する | 1回の初期化を全工程で共有する |
| 追加の手間 | 手続きを足すたびに、テンプレート・IAM ロール・デプロイ設定を足す | 処理クラスを書いて Registry に登録するだけ |
| 障害の範囲 | 1つの手続きが落ちても他は動く | DB に接続できないと全手続きが止まる |
| デプロイの範囲 | 手続き単位で出せる | 1つの手続きの修正でも全体を出し直す |
| ログ | ロググループが手続きごとに分かれる | 1つのロググループに混ざる |

S3 イベント通知のフィルタで prefix と suffix にワイルドカードが使えないことは、AWS のナレッジセンターにある（[S3 イベント通知のフィルタのワイルドカード](https://repost.aws/knowledge-center/s3-event-notification-filter-wildcard)、2026-11 に確認）。あとで取込の起動を S3 の直接通知から EventBridge 経由（`source: aws.s3`、`detail-type: Object Created`）に変えた。EventBridge では1オブジェクトにつき1イベントが届くので、`Records[]` をループする処理は要らなくなった。なお EventBridge のイベントパターンはワイルドカードでの一致にも対応している（[AWS Compute Blog](https://aws.amazon.com/blogs/compute/filtering-events-in-amazon-eventbridge-with-wildcard-pattern-matching/)、2026-11 に確認）が、振り分けはコード側のまま残した。

### 不利な点への手当て

| 不利な点 | 影響の見立て | 手当て |
| --- | --- | --- |
| DB 障害で全手続きが止まる | 大 | 接続に失敗したら S3 のファイルを残したまま通知だけ送って終了し、再実行に任せる。呼び出し元のワークフローに再試行があるかを業務側に確認する |
| 1つの修正で全体を出し直す | 中 | Lambda のエイリアスで段階デプロイ（canary）にし、戻すときは直前の版に切り替える |
| ログが混ざる | 中 | ログの先頭に `[工程コード]` を必ず付ける決まりにし、工程ごとのエラー率はメトリクスフィルタで分ける |
| IAM の権限が全工程の和になる | 小 | 今は同じ DB とバケットしか触らない。別の外部 API を呼ぶ手続きが入ったら見直す |
| コールドスタートが延びる | 中 | 列定義の定数が増える程度なので、増えても数十ミリ秒から1〜2秒と見込んだ（推定）。PoC の前後で `Init Duration` を測り、1秒を超えて増えたら設計を見直す |

Spring の DI を入れる案は、コールドスタートが大きく延びる（7〜10秒と見込んだ）ので捨てた。`switch` で工程ごとの処理を1つのサービスに書く案は、手続きを足すたびに同じクラスを書き換えることになるので捨てた。

### 振り分けの形

```java
public interface CsvImportProcessor {
    void process(String bucket, String key);
    Set<ProcessCode> supportedProcessCodes();
}

public class CsvImportProcessorRegistry {
    private final Map<ProcessCode, CsvImportProcessor> dispatch;

    public CsvImportProcessorRegistry(List<CsvImportProcessor> processors) {
        // 同じ工程コードを2つの処理クラスが名乗ると toUnmodifiableMap が例外を出すので、起動時に気づける
        this.dispatch = processors.stream()
            .flatMap(p -> p.supportedProcessCodes().stream().map(c -> Map.entry(c, p)))
            .collect(Collectors.toUnmodifiableMap(Map.Entry::getKey, Map.Entry::getValue));
    }

    public CsvImportProcessor resolve(ProcessCode code) {
        var p = dispatch.get(code);
        if (p == null) {
            throw new IllegalArgumentException("対応する処理が未登録: " + code);
        }
        return p;
    }
}
```

工程コードの enum は共通パッケージに置き、キーから工程コードを取り出すことだけを持たせる。期待する列や必須項目のような手続き固有の情報は、手続きごとの Spec クラスに分けた。最初は enum に手続き固有の情報を持たせていたので、共通パッケージに移せなかった。

## 出力の SQL は工程ごとに分けなかった

出力する列は工程によって違い、関連するマスタを JOIN する工程としない工程がある。工程ごとに SQL を切り替える案と比べて、全工程で同じ SELECT（関連するマスタは LEFT JOIN）を発行し、CSV のヘッダー定義の側で列を選ぶ形にした。

- 工程ごとの分岐が、ヘッダー定義の1か所にまとまる。SQL とヘッダーの2か所で分岐させると、片方だけ直す漏れが起きる
- そのマスタを使わない工程では、要らない LEFT JOIN が1段増える。1件の登録に明細1行の規模なので、性能への影響は小さいと見た
- 工程コードの引数は SQL では使っていないが、エラーログに出すためと、あとで工程ごとの条件を足すときのために残した

## 出力の Lambda では完了フラグを確かめない

「完了フラグが立っているか」を Lambda の SQL でも確かめる二重の防御は入れなかった。

- 状態の遷移は、呼び出し元のワークフローの責任にした。同じワークフローの中で、フラグを更新してから Lambda を呼ぶ順に実行される
- 同じ登録で出力をやり直せる設計にしているので、Lambda でフラグを確かめると、やり直しの2回目以降を拒否してしまう
- 外部から勝手に呼ばれることは、API Gateway の認可で防ぐ

代わりに、ワークフローの不具合や運用の誤りで前提を満たさない出力が起きうるので、残りのリスクとして記録した。
