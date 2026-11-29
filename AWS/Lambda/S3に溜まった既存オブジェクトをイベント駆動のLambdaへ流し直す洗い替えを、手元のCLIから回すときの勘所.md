# S3に溜まった既存オブジェクトをイベント駆動のLambdaへ流し直す洗い替えを、手元のCLIから回すときの勘所

S3 への PUT をきっかけに Lambda で変換（ETL）して別のプレフィックスへ書き出すデータレイクで、変換処理を直したあとに過去分をすべて作り直したときのやり方。変換結果のパーティションの崩れを直すときと、S3 バケットキーを有効にしたときの2回行った。

## バケットキーを後から有効にしても、既存のオブジェクトは変わらない

SSE-KMS で暗号化したバケットは、オブジェクトを読み書きするたびに KMS を呼ぶので、データレイクのようにオブジェクトが多いと KMS の料金が想定より膨らむ。S3 バケットキーを有効にすると KMS の呼び出しが減るが、効くのは有効にしたあとに書いたオブジェクトだけで、既存のオブジェクトはそのまま残る（[既存オブジェクトに S3 バケットキーを使ってコストを下げる](https://aws.amazon.com/blogs/storage/reduce-encryption-costs-by-using-amazon-s3-bucket-keys-on-existing-objects/)、2026-11-29 確認）。変換後のデータは作り直せるので、コピーで暗号化し直す代わりに、ETL の洗い替えで全件を書き直した。

## 流し直しは、S3 イベントと同じ形のペイロードで Lambda を非同期に呼ぶ

変換用の Lambda は S3 の通知を受け取る作りなので、通知と同じ形の JSON を組み立てて、元データのキーごとに `--invocation-type Event` で呼んだ。非同期なので呼び出しはすぐ返り、同時実行は Lambda 側で増える。

```sh
aws s3 ls s3://example-bucket/raw/ --recursive | awk '{print $4}' > /tmp/raw.txt

n=0
while read -r key; do
  n=$((n + 1))
  payload="{\"Records\":[{\"s3\":{\"bucket\":{\"name\":\"example-bucket\"},\"object\":{\"key\":\"${key}\"}}}]}"
  aws lambda invoke --function-name example-etl \
    --invocation-type Event --cli-binary-format raw-in-base64-out \
    --payload "$payload" /dev/null > /dev/null &
  if [ $((n % 1000)) -eq 0 ]; then
    echo "${SECONDS}s ${n}" >> progress.log
    wait
  fi
done < /tmp/raw.txt
wait
```

1000 件ごとに `wait` して、バックグラウンドの CLI が際限なく増えないようにした。始める前に、上流から新しいデータが流れ込む処理（このときは DMS のタスク）を止め、作り直しの最中に新旧の結果が混ざらないようにした。

## 律速は Lambda ではなく、手元の AWS CLI の起動だった

1回の `aws` コマンドの起動に時間がかかるので、件数が多いと全体で12時間を超えた。ノート PC から回すと終わらないので、開発環境に CPU の多い EC2（16 vCPU 程度）を一時的に立て、そこから `nohup` で実行した。SSH が切れても止まらず、終わったら EC2 を消す。

実行が12時間を超えると、MFA 付きの一時認証情報が途中で切れる。セッションの有効期限を延ばせる取得方法（MFA で長めのセッションを発行するツール）を先に用意しておく。

## 途中で止めたら、出力側の一覧と突き合わせて残りだけを流す

中断して再開するときは、出力側のキーから元のキーを復元し、入力側の一覧との差分だけを流した。出力のキー名に日付のパスや連番が付く場合は、その部分を取り除いてから比べる。

```sh
aws s3 ls s3://example-bucket/masked/ --recursive | awk '{print $4}' \
  | sed -e 's|masked/||' -e 's|[0-9]\{4\}/[0-9]\{2\}/[0-9]\{2\}/||' -e 's|_0||' > /tmp/done.txt
sed 's|raw/||' /tmp/raw.txt > /tmp/raw_mod.txt
comm -13 <(sort -u /tmp/done.txt) <(sort -u /tmp/raw_mod.txt) | sed 's|^|raw/|' > /tmp/remaining.txt
```

テーブルを作る処理が「既に存在する」でエラーを出すが、洗い替えでは毎回出るので無視してよい、と手順書に書いておいた。知らない人が見ると中断してしまうためだ。
