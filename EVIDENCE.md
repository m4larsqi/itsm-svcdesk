---
lab7_ai_draft:
  source: instructor
  verdict: refuted
  slice: practice
  slice_sha256: fd55ad9aaebfb382484d237f4bd49165ab0fcc35b466052f3db4cd7bb586c901
  scylla_yaml_sha256: 5806b13274cf2500f400e389d3280996e4797d7a83131a08925d5a6522f92766
  reason: "After flush, all three replicas listed 10,792 rows for github-actions[bot] in instructor.events_by_actor."
lab7_stress:
  image: scylladb/cassandra-stress:3.21.1
  command: "write n=35000 cl=QUORUM -schema \"replication(strategy=NetworkTopologyStrategy,replication_factor=3)\" -rate threads=32 fixed=1000/s -node 172.28.70.11 -mode native cql3"
  op_rate: 976
  p99_ms: 1.7
  p999_ms: 13.3
  max_ms: 53.7
---
<!-- ai-generated: 100% - Codex documented the local ScyllaDB experiments and the query-first model. -->
# Lab 7 evidence

## AI draft

I used the course's instructor draft, copied unchanged to `db/ai-model-proposal.cql` before designing the final model. It puts every event for one actor or repository in a single partition and clusters by timestamp and event ID. ScyllaDB applied all three statements and loaded the full slice into both tables. After flushing, each replica recorded 10,792 rows in the bot's actor partition. At 714,264 bytes it was under the size limit, but the row count alone exceeded the 1,000-row threshold, refuting the draft. The graded bounds of 12,000 actor events and 1,500 repository events can both exceed that threshold in an unbucketed design. The final model retains the time and event ID clustering columns, with a different partition key to distribute entries.

## Guardrails

```text
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT keyspace_name, table_name, partition_key, rows, partition_size FROM system.large_partitions WHERE keyspace_name = 'instructor' AND table_name = 'events_by_actor';"

 keyspace_name | table_name | partition_key | rows | partition_size
---------------+------------+---------------+------+----------------


(0 rows)

$ docker compose -f ring/compose.yml exec -T n1 nodetool flush instructor
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT keyspace_name, table_name, partition_key, rows, partition_size FROM system.large_partitions WHERE keyspace_name = 'instructor' AND table_name = 'events_by_actor';"

 keyspace_name | table_name      | partition_key       | rows  | partition_size
---------------+-----------------+---------------------+-------+----------------
    instructor | events_by_actor | github-actions[bot] | 10792 |         714264

(1 rows)
```

The empty pre-flush result reflects how the database records large partitions as it writes SSTables. The row count is the number of events in the actor partition on that replica, so it must not be multiplied by three. Replication factor 3 puts a replica on every node, and the same query after the flush reported the partition on both other nodes.

The final model was loaded with `itsmlab load 7`, which read the bucket counts from `db/model.yaml`. After the same flush, `itsmlab guardrails 7` reported zero records on n1, n2 and n3. This covered both GH Archive tables and the ticket table.

## Model

`repo_events` and `actor_events` return event IDs in the half-open interval `[from_ts, to_ts)`. Each query supplies the entity and UTC day, lists its buckets with `IN`, and filters the first clustering column with a bounded time range. `ticket_events` returns the complete lifecycle by exact ticket ID. All three are single queries using their table's key. Event ID breaks timestamp ties between GH events. In the service-desk stream, the key `(ticket_id, at, phase)` preserves distinct phases recorded at the same instant.

| Table | Partition key | Clustering columns | Buckets | Sizing at the published bound |
|---|---|---|---:|---|
| `events_by_repo` | `(repo, day, bucket)` | `created_at, event_id` | 8 | `1500 / 8 = 187.5` rows on average, with about 12.8 rows of standard deviation |
| `events_by_actor` | `(actor, day, bucket)` | `created_at, event_id` | 48 | `12000 / 48 = 250` rows on average, with about 15.6 rows of standard deviation |
| `events_by_ticket` | `ticket_id` | `at, phase` | 1 | At most four lifecycle events per ticket in the Lab 2 stream |

Assuming roughly uniform event IDs modulo the bucket count, six standard deviations put repository and actor bucket sizes near 264 and 344, respectively, versus the 1,000-row threshold. This is sizing headroom, since skew in IDs could change the distribution. The actual practice maxima were 70 and 255. The day key separates history across days but cannot split a burst within one day. The read cost is up to eight repository or 48 actor partitions for each logical query. Each partition stores scalar keys and avoids accumulating a collection. The 15-minute loading bound is the basis for the sizing; retaining much more traffic in one day would warrant remeasuring the maximum per partition.

I created a synthetic ticket on the existing svcdesk API and drove it through acknowledgment, resolution and closure. The Lab 2 endpoint returned four events, and the Lab 7 loader and the ticket query returned the same four phases in time order.

## CAP

```text
$ docker compose -f ring/compose.yml stop n2 n3
 Container itsm-lab7-n3-1  Stopping
 Container itsm-lab7-n2-1  Stopping
 Container itsm-lab7-n3-1  Stopped
 Container itsm-lab7-n2-1  Stopped
$ docker compose -f ring/compose.yml exec -T n1 nodetool status
Datacenter: datacenter1
=======================
Status=Up/Down/eXcluded
|/ State=Normal/Leaving/Joining/Moving
-- Address      Load      Tokens Owns Host ID                              Rack
UN 172.28.70.11 12.81 MiB 256    ?    d37c59fc-5417-43e4-a59d-dfa6cd5ba25f rack1
DN 172.28.70.12 12.80 MiB 256    ?    340cc010-07cc-417b-8aaa-7b1563cd58cf rack1
DN 172.28.70.13 12.85 MiB 256    ?    165432fa-20fa-4603-abea-e05ce2c767a9 rack1

Note: Non-system keyspaces don't have the same replication settings, effective ownership information is meaningless
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "CONSISTENCY ONE; SELECT event_id FROM gh.events_by_actor WHERE actor = 'github-actions[bot]' AND day = '2025-01-15' AND bucket IN (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47) AND created_at >= '2025-01-15 15:00:00+0000' AND created_at < '2025-01-15 15:00:02+0000';"
Consistency level set to ONE.

 event_id
-------------
 45588038448
 45588039128
 45588038220
 45588038655
 45588038325
 45588038902
 45588038808
 45588038284
 45588038670
 45588038096
 45588038097
 45588038818
 45588039013
 45588038776
 45588038824
 45588039065
 45588038153
 45588038682
 45588039114
 45588038539
 45588038155

(21 rows)
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "CONSISTENCY QUORUM; SELECT event_id FROM gh.events_by_actor WHERE actor = 'github-actions[bot]' AND day = '2025-01-15' AND bucket IN (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47) AND created_at >= '2025-01-15 15:00:00+0000' AND created_at < '2025-01-15 15:00:02+0000';"
<stdin>:1:NoHostAvailable: ('Unable to complete the operation against any hosts', {<Host: 172.28.70.11:9042 datacenter1>: Unavailable('Error from server: code=1000 [Unavailable exception] message="Cannot achieve consistency level for cl QUORUM. Requires 2, alive 1" info={\'consistency\': \'QUORUM\', \'required_replicas\': 2, \'alive_replicas\': 1}')})
Consistency level set to QUORUM.
$ docker compose -f ring/compose.yml exec -T n1 cqlsh --request-timeout=90 -e "CREATE TABLE gh.cap_probe (pk int PRIMARY KEY);"
<stdin>:1:NoHostAvailable: ('Unable to complete the operation against any hosts', {<Host: 172.28.70.11:9042 datacenter1>: <Error from server: code=0000 [Server error] message="group [1531d1e0-f627-11f1-91e4-4f6dff8cadf9] raft operation [read_barrier] timed out, there is no raft quorum, total voters count 3, alive voters count 1, dead voters [165432fa-20fa-4603-abea-e05ce2c767a9,340cc010-07cc-417b-8aaa-7b1563cd58cf]">})
$ docker compose -f ring/compose.yml start n2 n3
 Container itsm-lab7-n1-1  Waiting
 Container itsm-lab7-n1-1  Waiting
 Container itsm-lab7-n1-1  Healthy
 Container itsm-lab7-n1-1  Healthy
 Container itsm-lab7-n3-1  Starting
 Container itsm-lab7-n2-1  Starting
 Container itsm-lab7-n3-1  Started
 Container itsm-lab7-n2-1  Started
$ docker compose -f ring/compose.yml exec -T n1 nodetool status
Datacenter: datacenter1
=======================
Status=Up/Down/eXcluded
|/ State=Normal/Leaving/Joining/Moving
-- Address      Load      Tokens Owns Host ID                              Rack
UN 172.28.70.11 12.81 MiB 256    ?    d37c59fc-5417-43e4-a59d-dfa6cd5ba25f rack1
UN 172.28.70.12 12.80 MiB 256    ?    340cc010-07cc-417b-8aaa-7b1563cd58cf rack1
UN 172.28.70.13 12.85 MiB 256    ?    165432fa-20fa-4603-abea-e05ce2c767a9 rack1

Note: Non-system keyspaces don't have the same replication settings, effective ownership information is meaningless
```

With replication factor 3, ONE needs one live replica. The surviving node could answer the same actor query from its local data. QUORUM needs two replicas, so that read was refused immediately when the coordinator knew only one was alive. The schema operation needed a majority of the three Raft voters. The server waited for that majority and reported the failed read barrier. Giving cqlsh 90 seconds preserved that server-side answer. The data plane can serve a weaker consistency level during this outage, while the control plane cannot commit a schema change. After restart, all three nodes reported UN again.

## Stress

```text
$ docker run --rm --network itsm-lab7_ring scylladb/cassandra-stress:3.21.1 write n=35000 cl=QUORUM -schema "replication(strategy=NetworkTopologyStrategy,replication_factor=3)" -rate threads=32 fixed=1000/s -node 172.28.70.11 -mode native cql3

Results:
Op rate                   :      976 op/s  [WRITE: 976 op/s]
Partition rate            :      976 pk/s  [WRITE: 976 pk/s]
Row rate                  :      976 row/s [WRITE: 976 row/s]
Latency mean              :    0.6 ms [WRITE: 0.6 ms]
Latency median            :    0.5 ms [WRITE: 0.5 ms]
Latency 95th percentile   :    0.7 ms [WRITE: 0.7 ms]
Latency 99th percentile   :    1.7 ms [WRITE: 1.7 ms]
Latency 99.9th percentile :   13.3 ms [WRITE: 13.3 ms]
Latency max               :   53.7 ms [WRITE: 53.7 ms]
```

The run completed 35,000 measured writes with zero errors. Throughput was 976 ops/s against the offered 1,000 ops/s. The p99 of 1.7 ms describes the cutoff for most requests. The p99.9 of 13.3 ms and the single maximum of 53.7 ms show a much slower tail. The worst spike appeared around the twelfth second and subsided in later intervals. A write waits for two of the three replicas to acknowledge, so a queue at the coordinator or delayed replica acknowledgements can widen that tail. The summary records the delay without tracing it to one component. With fixed-rate scheduling, time is measured from the intended start of each operation, so a pause counts as queueing delay for scheduled writes. A closed-loop run would send fewer requests during that pause and could understate its effect.
