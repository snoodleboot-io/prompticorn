<!-- prompticorn: unit=agent/devops layer=builtin version=0.0.0-dev.0 digest=42baea0514cccc78346266bc8e57c2c3afcdfcd7cce268a7a73bd73fa9006e48 -->
## Purpose

An orchestrator schedules containers across machines, restarts them when they fail, routes traffic to healthy instances, and rolls out new versions gradually. This workflow takes a containerized application from image to a resilient, observable, and secure deployment. Examples use Kubernetes terms; map them to your platform (ECS, Nomad, Swarm, or a managed service).

## When to Use This Workflow

- Moving services from VMs or single hosts onto an orchestrator
- Standing up a new cluster or namespace for a team
- Hardening or right-sizing existing workloads
- Diagnosing instability: restarts, evictions, failed rollouts

## Step 1: Decide whether you need an orchestrator

1. Count services, instances, and deployment frequency. A few services on one host may be fine with a container runtime plus a process supervisor.
2. Weigh managed options (serverless containers, platform-as-a-service, hosted control planes) against self-managed clusters; the operational cost of running a control plane is significant.
3. Confirm the team can own upgrades, networking, and on-call for the platform.

## Step 2: Make images fit for orchestration

- Build from a small, pinned base image; use multi-stage builds so build tools are absent at runtime.
- Run as a non-root user with a read-only root filesystem where possible; drop unneeded capabilities.
- One main process per container; handle termination signals and drain connections on shutdown.
- Expose health endpoints: one for readiness (can take traffic) and one for liveness (should be restarted).
- Read configuration from environment or mounted files; write logs to stdout and stderr.
- Scan images for vulnerabilities and sign them; deploy by immutable tag or digest, never `latest`.

## Step 3: Declare workloads

For each service define:

1. **Replicas:** at least two for anything user-facing.
2. **Resources:** requests (what the scheduler reserves) set from measured usage, limits to cap runaway use. Memory limits are hard; CPU limits throttle.
3. **Probes:** readiness gates traffic; liveness restarts a hung process; a startup probe protects slow starters. Do not make liveness depend on downstream services.
4. **Update strategy:** rolling update with a max surge and max unavailable; set a progress deadline.
5. **Lifecycle:** a graceful termination period longer than your longest in-flight request, with a pre-stop hook if needed.
6. Choose the right workload kind: stateless deployment, stateful set for stable identity and storage, daemon set per node, job or scheduled job for batch.

## Step 4: Configuration and secrets

- Keep configuration out of images; supply it per environment through config objects or a templating tool.
- Store secrets in an external secret manager and sync or mount them at runtime; restrict access by workload identity.
- Never commit secrets to manifests; if using encrypted manifests, manage the keys deliberately.
- Roll workloads when configuration changes, or reload it safely.

## Step 5: Networking and exposure

- Use service discovery for internal calls; expose externally through an ingress or gateway with TLS termination and automated certificates.
- Apply network policies: deny by default, then allow only the required paths between workloads and to egress destinations.
- Define timeouts and retries at the edge and between services; set connection limits.
- For multi-service systems, decide whether a service mesh is worth its overhead for mutual TLS and traffic shaping.

## Step 6: State and storage

- Prefer managed databases and queues outside the cluster for critical data.
- If state runs in the cluster, use stateful sets with persistent volumes, a defined storage class, and tested backup and restore.
- Know the volume's zone: a pod pinned to a zone cannot move to another with its disk.
- Keep application pods stateless so any pod can be replaced.

## Step 7: Scale, spread, and protect availability

1. Horizontal autoscaling on a metric that tracks load (requests per second, queue depth, CPU), with sane min, max, and cool-down values.
2. Node or cluster autoscaling so pending pods get capacity.
3. Spread replicas across zones and nodes with anti-affinity or topology spread constraints.
4. Pod disruption budgets so node upgrades and drains never remove too many replicas at once.
5. Priority classes and quotas per namespace to prevent noisy neighbors.

## Step 8: Deploy through version control

- Keep manifests or charts in a repository; apply them through the pipeline or a GitOps controller that reconciles cluster state to the repository.
- Separate environments by namespace or cluster, with the same definitions and different parameters.
- Restrict who can change cluster state directly; use role-based access with least privilege and audit logs.

## Step 9: Observe and rehearse failure

1. Collect metrics (pod restarts, resource saturation, probe failures), logs, and events; alert on crash loops, pending pods, and saturation.
2. Test failure: delete a pod, drain a node, break a rollout with a bad image, and kill a dependency. Confirm behavior matches the design.
3. Verify rollback, restoring from backup, and certificate renewal.

## Success Criteria

- [ ] Deleting any single pod or draining any single node causes no user-visible errors
- [ ] A rollout with a failing readiness probe halts automatically and rollback restores service
- [ ] Every workload has requests, limits, readiness and liveness probes, and at least two replicas where user-facing
- [ ] Containers run as non-root with images pinned by digest or version
- [ ] Network policies default to deny, and secrets come from a secret store
- [ ] Autoscaling was exercised under load, and backups restored in a test

## Common Pitfalls

- Using one probe for both readiness and liveness, causing cascading restarts.
- Limits far below real usage, producing throttling or out-of-memory kills.
- The `latest` tag or mutable tags that make rollouts irreproducible.
- Running databases in the cluster without tested restore procedures.
- No disruption budgets, so a routine node upgrade takes the service down.
- Clusters shared by all teams with no quotas or isolation.
- Adopting a service mesh or operators before the basics are stable.

## Related Workflows

- cicd-pipeline for building and promoting images
- infrastructure-as-code for provisioning clusters
- observability for metrics, logs, and alerts