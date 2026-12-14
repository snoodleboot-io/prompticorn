---
name: "database-selection"
description: Choose appropriate data storage
---

## Purpose

Choose a data store from the access patterns and guarantees the data needs, and record why.

## Steps

1. **Describe the data.** Entities, relationships, size now and in three years, and growth rate.
2. **List access patterns.** The top queries and writes with read-to-write ratio, latency target, and consistency need.
3. **Set the guarantees.** Transactions across records, durability, availability, recovery point and time objectives, and residency rules.
4. **Shortlist by model.** Relational for joins and transactions, document for aggregate-shaped records, key-value for lookups, wide-column or time-series for massive append, search or graph for specialized queries.
5. **Prefer boring and managed.** Start with what the team can operate; weigh managed offerings against self-hosting.
6. **Test with real shapes.** Load representative data and run the real queries and write rate on the top two candidates.
7. **Decide and record.** Write the decision with the alternatives rejected, and the trigger that would reopen it.

## Success Criteria

- Every top access pattern is served by the choice with measured latency within target.
- Backup, restore, and failover were exercised on the chosen store.
- Cost at projected scale is estimated.
- The decision record names the rejected options and why.

## Pitfalls

- Choosing for scale you do not have while giving up transactions you do need.
- One store forced to serve search, analytics, and transactions.
- Selecting by benchmark marketing rather than your own queries.
- Ignoring the team's ability to operate it.
