"""Tips の機械的な検査。問題があれば一覧を出して終了コード 1 で終わる。警告は出すだけで、終了コードは変えない。

使い方:
  python scripts/check-tips.py           作業ツリーを検査する（README がずれていれば作り直す）
  python scripts/check-tips.py --staged  ステージ済みの内容（次のコミットに入るもの）を検査する。pre-commit hook が使う

問題（終了コード 1）:
- 各 Tip の1行目が `# タイトル` か
- 相対リンク・画像のリンク先が実在するか（`](<空白を含むパス>)` の形も見る）
- README.md が scripts/gen-readme.py の生成結果と一致するか
- 認証情報や実在の ID らしい文字列が無いか（Tip だけでなく、設定ファイル・.claude も含め、コミットされうる全テキストファイル。scripts/tests/ は除く）
- .claude/sensitive-words.local.txt（git 管理外。1行1語）に書いた語が無いか（同上）

警告（誤検知があるので、目で見て判断する）:
- 文書用（RFC 5737）以外のプライベート IPv4 アドレス（同上）。RFC 1918 の帯そのものの表記（10.0.0.0/8 など）は除く
- Tip の出所・時期の注記（「業務から一般化して書いた」など）
- git の管理下に無い Tip（作業ツリーでの検査のみ。git add するまで README に載らない）
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(os.environ.get("TIPS_ROOT") or Path(__file__).resolve().parent.parent)
SKIP_DIRS = {".git", ".claude", "scripts"}
WORDS = Path(".claude") / "sensitive-words.local.txt"

# 実在の値でないことが明らかな例示値。これに当たる行は検出から外す
ALLOWED = ["123456789012", "example.com", "example-bucket", "<password>", "<api-key>", "xxxxxxxx"]

PATTERNS = {
    "AWS アクセスキー": r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
    "Slack トークン": r"\bxox[abprs]-[0-9A-Za-z-]{10,}",
    "秘密鍵": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "SSH 公開鍵": r"\bssh-(rsa|ed25519) AAAA",
    "12桁の数字（AWS アカウント ID の可能性）": r"(?<![0-9.])[0-9]{12}(?![0-9])",
    "平文パスワード": r"(?i)\b(password|passwd|pass|pwd)\s*[:=]\s*['\"]?(?![<$%{])[^\s'\"<>]{4,}",
}

# 漏えい検査から外すもの。テストはダミーの認証情報をわざと置いている
SCAN_SKIP_PREFIX = ("scripts/tests/",)

# 10.x・172.16-31.x・192.168.x は実際の値と区別できない。例には 192.0.2.0/24 などの文書用アドレスを使う
PRIVATE_IPV4 = re.compile(
    r"(?<![0-9.])(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}(?:/\d{1,2})?(?![0-9.])")
RFC1918_BLOCKS = {"10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"}

# 全 Tip が同じ時期の同じ業務を指すと、読み合わせて勤務先を推測する材料になる
PROVENANCE = re.compile(r"一般化して(?:書|まとめ)|から一般化|勤務先|(?:実際の|当時の|の)業務(?:から|で得た|で検討した)")

# リンク。`](<空白を含むパス>)` と `](パス)` の両方。後ろに `"タイトル"` が付いてもよい
LINK = re.compile(r"\]\((?:<([^>\n]+)>|([^)\s<>]+))(?:\s+\"[^\"\n]*\")?\)")
# `<>` で囲まずに空白を含めたリンク。GitHub ではリンクにならない
BARE_SPACE_LINK = re.compile(r"\]\((?!<)([^)\n]*\s[^)\n]*)\)")
TITLE_ONLY = re.compile(r"^\S+\s+\"[^\"]*\"$")


def tips(root):
    for f in sorted(root.rglob("*.md")):
        rel = f.relative_to(root)
        if rel.parts[0] in SKIP_DIRS or rel.name in ("README.md", "CLAUDE.md"):
            continue
        yield f


def git_files(root):
    """コミットされうるファイル（追跡中と、.gitignore されていない未追跡）。語リストのような無視ファイルは入らない。"""
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
                         capture_output=True, check=True).stdout
    return sorted(x.decode("utf-8") for x in out.split(b"\0") if x)


def text_files(root, paths):
    """UTF-8 以外のテキスト（Shift_JIS の .bat 等）も、検出パターンは ASCII なので読めるところで検査する。"""
    for posix in paths:
        f = root / posix
        if posix.startswith(SCAN_SKIP_PREFIX) or not f.is_file():
            continue
        data = f.read_bytes()
        if b"\0" in data[:8000]:
            continue  # 画像などのバイナリ
        yield posix, data.decode("utf-8", errors="replace")


def check(root, paths, words):
    problems, warnings = [], []
    for f in list(tips(root)) + [root / "README.md"]:
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8")
        if f.name != "README.md" and not text.startswith("# "):
            problems.append(f"{rel}: 1行目が `# タイトル` ではない")
        body = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in LINK.finditer(body):
            url = m.group(1) or m.group(2)
            target = url.split("#")[0]
            if target and not target.startswith(("http://", "https://", "mailto:")) and not (f.parent / target).exists():
                problems.append(f"{rel}: リンク切れ {url}")
        for m in BARE_SPACE_LINK.finditer(body):
            if not TITLE_ONLY.match(m.group(1)):
                problems.append(f"{rel}: 空白を含むリンクは `](<パス>)` と囲む {m.group(1)}")
        if f.name != "README.md":
            for no, line in enumerate(text.splitlines(), 1):
                if PROVENANCE.search(line):
                    warnings.append(f"{rel}:{no}: 出所・時期の注記の疑い（技法だけを書き、どの業務から来たかは書かない）")

    for rel, text in text_files(root, paths):
        for no, line in enumerate(text.splitlines(), 1):
            for ip in PRIVATE_IPV4.findall(line):
                if ip not in RFC1918_BLOCKS:
                    warnings.append(f"{rel}:{no}: 文書用でないプライベート IP {ip}（192.0.2.0/24・198.51.100.0/24・203.0.113.0/24 を使う）")
            if any(a in line for a in ALLOWED):
                continue
            for name, pat in PATTERNS.items():
                if re.search(pat, line):
                    problems.append(f"{rel}:{no}: {name}の疑い")
            for w in words:
                if w.lower() in line.lower():
                    problems.append(f"{rel}:{no}: 載せない語「{w}」")

    readme = root / "README.md"
    before = readme.read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "gen-readme.py"), str(root)], check=True)
    if before != readme.read_text(encoding="utf-8"):
        problems.append("README.md: 生成結果と違っていた（python scripts/gen-readme.py で作り直してコミットに含める）")
    return problems, warnings


def untracked_tips(root):
    """index に無い Tip。gen-readme.py は index にあるものだけを載せるので、外した下書きがここに出る。"""
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached"], capture_output=True, check=True).stdout
    nfc = lambda s: unicodedata.normalize("NFC", s)  # macOS のファイル名（NFD）と git の出力（NFC）を揃える
    indexed = {nfc(x.decode("utf-8")) for x in out.split(b"\0") if x}
    return [f.relative_to(root).as_posix() for f in tips(root) if nfc(f.relative_to(root).as_posix()) not in indexed]


def main():
    words = []
    local = ROOT / WORDS
    if local.exists():
        words = [w.strip() for w in local.read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]

    if "--staged" in sys.argv[1:]:
        # インデックスを一時ディレクトリへ書き出し、そこだけを見る。作業ツリーにしかない変更や未追跡ファイルは影響しない
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "-C", str(ROOT), "checkout-index", "-a", f"--prefix={tmp}/"], check=True)
            out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, check=True).stdout
            paths = sorted(x.decode("utf-8") for x in out.split(b"\0") if x)
            root = Path(tmp)
            problems, warnings = check(root, paths, words)
            count = len(list(tips(root)))
        # 警告は、このコミットで変えたファイルの分だけを出す（既存の警告を毎回並べると読まれなくなる）
        out = subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--name-only", "-z"],
                             capture_output=True, check=True).stdout
        changed = {unicodedata.normalize("NFC", x.decode("utf-8")) for x in out.split(b"\0") if x}
        warnings = [w for w in warnings if unicodedata.normalize("NFC", w.split(":", 1)[0]) in changed]
    else:
        problems, warnings = check(ROOT, git_files(ROOT), words)
        warnings += [f"{rel}: git の管理下に無い（公開するなら git add、外すなら作業ツリーの外へ移す）"
                     for rel in untracked_tips(ROOT)]
        count = len(list(tips(ROOT)))

    for p in problems:
        print(p)
    for w in warnings:
        print(f"警告: {w}")
    print(f"{count} 本を検査、問題 {len(problems)} 件、警告 {len(warnings)} 件")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
