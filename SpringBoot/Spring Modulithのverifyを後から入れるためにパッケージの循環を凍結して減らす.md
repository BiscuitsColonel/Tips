# Spring Modulith の verify を後から入れるために、パッケージの循環を凍結して減らす

Spring Modulith でモジュール境界を検証する前提で始めたのに、境界の検証を一度も入れられないまま機能パッケージの間に循環が溜まった。`ApplicationModules#verify()` は既存の違反を許容できないので、まず ArchUnit で「いまある循環は凍結し、新しい循環だけで落とす」検査を入れ、循環が無くなってから verify に進む順にした。（Spring Modulith 2.x。ArchUnit は `spring-modulith-starter-core` から推移的に入るものを使用）

## verify が入らなかった経緯

モジュール構成の標準は「Gradle マルチモジュール＋ Spring Modulith で境界を検証する」だった。ところが共通のモジュールの中をどの単位で Modulith のモジュールに分けるかは、決まっていなかった。境界の定義が無いと、Modulith を入れても検証する対象が無い。

そこで、既存の権限の区分（機能ドメインごとの READ / WRITE）からモジュールを導く案を作った。権限とモジュール境界を別々に管理する二重管理を避けるためである。ただし区分をそのまま1対1でモジュールにすると、1機能しか持たない区分が単独のモジュールになり、境界としての意味が無いので統合した。

その後、権限の区分自体が「細かすぎる」と指摘されて統合され、1対1の対応は崩れた。この時点で「モジュールは保守しやすい機能のかたまりで決め、権限の粒度には合わせない」と方針を変えた。権限から導くと、権限の見直しのたびにモジュールが揺れる。

モジュールの区切りが提案のまま確定しないあいだに実装が進み、`@ApplicationModule` も `package-info` も verify のテストも無い状態で、直下のパッケージ（機能単位）の間に循環の依存が何本もできていた。

## FreezingArchRule を使わなかった理由

ArchUnit には既存の違反を凍結する `FreezingArchRule` があるが、循環の検査には使わなかった。

- 循環の違反の文面には、循環を作っているクラスの依存がすべて載る。凍結した循環の辺に import を1つ足しただけで「新しい違反」として落ちる。循環を抱えたまま開発を続けるリポジトリでは、ほぼ毎週凍結し直すことになる
- 凍結し直す操作は、新しい循環もまとめて受け入れてしまう。抜け道が日常の手順になる
- 違反の保存先は、設定（`allowStoreCreation`・`allowStoreUpdate`・`refreeze`）次第でテストの実行自体が書き換える

凍結する単位を「クラスの依存」ではなく「パッケージ間の辺」にし、一覧はテストから書かず、人が commit するファイルにした。一覧の変更は必ず PR の差分に出る。

## 検査の形

1. ArchUnit でクラスを読み込み、基準パッケージの直下のパッケージを1つの節として、クラスの依存（import に限らず、フィールド・引数・呼び出し・注釈を含む）から節の間の辺を作る
2. 強連結成分（Tarjan のアルゴリズム）を求め、同じ成分の中にある辺だけを「循環の辺」として `a -> b` の形の行にする
3. 凍結した一覧のファイルと比べる
   - 一覧に無い循環の辺が現れたら落ちる（新しい循環も、既存の循環への新しい辺も当たる）
   - 一覧にある辺に依存を足すだけなら落ちない
   - 一覧にある辺が循環から外れたら、一覧から消すまで落ちる。一覧は減る方向にだけ動く

```java
@Test
void packageCyclesDoNotGrow() throws IOException {
    JavaClasses classes = new ClassFileImporter()
            .withImportOption(ImportOption.Predefined.DO_NOT_INCLUDE_TESTS)
            .importPackages("com.example.app");
    // パッケージ名を誤って何も読めなかったときに、循環0件として通さない
    assertFalse(classes.isEmpty());

    Set<String> current = cyclicEdges(packageEdges(classes)); // "order -> inventory" の形
    Set<String> baseline = readBaseline(Path.of("src/test/resources/frozen-cycles.txt"));

    Set<String> added = difference(current, baseline);
    Set<String> resolved = difference(baseline, current);
    if (!added.isEmpty()) {
        fail("新しい循環の辺があります。依存の向きを直してください:\n" + String.join("\n", added));
    }
    if (!resolved.isEmpty()) {
        fail("次の辺は循環から外れました。一覧から消してください:\n" + String.join("\n", resolved));
    }
}
```

細かいところで入れた工夫は次のとおり。

- 一覧のファイルが無いときに、テストが「いまの循環」を書き出して通すことはしない。書き出すと「一覧が無い」ことが「いまの循環を全部受け入れる」ことになる。失敗のメッセージに今の辺を出し、人が中身を確かめてから commit する
- 落ちたときのメッセージには、その辺を作っているクラスの依存の例を最大3件添える。どこを直せばよいかがすぐ分かる

## テストの外側でも止める

テスト自体を無効にする・一覧に行を足す、という逃げ道は、マージを止める CI のスクリプトで塞いだ。

- 一覧のファイルを PR のベースと行の集合で比べ、増えた行があれば落とす
- テストの削除と、`@Disabled`・`@Tag`・`assumeTrue`・`@Test` を外す変更を落とす
- パッケージの改名で行の名前だけが変わる場合は、件数が増えていないことを条件に、専用のラベルを付けた PR だけ通す

両方とも、新しい循環を足すと落ちることを実際に確かめてから入れた。

## この先の順序

一覧が空になったら、Spring Modulith の `ApplicationModules.of(...).verify()` で境界を検証する段階に進む。循環が残っているうちに verify を入れると、初日から落ちる。
