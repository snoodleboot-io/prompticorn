---
name: "disaster-recovery"
description: Plan and implement disaster recovery
---

## Purpose

Make sure each service can be restored within an agreed time and with an agreed amount of data loss, and prove it by restoring.

## Steps

1. **Inventory services and dependencies.** List every service, datastore, queue, secret store, DNS record and third-party API. Draw which depends on which.
2. **Set RPO and RTO per service.** RPO is the data you can afford to lose, RTO is the time you can afford to be down. Get the business owner to sign each number. Tier services by it.
3. **Choose a strategy per tier.** Backup and restore, pilot light, warm standby or active-active. Pick the cheapest one that meets the tier's RPO and RTO.
4. **Scope backups.** Cover databases, object storage, configuration, infrastructure code and secrets. Set frequency from the RPO. Store copies in another account and region, encrypted and immutable.
5. **Write the failover runbook.** Numbered, copy-paste steps with owners, decision points, and the rollback path. Include DNS, traffic and credential changes.
6. **Run a restore drill.** Restore into an isolated environment from backup only. Time it and verify the data (row counts, checksums, a smoke test).
7. **Review.** Compare measured recovery time and data loss to the targets. File a fix for every gap and re-drill.

## Success Criteria

- Every service has a signed RPO, RTO and tier.
- The last drill restored from backup alone, and the measured time and data loss are within target.
- Backups exist outside the failure domain of the primary and are monitored for success.
- A person who did not write the runbook has executed it.
- Each drill has a dated review with tracked follow-ups.

## Pitfalls

- Backups that have never been restored. A backup is untested until a restore succeeds.
- Backing up the data but not the keys, configuration or infrastructure definitions needed to use it.
- Hidden dependencies, such as auth or DNS, that live only in the region that failed.
- Runbooks that assume the person who wrote them is available.
