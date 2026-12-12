<!-- ai-generated: 100% - Codex documented the real before-and-after CQL output from the local ring. -->
# Secondary index and its view

The vnode keyspace contains a copy of the ticket table. The `state` index demonstrates lookup by a non-key column. The primary ticket timeline still reads by `ticket_id`. Indexing a low-cardinality state globally can concentrate a large workload, so this demonstration does not make state an access path for the graded model.

Before applying the index:

```text
SELECT keyspace_name, view_name, base_table_name FROM system_schema.views WHERE keyspace_name = 'gh_vnodes'

 keyspace_name | view_name | base_table_name
---------------+-----------+-----------------

(0 rows)
```

After applying `stretch/index.cql` with `cqlsh -f`:

```text
SELECT keyspace_name, view_name, base_table_name FROM system_schema.views WHERE keyspace_name = 'gh_vnodes'

 keyspace_name | view_name              | base_table_name
---------------+------------------------+------------------
     gh_vnodes | ticket_state_idx_index | events_by_ticket

(1 rows)
```

The new metadata row names the generated view and its base table, showing how ScyllaDB represents this secondary index.
