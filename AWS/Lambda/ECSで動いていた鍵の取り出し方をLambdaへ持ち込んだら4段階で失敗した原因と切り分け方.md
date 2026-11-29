# ECSで動いていた鍵の取り出し方をLambdaへ持ち込んだら4段階で失敗した原因と切り分け方

DB の項目を復号する Java の Lambda（SQS から起動）で、鍵の取り出し方を「DB から読む」から「暗号化済みのデータキーを環境変数から受け取り、KMS で復号する」に替えた。同じ共通モジュールを使う ECS のサービスでは動いていた方式だったが、Lambda では失敗が4回続いた。原因の順番と、切り分けに効いたやり方を残す。

## 共通モジュールを新旧の組み合わせで差し替えて、壊れた場所を絞った

変更は、共通処理・鍵管理・業務処理の3つのモジュールにまたがっていた。さらに、依存を1つに固めた fat jar をやめ、通常の jar と依存ライブラリに分ける変更も同時に入っていた。

そこで3つのモジュールを新旧の組み合わせで差し替えてデプロイし、どの組み合わせで壊れるかを見た。全部旧版なら動き、鍵管理だけを新版にすると壊れたので、鍵管理の変更に絞れた。変更が同時にいくつも入ったときは、この差し替えが速かった。

## 失敗の順番と原因

| 順 | 出たエラー | 原因 | 直し方 |
| --- | --- | --- | --- |
| 1 | `NoClassDefFoundError: software.amazon.awssdk.services.kms.model.KmsException` | 新しい鍵管理のコードは AWS SDK for Java v2 の KMS を使っていた。fat jar をやめたことで、鍵管理モジュールが抱えていた v2 の KMS が Lambda のパッケージから消え、クラスパスには v1 の KMS しか残っていなかった。v1（`com.amazonaws`）と v2（`software.amazon.awssdk`）はパッケージもアーティファクトも別なので、v1 があっても v2 のクラスは見つからない | Lambda の pom に v2 の KMS の依存を足す |
| 2 | 復号の失敗（汎用のエラー） | 鍵の取り出し元を DB から環境変数に変えたのに、Lambda に環境変数を足していなかった | 環境変数を足す |
| 3 | `Illegal base64 character 3a` | `3a` はコロン。環境変数に、ECS のタスク定義と同じ「シークレットの ARN と JSON のキー名」（`arn:aws:secretsmanager:...:secret:名前:キー名::`）を入れていた。ECS はこの書き方を見て、コンテナの起動時にシークレットの値を環境変数に入れる。Lambda の環境変数にはこの仕組みが無く、ARN の文字列がそのまま渡って Base64 として読まれた | Lambda では、環境変数にはシークレットの名前だけを置き、コードの中で Secrets Manager から値を読む形に直す |
| 4 | `kms:Decrypt` の AccessDenied（no resource-based policy allows the kms:Decrypt action） | 実行ロールの IAM ポリシーには許可があったが、KMS キーのキーポリシーがそのロールを許していなかった | キーポリシー側でロールを許可してもらう |

ECS のタスク定義の `secrets` は、`valueFrom` にシークレットの ARN と JSON のキー名を書くと、コンテナの起動時にその値を環境変数に入れる（[Pass Secrets Manager secrets through Amazon ECS environment variables](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)）。この注入は ECS の機能なので、同じ値を Lambda の環境変数に書いても展開されない。

KMS キーは、キーポリシーが許していなければ、IAM ポリシーで許可しても効かない。既定のキーポリシーはアカウントの IAM ポリシーを有効にする文を含むが、それを持たないキーでは、キーポリシーに許可を書く必要がある（[Key policies in AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html)、いずれも 2026-11-28 確認）。

## コードの問題と権限の問題を分けるための一時的な形

4番目を待つ間、KMS で暗号化した値そのものを Lambda の環境変数に直接入れて動かし、コードの問題が残っていないかを先に確かめた。権限が通れば動く状態にしてから、権限の担当に依頼した。この一時的な形は切り分けのためだけに使い、最終的には、シークレットの名前を環境変数に置き、コードで Secrets Manager から読む形に戻す。

## 移すときに確かめること

- ECS の注入機能に頼った設定（環境変数にシークレットの ARN を書く形）は、Lambda ではそのまま使えない
- fat jar をやめると、推移的に入っていた依存が落ちる。デプロイするパッケージのクラスパスを一覧にして、使う SDK の版がそろっているかを見る
- KMS の AccessDenied は、実行ロールの IAM ポリシーと、キーのキーポリシーの両方を見る
