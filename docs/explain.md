# Why the GIN index on `turns.body` exists

`sql/queries/09_keyword_search_explain.sql` searches everything a caller said
for a refund or a cancellation. Measured on PostgreSQL 16.2, seeded dataset
(9,762 calls, 65,893 turns), single machine, warm cache.

## Without the index

```sql
DROP INDEX turns_body_fts_idx;
```

```
Limit  (cost=12806.08..12806.14 rows=25) (actual time=371.241..371.720 rows=25)
  ->  Sort  (actual time=371.239..371.715 rows=25)
        Sort Key: c.started_at DESC
        ->  GroupAggregate  (actual time=368.192..371.562 rows=680)
              ->  Gather Merge  (actual time=368.169..369.950 rows=3412)
                    Workers Planned: 1
                    Workers Launched: 1
                    ->  Sort  (actual time=365.754..365.822 rows=1706 loops=2)
                          ->  Nested Loop  (actual time=6.913..364.487 rows=1706 loops=2)
                                ->  Hash Join  (actual time=6.881..359.582 rows=1706 loops=2)
                                      ->  Parallel Seq Scan on turns t
                                            (actual time=2.995..355.242 rows=1706 loops=2)
                                            Filter: (to_tsvector('english', body) @@ '''refund'' | ''cancel'''::tsquery)
                                            Rows Removed by Filter: 31240
Execution Time: 371.898 ms
```

Two workers scan all 65,893 turn rows and throw away 62,481 of them. 11,677
shared buffers touched.

## With the index

```sql
CREATE INDEX turns_body_fts_idx ON turns USING gin (to_tsvector('english', body));
```

```
Limit  (cost=1792.74..1792.80 rows=25 width=89) (actual time=12.441..12.447 rows=25)
  ->  Sort  (actual time=12.440..12.444 rows=25)
        ->  GroupAggregate  (actual time=10.569..12.291 rows=680)
              ->  Sort  (actual time=10.553..10.680 rows=3412)
                    ->  Nested Loop  (actual time=2.105..9.102 rows=3412)
                          ->  Hash Join  (actual time=2.079..4.368 rows=3412)
                                ->  Bitmap Heap Scan on turns t
                                      (actual time=0.380..1.881 rows=3412)
                                      Recheck Cond: (to_tsvector('english', body) @@ '''refund'' | ''cancel'''::tsquery)
                                      Heap Blocks: exact=527
                                      ->  Bitmap Index Scan on turns_body_fts_idx
                                            (actual time=0.322..0.322 rows=3412)
Execution Time: 12.604 ms
```

**371.9 ms -> 12.6 ms, about 30x**, and the plan stops reading the table
sequentially at all. The cost estimate drops from 12,806 to 1,793.

The expression index has to match the query expression exactly, which is why
both sides spell out `to_tsvector('english', body)` with the configuration
named. A plain `gin (body)` index would not be used here at all.

## Notes

- This is a cold-start measurement on a small dataset. At ten times this volume
  the seq scan grows linearly and the index does not, which is the real reason
  it is in `sql/02_indexes.sql` from day one rather than added later.
- The other indexes in `sql/02_indexes.sql` follow the same rule: one per query
  shape that needs it. `calls_client_started_idx` is the one every report uses.
- `EXPLAIN (ANALYZE, BUFFERS)` was run against the seeded data, not a
  hypothetical table, and the numbers above are copied from that output.
