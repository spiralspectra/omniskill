# Temporal Identity QA & Retake Triage — `TID-LUXU-34BB0326`

- **Project**: SEPHORA: London Pulse (Continuous 40s Oner)
- **Domain Archetype**: `luxury_fashion`
- **Mean Identity Similarity**: `0.938`
- **Max Flicker Index**: `0.066`
- **Locked Scenes**: `4/4`
- **Retake Flagged Scenes**: `[]`
- **Estimated Retake Reserve**: `$1.80` (Render Headroom `$29.41` / Cap `$50.00`)
- **Temporal QA Gate Passed**: `True`
- **Telemetry Token**: `[TEMPORAL_IDENTITY: id=TID-LUXU-34BB0326 | sim=0.94 | flicker=0.07 | locked=4/4 | anchors=3 | reserve=$1.80/$25.00 | passed=True]`

## Nano Banana Anchor Similarity & Delta-E Budgets
| Anchor ID | Anchor Class | Min Cosine Sim | Predicted Cosine Sim | Delta-E Lock | Notes |
|---|---|---|---|---|---|
| `<image_1>` | `character_face` | 0.920 | 0.958 | 2.0 | Defines the exact facial structure, avant-garde graphic eyeliner, and scarlet patent trench coat for Model Maya. |
| `<image_2>` | `character_face` | 0.920 | 0.956 | 2.0 | Defines the androgynous facial features, bleached platinum hair, and striped-cuff charcoal blazer for Model Kaelen. |
| `<image_3>` | `hero_product` | 0.920 | 0.954 | 2.0 | Defines the exact physical construction, black-and-white vertical stripe pattern, braided rope handle, and embossed logo of the SEPHORA shop |

## Per-Scene Cross-Shot Identity & Flicker Matrix
| Scene | Anchors | Similarity | Flicker | Boundary EV | Motion Risk | Verdict | Escalation Action |
|---|---|---|---|---|---|---|---|
| SC01 | `<image_1>` | 0.937 | 0.062 | 0.050 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC02 | `<image_2>, End_Frame_01.png` | 0.939 | 0.066 | 0.024 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC03 | `<image_3>, End_Frame_02.png` | 0.935 | 0.066 | 0.043 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
| SC04 | `<image_3>, End_Frame_03.png` | 0.939 | 0.066 | 0.034 | `morphing` | `locked` | NONE (Identity, flicker, and exposure boundary locked). |
