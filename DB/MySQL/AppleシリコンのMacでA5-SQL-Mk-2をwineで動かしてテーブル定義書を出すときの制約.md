# Apple シリコンの Mac で A5:SQL Mk-2 を wine で動かしてテーブル定義書を出すときの制約

Windows 専用の DB 設計ツール A5:SQL Mk-2 を、Apple シリコンの Mac で wine 経由で動かし、MySQL のテーブル定義書を出したときに分かった制約。

## 制約

- wine の上では Excel 形式で出せなかった。HTML を選んで出し、Excel が要るなら Windows の PC で出すか、HTML から貼り付ける
- 手元の MySQL は 8.0 未満にした。8.1 以降のサーバーに MySQL Workbench（Mac の ARM 版）から接続しようとするとクラッシュしたためである
- MySQL 以外の DB では試していない
