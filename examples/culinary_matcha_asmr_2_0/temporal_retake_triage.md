# Temporal Identity QA & Retake Triage — `TID-CULI-11321AE0`

- **Project**: Artisanal Japanese Culinary Ceremonial M
- **Domain Archetype**: `culinary_asmr`
- **Mean Identity Similarity**: `0.971`
- **Max Flicker Index**: `0.060`
- **Locked Scenes**: `2/2`
- **Retake Flagged Scenes**: `[]`
- **Estimated Retake Reserve**: `$2.00` (Render Headroom `$42.25` / Cap `$50.00`)
- **Temporal QA Gate Passed**: `True`
- **Telemetry Token**: `[TEMPORAL_IDENTITY: id=TID-CULI-11321AE0 | sim=0.97 | flicker=0.06 | locked=2/2 | anchors=3 | reserve=$2.00/$50.00 | passed=True]`

## Nano Banana Anchor Similarity & Delta-E Budgets
| Anchor ID | Anchor Class | Min Cosine Sim | Predicted Cosine Sim | Delta-E Lock | Notes |
|---|---|---|---|---|---|
| `<image_1>` | `character_face` | 0.910 | 0.953 | 3.0 | Hero Character Turnaround Reference Sheet |
| `<image_2>` | `environment_architecture` | 0.910 | 0.951 | 3.0 | Master Architectural Environment Anchor |
| `<image_3>` | `hero_product` | 0.910 | 0.949 | 3.0 | Scene 1 Composition Keyframe |

## Per-Scene Cross-Shot Identity & Flicker Matrix
| Scene | Anchors | Similarity | Flicker | Boundary EV | Motion Risk | Verdict | Escalation Action |
|---|---|---|---|---|---|---|---|
| SC01 | `<image_1>, <image_2>` | 0.973 | 0.060 | 0.055 | `specular_aliasing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC02 | `<image_3>` | 0.969 | 0.060 | 0.050 | `specular_aliasing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
