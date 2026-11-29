"""README.md を、各カテゴリ配下の .md の1行目（見出し）から生成する。

使い方: python scripts/gen-readme.py

git の作業ツリーのルートで動かすと、index にある（git add 済みの）md だけを載せる。作業ツリーに残った
未追跡の下書きを載せないため。git の管理下に無いディレクトリ（pre-commit hook が index を書き出した
一時ディレクトリ）では、そこにある md をすべて載せる。
"""
import subprocess
import sys
import unicodedata
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent


def indexed(root):
    """root が git の作業ツリーのルートなら index にあるパスの集合、そうでなければ None。"""
    try:
        top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if Path(top).resolve() != root.resolve():
        return None  # 親ディレクトリの別のリポジトリを拾わない
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached"], capture_output=True, check=True).stdout
    # macOS ではファイル名が NFD、git の出力が NFC になることがあるので、どちらも NFC にして比べる
    return {unicodedata.normalize("NFC", x.decode("utf-8")) for x in out.split(b"\0") if x}


paths = indexed(root)
cats = sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name != "scripts")
out = [
    "# Tips",
    "",
    "少しググっただけでは見つけにくい IT の知識をメモする。",
    "",
    "書き方のルールは [.claude/rules/writing.md](.claude/rules/writing.md) にある。",
    "",
]
for c in cats:
    files = [f for f in sorted((root / c).rglob("*.md"))
             if paths is None or unicodedata.normalize("NFC", f.relative_to(root).as_posix()) in paths]
    if not files:
        continue
    out += [f"## {c}", ""]
    for f in files:
        rel = f.relative_to(root).as_posix()
        title = f.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        sub = f.parent.relative_to(root / c).as_posix()
        label = "" if sub == "." else f"{sub} / "
        link = f"<{rel}>" if any(ch in rel for ch in " ()") else rel  # 空白・括弧を含むパスは囲まないとリンクにならない
        out.append(f"- {label}[{title}]({link})")
    out.append("")
(root / "README.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
