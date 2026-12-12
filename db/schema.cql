-- ai-generated: 100% - Codex implemented the query-first CQL schema for the three Lab 7 access patterns.
CREATE KEYSPACE IF NOT EXISTS gh
  WITH replication = {'class': 'NetworkTopologyStrategy', 'replication_factor': 3};

CREATE TABLE IF NOT EXISTS gh.events_by_repo (
  repo text,
  day date,
  bucket int,
  created_at timestamp,
  event_id bigint,
  PRIMARY KEY ((repo, day, bucket), created_at, event_id)
) WITH CLUSTERING ORDER BY (created_at DESC, event_id ASC);

CREATE TABLE IF NOT EXISTS gh.events_by_actor (
  actor text,
  day date,
  bucket int,
  created_at timestamp,
  event_id bigint,
  PRIMARY KEY ((actor, day, bucket), created_at, event_id)
) WITH CLUSTERING ORDER BY (created_at DESC, event_id ASC);

CREATE TABLE IF NOT EXISTS gh.events_by_ticket (
  ticket_id uuid,
  at timestamp,
  phase text,
  priority text,
  state text,
  PRIMARY KEY (ticket_id, at, phase)
) WITH CLUSTERING ORDER BY (at ASC, phase ASC);
