# AI エージェントを動かすための Dev Container は最小にして、コードは IDE で読む

Java のバックエンドを、チームで Claude Code を使って開発するために Dev Container を入れたときの判断と、Windows で遅かった原因の記録。Rancher Desktop で起動するまでの詰まりは [Windows で Rancher Desktop と Dev Container を動かすときに詰まった点](WindowsでRancher-DesktopとDev-Containerを動かすときに詰まった点.md) にある。

## 入れた理由は環境をそろえるため

Claude Code の設定は、Windows と Mac で書き方の違い（ホームディレクトリのパスなど）が大きく、チームで1つの設定を配ると片方で崩れた。コンテナの中に閉じ込めれば OS の違いが消え、`gh` や `jq` のようなエージェントが使うコマンドも最初から入れておける。

目的は環境をそろえることで、セキュリティ対策としては位置づけなかった。「コンテナ経由で情報が漏れる」という懸念も出たが、手元の開発用コンテナの話と、本番のコンテナや社用 PC の防御の話が混ざっていた。ただ、AI に任せた変更やコマンドが手元の PC を汚さず、壊れてもリビルドで戻せる点は、AI にコマンドを実行させる場面で安心材料になった。

使うかどうかはチームごとに決め、必須にはしなかった。

## コンテナには JDK だけを入れ、コードは IDE で読む

最初は VS Code の Dev Container に Java 向けの拡張をまとめて入れた。動作がかなり重くなり、補完も IntelliJ IDEA に劣った。拡張は人がコードを見るためのもので、Claude Code の動作には関係しない。

そこで役割を分けた。

- Dev Container は、Claude Code を動かし、Gradle を実行するためだけの環境にする。入れるのは JDK と、エージェントが使うコマンドだけ
- コードを読む、デバッグする作業は、ホストの IntelliJ IDEA で行う
- VS Code は、Dev Container の起動と、エディタに組み込まれた AI エージェントを使うときに使う

IntelliJ IDEA から Dev Container を使う案は、チームのライセンスでは使えなかったので採らなかった。VS Code へ全面的に移る案は、Google のフォーマッタの設定と、マルチプロジェクトの Gradle を正しく認識させる手間が懸念で見送った。

チームで共通の Claude Code の設定（ホームの `.claude`）は、コンテナにマウントする。この設定は Dev Container のテンプレートに入れておいた。

## Windows で遅い原因は、Windows 側のファイルのマウントだった

Windows の PC では、Dev Container の中の Claude Code の動きが遅かった。Docker に割り当てるメモリと CPU を増やしても、先にホストの PC がリソース不足になり、改善しなかった。Mac では Docker に 16GB を割り当てて問題なく動いていた。

原因は、Windows のファイルシステムにあるリポジトリをコンテナにバインドマウントしていたことだった。WSL のファイルシステムにリポジトリを置き、そこからコンテナを起動すると、このマウントを通らずに済む。Docker のドキュメントも、Linux のファイルシステムからバインドマウントしたほうが性能がずっと高いとし、`/mnt/c` のような Windows 側のパスのマウントを避けるよう勧めている（[Best practices | Docker Docs](https://docs.docker.com/desktop/features/wsl/best-practices/)、2026-11-28 確認）。

この形にすると別の問題が出る。WSL の中で Claude Code を使うと、Windows 側のホームにある `.claude` を読めない。共通の設定は WSL 側のホームへコピーして使った。
