# BizTalk Server の評価版を入れ直したら、同居の SQL Server も期限切れで、旧 DATA フォルダと BAM Portal で詰まった

BizTalk Server 2016 の評価版（180 日）が期限切れになり、入れ直したときに踏んだことと、成功した順序。

## 事前に残すもの

EBS のスナップショットと、構成ウィザードの各画面（Enterprise SSO・Group・BizTalk Runtime・Business Rules Engine・BAM Tools/Alerts/Portal）の設定値のスクリーンショットを取っておく。構成し直すときに、これを見ながら入力することになる。

## BizTalk だけ入れ直しても直らない

構成ウィザードが SQL Server に接続できずに失敗した。同じサーバーの SQL Server 2016 も評価版で、同じく 180 日で切れていたのが原因だった。

評価版の SQL Server を Developer Edition に切り替えるには、エディションが違うので「修復」では移れず、一度アンインストールが要った。Developer Edition は商用環境では使えない。

## 成功した順序

1. BizTalk Server → SQL Server の順にアンインストールする
2. 旧インスタンスのフォルダ（`C:\Program Files\Microsoft SQL Server\MSSQL13.MSSQLSERVER\MSSQL\DATA` を含む）をリネームする。残したまま入れ直すと、構成ウィザードが旧インスタンスのデータベースを見に行って失敗した（推定）
3. サーバーを再起動する。省かない
4. SQL Server → BizTalk Server の順に入れ直す

構成ウィザードは 1 時間ほどかかった。Basic で失敗したら Custom にして機能ごとに適用すると、どこで失敗したかを切り分けやすい。SQL Server のサービスアカウント（SQL Server Agent と Database Engine）は SYSTEM で構成した。

## BAM Portal は専用の Web サイトを作ると通った

BAM Portal を IIS の Default Web Site の下に置く設定では、どうしても構成に失敗した。足りない web.config をバックアップから戻す、Windows 認証を有効にする、サービスアカウントを Administrators に入れる、はどれも効かなかった。Default Web Site と並べて BAM Portal 用の Web サイトを新しく作ってバインドを設定し、ウィザードでそのサイトを指定すると成功した。
