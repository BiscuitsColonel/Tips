# Debian bullseye の devcontainer が apt-get の 404 で落ちたときに、bookworm へ上げて踏んだこと

ベースイメージが Debian bullseye の devcontainer で、パッケージの導入が失敗するようになったときの原因の切り分けと、bookworm へ上げたときに変わった点をまとめる。

（2026-11 時点）

## 原因: 索引はあるのに、.deb がミラーから消えていた

ビルドが `apt-get install` の `exit code: 100` で止まった。セキュリティ更新のリポジトリ（`bullseye-security`）は、索引のファイル `InRelease` をまだ配っていた。ところが、索引に載っているセキュリティ更新版の .deb はミラーに無かった。apt は索引にある新しい版を取りに行き、ファイルが 404 で失敗する。

途中のプロキシが止めているのかは、同じ経路で別のホストを取って切り分けた。`deb.debian.org` と `security.debian.org` は 404、`archive.debian.org` は 200 を返したので、経路の問題ではない。

## 直し方の比較

| 直し方 | 起きること |
| --- | --- |
| apt の取得先を `archive.debian.org` に向けて bullseye に留める | ビルドは通るが、今後セキュリティ更新が来ない版に残る |
| ベースを bookworm に上げる | 更新が続く版に移れる。下の変更点に対応が要る |

## bookworm に上げたときに変わった点

- PEP 668 が入ったので、OS の Python に `pip3 install` すると `externally-managed-environment` のエラーになる。`pre-commit` のような道具は apt で入れる
- `locale-gen` に引数でロケールを渡しても無視され、作られるのは `/etc/locale.gen` でコメントを外した行だけである。`ja_JP.UTF-8` の行のコメントを外してから実行し、`locale -a` に出なければビルドを落とす

```dockerfile
RUN sed -i 's/^# *\(ja_JP.UTF-8\)/\1/' /etc/locale.gen \
 && locale-gen \
 && locale -a | grep -qi 'ja_JP.utf8'
```

- 標準のリポジトリの `psql` は、メジャー版がローカルの DB とずれることがある。PostgreSQL の公式リポジトリ（PGDG）から同じメジャーのクライアントを入れる
- Apple Silicon の Mac では、Rosetta が amd64 のイメージを起動できず確認できなかった。amd64 での全体のビルドは、GitHub Actions の ubuntu-latest で通した
