<!-- prompticorn: unit=agent/incident layer=builtin version=0.0.0-dev.0 digest=243935be7b6b7619677e06a234806d3d6ced70e7d5f3d740ff1d5045db2f0e96 -->
## Purpose

Disaster recovery turns "we have backups" into a measured claim: this service returns within X minutes, losing at most Y minutes of data. This workflow takes a system from an unknown recovery posture to a drilled, documented one.

## When to Use This Workflow

- A new service is going to production.
- Nobody can state the RPO or RTO of an existing service.
- A region, vendor or datastore changes.
- An audit or customer contract requires recovery evidence.
- A drill or real incident exposed a gap.

## Phase 1: Map what you are protecting

1. List every service and every stateful component: databases, caches that cannot be rebuilt, queues, object stores, search indexes, secret stores, certificates, DNS zones.
2. Record dependencies in both directions. Ask what each service needs to start (identity provider, config service, container registry, DNS, license server) and who depends on it.
3. Mark the dependencies that live in the same failure domain (region, account, provider) as the service. These are your single points of failure.
4. Note data that can be regenerated from another source. It needs a rebuild plan, not a backup.

Checkpoint: a dependency map exists and every stateful component has an owner.

## Phase 2: Set recovery objectives

1. For each service, ask the business owner two questions: how much data can we lose, and how long can we be down? Record them as RPO and RTO in minutes or hours.
2. Put services into tiers, for example tier 0 (identity, networking, secrets), tier 1 (revenue paths), tier 2 (internal tools). Tier 0 recovers first because everything else needs it.
3. Derive the recovery order from the dependency map. A service cannot be recovered before what it depends on.
4. Get each number approved. An RPO or RTO nobody signed is a guess.

Checkpoint: a table of service, tier, RPO, RTO, owner and recovery order.

## Phase 3: Choose a strategy per tier

| Strategy | Typical RTO | Typical RPO | Cost |
|----------|-------------|-------------|------|
| Backup and restore | hours | backup interval | lowest |
| Pilot light (data replicated, compute off) | tens of minutes | seconds to minutes | low |
| Warm standby (scaled-down copy running) | minutes | seconds | medium |
| Active-active | near zero | near zero | highest |

- Choose the cheapest strategy whose RTO and RPO fit the tier. If none fits, the objective or the budget must change, and that is a conversation to have now.
- Replication is not backup. A replica copies a bad delete or corruption within seconds, so keep point-in-time recovery or versioned backups as well.
- Define what "disaster" covers: a single node, a zone, a region, an account compromise, ransomware, operator error. Each may need a different response.

## Phase 4: Implement backups and replication

1. Set backup frequency from the RPO. A one-hour RPO cannot be met by a nightly job.
2. Cover everything needed to run, not just rows: database dumps or snapshots, object storage versions, configuration, infrastructure code, container images, encryption keys and secrets.
3. Copy backups to a different account and region. Make them immutable or write-once so a compromised credential cannot delete them.
4. Encrypt backups and store the keys separately, with their own recovery path.
5. Alert on backup failure, on missing backups (no job ran) and on backup size dropping sharply.
6. Set retention from compliance needs and from how long corruption may go unnoticed.

## Phase 5: Write the failover runbook

1. Write numbered steps that a tired on-call engineer can follow. Give exact commands or console paths, expected output and the owner of each step.
2. Include the decision points: who declares a disaster, what evidence is required, and the criteria for failing over versus waiting.
3. Cover traffic and identity: DNS or load balancer changes, certificate availability, credential rotation, and how clients find the recovered service.
4. Cover failback. Returning to the primary is often riskier than leaving it, so decide how data written during failover is reconciled.
5. Include communication: status page, internal channel, customer notice, and who sends them.
6. Keep the runbook where it is reachable when your main systems are down.

## Phase 6: Drill

1. Start with a tabletop walkthrough to find missing steps cheaply.
2. Then perform a real restore into an isolated environment using only the backups and the runbook. Do not use the live system's credentials or tooling that would not survive the disaster.
3. Time each phase. Record when the clock started and when the service passed its smoke test.
4. Verify the data. Compare row counts or checksums against the source, confirm the newest record present and calculate the actual data loss against the RPO.
5. Run an application-level check, such as a login and a representative transaction, not only a "process is up" check.
6. Escalate over time: single datastore, then a tier, then a full regional failover in a game day.

## Phase 7: Review and repeat

1. Hold a blameless review within a week. Compare measured RTO and RPO with targets.
2. File an issue with an owner and a date for every gap, including documentation errors found mid-drill.
3. Update the runbook and dependency map, then re-drill the parts that failed.
4. Schedule drills (at least yearly for tier 0 and tier 1, and after any major change) and track them as work, not goodwill.

## Success Criteria

- Each service has a tier, a signed RPO and RTO, and a named owner.
- The most recent restore used only backups and the runbook, and measured recovery time and data loss are within target.
- Backups are stored in a separate account and region, encrypted and immutable, with failure alerts.
- The runbook was executed by someone other than its author and was corrected afterwards.
- Every drill produced a review with tracked follow-ups, and the next drill is scheduled.

## Common Pitfalls

- Treating replication as backup, then replicating a corruption or deletion everywhere.
- Never restoring. Corrupt, incomplete or unreadable backups are discovered during the real event.
- Backing up data but not the encryption keys, secrets, schema migrations or infrastructure definitions.
- Recovery tooling, runbooks or the identity provider that sit in the failed region.
- RTO that counts only the restore and ignores detection, decision, DNS propagation and verification.
- One RPO and RTO for everything, which overspends on low tiers and underprotects high ones.
- Skipping failback planning, leaving the team stuck on a degraded standby.

## Related

Pair with incident response for declaring and running a real event, and with infrastructure-as-code so the environment can be rebuilt from definitions.