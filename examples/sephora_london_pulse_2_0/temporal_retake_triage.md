# Temporal Identity QA & Retake Triage — `TID-LUXU-ECBF9D14`

- **Project**: SEPHORA: London Pulse (Midnight Velvet)
- **Domain Archetype**: `luxury_fashion`
- **Mean Identity Similarity**: `0.940`
- **Max Flicker Index**: `0.070`
- **Locked Scenes**: `4/4`
- **Retake Flagged Scenes**: `[]`
- **Estimated Retake Reserve**: `$1.80` (Render Headroom `$33.41` / Cap `$50.00`)
- **Temporal QA Gate Passed**: `True`
- **Telemetry Token**: `[TEMPORAL_IDENTITY: id=TID-LUXU-ECBF9D14 | sim=0.94 | flicker=0.07 | locked=4/4 | anchors=3 | reserve=$1.80/$25.00 | passed=True]`

## Nano Banana Anchor Similarity & Delta-E Budgets
| Anchor ID | Anchor Class | Min Cosine Sim | Predicted Cosine Sim | Delta-E Lock | Notes |
|---|---|---|---|---|---|
| `<image_1>` | `character_face` | 0.920 | 0.958 | 2.0 | Defines the exact facial structure, avant-garde graphic eyeliner, and scarlet patent trench coat for Model Maya. |
| `<image_2>` | `character_face` | 0.920 | 0.956 | 2.0 | Defines the androgynous facial features, bleached platinum hair, and striped-cuff charcoal blazer for Model Kaelen. |
| `<image_3>` | `hero_product` | 0.920 | 0.954 | 2.0 | Defines the exact physical construction, black-and-white vertical stripe pattern, braided rope handle, and embossed logo of the SEPHORA shop |

## Per-Scene Cross-Shot Identity & Flicker Matrix
| Scene | Anchors | Similarity | Flicker | Boundary EV | Motion Risk | Verdict | Escalation Action |
|---|---|---|---|---|---|---|---|
| SC01 | `<image_1>` | 0.937 | 0.070 | 0.055 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC02 | `<image_2>` | 0.938 | 0.058 | 0.045 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC03 | `<image_1>, <image_2>, <image_3>` | 0.941 | 0.064 | 0.050 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC04 | `<image_3>` | 0.944 | 0.058 | 0.045 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
