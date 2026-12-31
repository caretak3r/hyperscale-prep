# Design: hyperscale GPU and agent platform (reference outline)

## Scope and SLOs

Assumptions: 120 clusters, 10,000 nodes, about 80,000 GPUs across training and inference. SLOs: 99.9% inference availability at the router; 99% of tier-1 requests TTFT <= 1 s; 99% of training jobs admitted <= 15 min; >= 97% of GPUs healthy.

## Numbers

Training: 16,000 GPUs in one job, 2,000 nodes. Inference: 300 tok/s per replica at the TTFT SLO. Storage: 20 PB checkpoint tier.

## Architecture

Cluster per fabric for training; small clusters for inference, each under the tested node limit. Global control plane for fleet GitOps, separate from workload clusters.

## Deep dive: scheduling and serving

Gang scheduling with topology awareness for training; llm-d routing with prefix-aware placement for inference.

## Operations and SLOs

Rollout rings with bake time and automatic halts; error-budget policy freezes features when the budget is exhausted.

## Security

Tier-0 control plane isolated; admission verifies signed images; workload identity; default-deny networking; weights in separate buckets with their own KMS keys; agent cells with no route to weights.

## Tradeoffs

Small clusters cost more control planes but limit blast radius and upgrade risk.
