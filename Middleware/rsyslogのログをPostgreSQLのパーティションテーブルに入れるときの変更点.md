# rsyslog の標準スキーマを PostgreSQL のパーティションテーブルにするときに変える点

rsyslog の `ompgsql` で PostgreSQL にログを集めるとき、同梱の `pgsql-createDB.sql` をそのまま使うと日付でパーティション分割できない。パーティション化とあわせて直した点と、書き込み用ロールに必要な権限を残す。

（2020-02 時点のメモ。PostgreSQL 11、rsyslog 同梱のスキーマ。）

## 主キーにパーティションキーを含める

標準の `ID serial not null primary key` のままではパーティションテーブルにできない。パーティションキーを主キーに含める必要があるため、主キーは後から複合で付ける。

```sql
CREATE TABLE SystemEvents (
    ID serial not null,
    -- 以下は標準のカラム定義のまま
    DeviceReportedTime timestamp without time zone NULL
    -- ...
) PARTITION BY RANGE (DeviceReportedTime);

ALTER TABLE SystemEvents ADD PRIMARY KEY (id, DeviceReportedTime);

-- どの日付にも当てはまらない行の受け皿
CREATE TABLE SystemEvents_default PARTITION OF SystemEvents DEFAULT;
```

## 書き込み用ロールにはシーケンスへの UPDATE も要る

書き込み用ロールには、`systemevents` への `INSERT` と、`systemevents_id_seq` への `UPDATE` だけを与えた。シーケンスへの権限を忘れると、rsyslog が INSERT で失敗する。
