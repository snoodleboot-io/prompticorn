---
name: "container-orchestration"
description: Orchestrate containerized applications
---

## Purpose

Run containerized workloads on an orchestrator (Kubernetes, Nomad, ECS, or similar) so they self-heal, scale, and update without downtime.

## Steps

1. **Confirm the need.** Check whether a managed platform or single host with a process supervisor is enough before adopting a cluster.
2. **Prepare images.** Small, pinned base, non-root user, one process, health endpoints, configuration from the environment, logs to stdout.
3. **Declare each workload.** Replicas, resource requests and limits, readiness and liveness probes, and a rolling update policy.
4. **Wire config and secrets.** Separate configuration from images; mount secrets from a secret store, never bake them in.
5. **Set networking.** Internal service discovery, an ingress or load balancer with TLS, and network policies that default to deny.
6. **Handle state deliberately.** Use managed data services or persistent volumes with backup; keep application pods stateless.
7. **Scale and spread.** Autoscaling on a real metric, anti-affinity across zones, disruption budgets.
8. **Deploy and watch.** Apply manifests from version control, observe rollout, and verify rollback.

## Success Criteria

- Killing a pod or node causes no user-visible outage.
- A rollout of a broken image halts on failing readiness and can be rolled back.
- Every workload has resource requests, limits, and probes.
- No secret appears in an image, manifest, or log.

## Pitfalls

- Missing or equal-to-liveness readiness probes causing restart storms or traffic to cold pods.
- No resource limits, so one workload starves its neighbors.
- Running as root with a writable root filesystem.
- Treating the cluster as the unit of backup rather than the data.
