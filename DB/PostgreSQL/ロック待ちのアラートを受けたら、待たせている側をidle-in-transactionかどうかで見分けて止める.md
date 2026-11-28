# ロック待ちのアラートを受けたら、待たせている側を idle in transaction かどうかで見分けて止める

PostgreSQL のロック待ちをログから検知するアラートを受けたときの切り分けの手順。待たされている側ではなく待たせている側を見ること、その状態によって放っておけば解けるかどうかが決まることを残す。

## 検知のしかた

`log_lock_waits = on` にしておくと、`deadlock_timeout`（既定 1 秒）を超えてロックを待ったセッションが `still waiting for` をログに出す。CloudWatch Logs のメトリクスフィルタでこの文字列を数え、5 分間に 1 回以上で鳴らした。

メトリクスフィルタから作ったこの種のアラームは、解消しても OK への戻りが通知されない形にしていたので、解けたかどうかは自分で確かめる。DDL を流すリリースの最中は、鳴っても想定のうちである。

## 待たされている側と待たせている側を突き合わせる

```sql
SELECT blocked.pid                       AS blocked_pid,
       now() - blocked.query_start       AS blocked_for,
       blocked.query                     AS blocked_query,
       blocking.pid                      AS blocking_pid,
       blocking.state                    AS blocking_state,
       now() - blocking.state_change     AS blocking_state_for,
       blocking.usename,
       blocking.application_name,
       blocking.query                    AS blocking_query
  FROM pg_stat_activity blocked
  JOIN pg_stat_activity blocking
    ON blocking.pid = ANY (pg_blocking_pids(blocked.pid))
 WHERE cardinality(pg_blocking_pids(blocked.pid)) > 0
 ORDER BY blocked_for DESC;
```

## 判断

| 待たせている側の state | 放っておくと | すること |
| --- | --- | --- |
| `active` | 重いクエリが終われば解ける | `blocked_for` が伸び続けていないかを数分おきに見る |
| `idle in transaction` | 自然には解けない | `idle_in_transaction_session_timeout` に達するまで残る。psql の閉じ忘れ、途中で止まったバッチ、作業者を当たる |

止めるのは `blocking_pid` のほうである。`blocked_pid` を止めても、ロックを握っている側は残る。まず `pg_cancel_backend(pid)` でクエリだけを取り消し、解けなければ `pg_terminate_backend(pid)` で接続ごと切る。接続を切ると、そのセッションの未コミットの変更はロールバックされる。
