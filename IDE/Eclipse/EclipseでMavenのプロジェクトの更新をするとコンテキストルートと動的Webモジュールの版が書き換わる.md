# Eclipse で Maven の「プロジェクトの更新」をするとコンテキストルートと動的 Web モジュールの版が書き換わる

Spring MVC の Web アプリ（WAR、Tomcat 7 で動かす）で Spring の版を上げるために pom.xml を直し、Eclipse（WTP）で Maven の「プロジェクトの更新」を実行したら、プロジェクトの設定が 2 か所書き換わった。どちらも更新のたびに起きるので、戻し方を残す。

## コンテキストルートが finalName に変わる

pom.xml の `<build><finalName>` が、Web プロジェクトのコンテキストルートとして反映される。手で設定していたコンテキストルートが上書きされるので、更新のあとにプロジェクトのプロパティ（Web プロジェクト設定）で戻す。毎回戻すのが面倒なら、`finalName` をコンテキストルートと同じ名前にそろえておく。

## 動的 Web モジュールのファセットが 3.1 に上がる

pom の `javax.servlet-api` が 3.0.1 のままでも、更新すると「動的 Web モジュール」のファセットが 3.1 に上がった。Servlet 3.0 までの Tomcat 7 ではこのプロジェクトを配置できなくなる。プロジェクト・ファセットの画面からは版を下げられなかった。

ワークスペースの中の設定ファイルを直接直すと戻せた。

```xml
<!-- <project>/.settings/org.eclipse.wst.common.project.facet.core.xml -->
<installed facet="jst.web" version="3.0"/>
```

直したあとにプロジェクトを開き直すか、Eclipse を再起動して反映を確かめる。
