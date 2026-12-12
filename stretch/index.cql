-- ai-generated: 100% - Codex mirrored the ticket schema in a vnode keyspace and added a demonstration index.
CREATE KEYSPACE IF NOT EXISTS gh_vnodes
  WITH replication = {'class': 'NetworkTopologyStrategy', 'replication_factor': 3}
  AND tablets = {'enabled': false};

CREATE TABLE IF NOT EXISTS gh_vnodes.events_by_ticket (
  ticket_id uuid,
  at timestamp,
  phase text,
  priority text,
  state text,
  PRIMARY KEY (ticket_id, at, phase)
) WITH CLUSTERING ORDER BY (at ASC, phase ASC);

CREATE INDEX IF NOT EXISTS ticket_state_idx ON gh_vnodes.events_by_ticket (state);
