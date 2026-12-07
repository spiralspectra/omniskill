# Temporal Identity QA & Retake Triage — `TID-AUTO-C994C74A`

- **Project**: Cyberpunk Neon-Lit High-Speed Electric M
- **Domain Archetype**: `automotive_robotics`
- **Mean Identity Similarity**: `0.970`
- **Max Flicker Index**: `0.085`
- **Locked Scenes**: `2/2`
- **Retake Flagged Scenes**: `[]`
- **Estimated Retake Reserve**: `$2.40` (Render Headroom `$42.25` / Cap `$50.00`)
- **Temporal QA Gate Passed**: `True`
- **Telemetry Token**: `[TEMPORAL_IDENTITY: id=TID-AUTO-C994C74A | sim=0.97 | flicker=0.09 | locked=2/2 | anchors=3 | reserve=$2.40/$50.00 | passed=True]`

## Nano Banana Anchor Similarity & Delta-E Budgets
| Anchor ID | Anchor Class | Min Cosine Sim | Predicted Cosine Sim | Delta-E Lock | Notes |
|---|---|---|---|---|---|
| `<image_1>` | `character_face` | 0.900 | 0.943 | 2.5 | Hero Character Turnaround Reference Sheet |
| `<image_2>` | `environment_architecture` | 0.900 | 0.941 | 2.5 | Master Architectural Environment Anchor |
| `<image_3>` | `hero_product` | 0.900 | 0.939 | 2.5 | Scene 1 Composition Keyframe |

## Per-Scene Cross-Shot Identity & Flicker Matrix
| Scene | Anchors | Similarity | Flicker | Boundary EV | Motion Risk | Verdict | Escalation Action |
|---|---|---|---|---|---|---|---|
| SC01 | `<image_1>, <image_2>` | 0.969 | 0.085 | 0.060 | `motion_smear` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC02 | `<image_3>` | 0.972 | 0.085 | 0.075 | `motion_smear` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
