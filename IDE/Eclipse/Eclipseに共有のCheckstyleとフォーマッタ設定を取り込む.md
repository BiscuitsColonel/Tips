# Eclipse に共有の Checkstyle とフォーマッタ設定を取り込む

チームで共有している Checkstyle とフォーマッターの設定を Eclipse へ取り込む。取り込むファイルは [Checkstyle の設定](xml/check.xml) と [フォーマッターの設定](xml/format.xml)。Checkstyle を使うには Marketplace から Checkstyle Plug-in を入れておく。

Checkstyle の抑止アノテーションを効かせるには、設定 → Java → コンパイラー → エラー/警告 → '@SuppressWarnings'で処理されないトークン を「無視」にする。
