# Windows の Claude Code で hook が受け取った日本語が壊れたとき、復元できるかを生のバイトで見分ける

Claude Code の hook で標準入力の内容（プロンプトなど）を受け取り、ファイルや外部へ書き出す処理を作ったところ、Windows の環境の分だけ日本語の大半が読めなくなった。hook の側で直せるのか、もう失われているのかを見分けた方法をまとめる。

## 壊れ方は2通りあり、復元できるかが違う

1. Windows のコンソールの CP932 のバイト列が hook に届いている。hook の側で CP932 として読み直して UTF-8 に変換すれば、正しく書き出せる
2. Claude Code が hook に渡す標準入力の時点で、文字がすでに置換文字（U+FFFD）になっている。hook の側では元に戻せない

書き出した生のバイトを加工せずに検査すれば、どちらかが分かる。厳密な UTF-8 として読めないなら CP932 のまま残っているので、読み直せば戻る。UTF-8 として読めて U+FFFD を含むなら2で、戻らない。

```python
import pathlib
import sys

recoverable = lost = 0
for p in pathlib.Path(sys.argv[1]).rglob("*.json"):
    b = p.read_bytes()
    try:
        s = b.decode("utf-8")  # errors は既定の strict
    except UnicodeDecodeError:
        recoverable += 1  # CP932 のバイト列が残っている
        continue
    if s.count("�") >= 3:
        lost += 1
print(f"復元できる {recoverable} / 失われた {lost}")
```

自分の環境で調べた範囲では、復元できるものは無く、すべて2だった。この場合、hook の側でエンコーディングを読み替える対策は効かない。

## 本文はローカルのトランスクリプトに残っている

hook に渡る時点で壊れていても、Claude Code がローカルに保存するセッションのトランスクリプトには正しい UTF-8 で残っていた。取り戻すならそこから読む。トランスクリプトは保存期間を過ぎると自動で消えるので、必要なら早めに取り出す。

hook で集めた値は、環境によって欠けることもある。jq の無い Windows のように JSON から名前を取り出せない環境では、その項目が空になり、集計ではその分だけ少なく出る。
