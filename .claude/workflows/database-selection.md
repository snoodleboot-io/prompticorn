<!-- prompticorn: unit=agent/data layer=builtin version=0.0.0-dev.0 digest=35de842e1af71921502828eaec28dfd64d1a053b8b505d499d4b74b3df65e0f5 -->
## Purpose

Data stores are expensive to change once data and code depend on them. The right choice follows from what you read and write, what guarantees you must provide, and what your team can run. This workflow produces a justified, tested choice and a record of it.

## When to Use This Workflow

- Starting a service that needs persistent storage
- A current store no longer fits load, shape, or cost
- Adding a second store for a new access pattern (search, analytics, cache)
- Evaluating a managed service against self-hosting

## Step 1: Describe the data

1. Identify entities and how they relate. Heavily interrelated data with integrity rules points to relational; self-contained aggregates read as a unit suit documents.
2. Estimate volume today, in one year, and in three, along with record size and growth rate.
3. Note data lifecycle: retention, archival, deletion obligations, and sensitivity classification.
4. Identify schema stability: fixed, or varying per record.

## Step 2: Enumerate access patterns

List the actual operations, not generic needs. For each, record:

- Read or write, and frequency per second at peak
- Query shape: by key, by range, by secondary attribute, join, full text, aggregate, graph traversal
- Latency target (p95/p99) and result size
- Consistency requirement: must a read see the latest write?
- Transaction scope: single record, or several records atomically

Design follows queries. A store that cannot serve the top patterns efficiently is out, regardless of other merits.

## Step 3: State the guarantees

| Dimension | Question |
|-----------|----------|
| Consistency | Strong, or is eventual acceptable, and where? |
| Transactions | Multi-record ACID needed? Across partitions or regions? |
| Durability | What loss, if any, is tolerable? |
| Availability | Target uptime; tolerance for failover pauses |
| Recovery | Recovery point and time objectives |
| Geography | Residency limits, multi-region reads or writes |

Remember the trade-offs: distributing data forces choices between consistency, availability, and latency.

## Step 4: Shortlist by data model

- **Relational:** flexible queries, joins, constraints, mature transactions. The default for most business systems.
- **Document:** aggregates stored and fetched whole; flexible schema; weaker for cross-document joins.
- **Key-value:** very fast lookups by key; limited query ability.
- **Wide-column:** huge write volume and known partitioned access patterns; query flexibility is limited by key design.
- **Time-series:** append-heavy, time-ranged data with downsampling and retention.
- **Search index:** relevance, text, and faceting; usually a derived copy, not a source of truth.
- **Graph:** deep relationship traversal.
- **Analytical column store:** scans and aggregates over large data; not for transactional updates.

Many systems use one primary store plus derived stores. Avoid forcing one engine to do everything, and avoid adding engines without a pattern that needs them.

## Step 5: Weigh operations and cost

- Can the team run, monitor, upgrade, and restore it? Operating a data store is a permanent duty.
- Managed offerings trade control and cost for backups, patching, and failover handled for you.
- Check ecosystem: drivers for your languages, migration tooling, observability, and community or vendor support.
- Estimate cost at projected scale including storage, throughput, replicas, backups, and egress.
- Assess lock-in: standard protocols and portability versus proprietary features.

## Step 6: Validate with evidence

1. Pick the top two candidates.
2. Load representative data volume and distribution, including skew and large records.
3. Run the real queries and write mix at projected peak, plus a failure test (kill a node, fail over).
4. Measure latency percentiles, throughput, resource use, and operational effort.
5. Test backup and restore end to end and time it against the recovery objective.
6. Check schema change and migration handling.

## Step 7: Decide and record

Write a short decision record: requirements, access patterns, options considered with the main reason each was rejected, the choice, expected costs, and the signals that would trigger reevaluation (for example, a growth threshold or new query type). Plan the migration path and partitioning or sharding keys early, since they are hard to change.

## Success Criteria

- [ ] Each top access pattern has measured latency within its target on the chosen store
- [ ] Transaction and consistency needs are met without workarounds
- [ ] Backup restore and failover were tested and met recovery objectives
- [ ] Projected cost at three-year scale is estimated and accepted
- [ ] The team has an owner and runbook for operating it
- [ ] A decision record lists alternatives and reevaluation triggers

## Common Pitfalls

- Picking a trendy engine for scale you may never reach, then reimplementing joins and transactions in application code.
- Denormalizing or sharding early without a measured need.
- Choosing a partition key that creates hot spots.
- Benchmarking with toy data or the wrong query mix.
- Treating a search or cache store as the system of record.
- Underestimating operations: upgrades, backups, and capacity planning.

## Related Workflows

- data-model for designing the schema once the store is chosen
- schema-migration for evolving it safely
- caching-strategy when reads, not storage, are the bottleneck