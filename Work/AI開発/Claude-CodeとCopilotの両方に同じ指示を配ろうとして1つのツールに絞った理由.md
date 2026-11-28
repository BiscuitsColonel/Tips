# Claude Code と Copilot の両方に同じ指示を配ろうとして、1つのツールに絞った理由

チームの標準ツールを GitHub Copilot（CLI）にするか Claude Code にするかで揺れた時期に、両方へ同じ指示とコマンドを配ろうとして分かったことと、最後に Claude Code へ絞った理由をまとめた。

## 最初は Copilot を標準にし、Claude Code の資産を変換して配った

当初の標準は Copilot CLI にした。すでに配られていて、新しい契約が要らず、導入のハードルが低かったためだ。Claude Code 向けに作り込んでいたコマンドとルールは、変換用のスクリプトで Copilot の指示ファイルに写し、初期テンプレートにした。Claude Code を使いたい人は、各自で上書きしてよいことにした。

ツールの勝ち負けは読めないので、どちらかに作り込みすぎないことも決めた。ルールもコマンドも自然言語の資産なので、あとから別のツールへ移すのは難しくない。複数のツールから同じ1つのルールファイルを参照する形にしておけば、移し替えも楽になる。

## Copilot には skill やコマンドの仕組みが無く、指示で代用した

Copilot が読むのは指示ファイルだけで、Claude Code のコマンド、エージェント、skill に当たる仕組みが無かった。変換するときに「このコマンド（このファイル）を読んで従え」という指示を指示ファイルの末尾に足し、他のディレクトリのファイルを参照させて代用した。Claude Code ほど確実には動かないが、触ってみる用途には足りた。

Copilot CLI の公式ドキュメントが挙げる指示ファイルは、リポジトリ全体の `.github/copilot-instructions.md`、パスごとの `.github/instructions/**/*.instructions.md`、`AGENTS.md` のようなエージェント向けのファイルである（[Using GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/use-copilot-cli)、2026-11 確認）。

## 両方を支える運用はやめ、Claude Code に絞った

その後、Copilot で使える量の上限に当たるようになったのをきっかけに、Claude Code へ一本化した。理由は次のとおり。

- 2つのツールの設定とコマンドを両方とも保守する運用の手間が大きい
- プロンプトを工夫して両方で動くようにしても、ツールごとの挙動の差を追いきれない
- Copilot の管理画面ではリポジトリ別の利用が取れず、席数と平均程度しか見えなかった。Claude Code は hook で利用ログを自前で集められる

使い分けとしては、基本の開発を Copilot、分析や判断を伴う作業を Claude Code に任せる時期もあった。Copilot CLI は、エディタに組み込まれた Copilot のエージェントモードより標準出力に出す量が多く、bash も実行できる。
