# Java8で古いjavassistを含むWebアプリがinvalid constant type 15で起動しない

Java 7 までで動いていた古い Web アプリ（Seasar2 で作った管理画面）を Java 8 の Tomcat で動かしたら、起動時に次の例外で止まった件の原因と直し方。

```text
java.lang.RuntimeException: java.io.IOException: invalid constant type: 15
```

## 原因は javassist が Java 8 のクラスファイルを読めないこと

タグ 15 はクラスファイルの定数プールの `CONSTANT_MethodHandle` で（[JVM 仕様 4.4 節](https://docs.oracle.com/javase/specs/jvms/se8/html/jvms-4.html)、2026-11-29 確認）、ラムダ式などを含む Java 8 以降のクラスファイルに現れる。アプリに同梱していた javassist 3.4 はこのタグを知らないので、クラスを読み込む時点で落ちたと見ている（どのクラスを読んだときに落ちたかまでは追っていない）。

## 直し方

`WEB-INF/lib` の javassist を 3.20.0-GA に差し替えたら動いた。

```sh
ls WEB-INF/lib | grep -i javassist      # 古い jar が残っていないか確かめる
rm WEB-INF/lib/javassist-3.4.ga.jar
cp javassist-3.20.0-GA.jar WEB-INF/lib/
```

古い jar がビルドパスや `WEB-INF/lib` に残っていると、どちらが先に読まれるかで直ったり直らなかったりする。IDE でビルドしている場合は、ビルドパスから古い jar を外し、`WEB-INF/classes` の古い出力を消してプロジェクトをクリーンしてから確かめた。
