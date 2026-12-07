# Temporal Identity QA & Retake Triage — `TID-ARCH-DABB8C0D`

- **Project**: IKEA: The Living Room Unfolds
- **Domain Archetype**: `architectural_sanctuary`
- **Mean Identity Similarity**: `0.939`
- **Max Flicker Index**: `0.063`
- **Locked Scenes**: `4/4`
- **Retake Flagged Scenes**: `[]`
- **Estimated Retake Reserve**: `$1.40` (Render Headroom `$33.50` / Cap `$50.00`)
- **Temporal QA Gate Passed**: `True`
- **Telemetry Token**: `[TEMPORAL_IDENTITY: id=TID-ARCH-DABB8C0D | sim=0.94 | flicker=0.06 | locked=4/4 | anchors=3 | reserve=$1.40/$20.00 | passed=True]`

## Nano Banana Anchor Similarity & Delta-E Budgets
| Anchor ID | Anchor Class | Min Cosine Sim | Predicted Cosine Sim | Delta-E Lock | Notes |
|---|---|---|---|---|---|
| `<image_1>` | `character_face` | 0.910 | 0.953 | 3.0 | Defines the exact cardboard texture, proportions, blue-printed IKEA logo, and packing tape styling of the sealed flat-pack box. |
| `<image_2>` | `environment_architecture` | 0.910 | 0.951 | 3.0 | Defines the exact Scandinavian living room interior palette, pale ash wood flooring, and floor-to-ceiling window architecture. |
| `<image_3>` | `wardrobe_silhouette` | 0.910 | 0.949 | 3.0 | Defines the complete finished furniture suite (grey fabric sofa, oak coffee table, mustard-yellow wool throw blanket, minimalist white bookc |

## Per-Scene Cross-Shot Identity & Flicker Matrix
| Scene | Anchors | Similarity | Flicker | Boundary EV | Motion Risk | Verdict | Escalation Action |
|---|---|---|---|---|---|---|---|
| SC01 | `<image_1>, <image_2>` | 0.940 | 0.055 | 0.055 | `exposure_pop` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC02 | `<image_3>` | 0.941 | 0.053 | 0.040 | `exposure_pop` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC03 | `<image_3>` | 0.938 | 0.053 | 0.055 | `exposure_pop` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC04 | `<image_3>` | 0.936 | 0.063 | 0.055 | `exposure_pop` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
