# Brand Safety Guardrails & Client Revision Patch Audit — `rev-01`

- **Manifest Version**: `2.29.0`
- **Domain Archetype**: `kinetic_action`
- **Brand Safety Score**: `100.0 / 100.0`
- **Blocking Violations**: `0`
- **Rollback Snapshot SHA-256**: `dcc035175281a4b0b35555114d6204893266e66aa6c2c86e8a82ca25c5159ff7`

## Brand Guardrail Rules
| Rule ID | Category | Primary Brand Hex | Max Delta-E | Min Hero (s) | Min End-Card (s) | Forbidden Terms |
|---|---|---|---|---|---|---|
| `BR-001` | `palette_delta_e` | `#0F172A` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-002` | `forbidden_term` | `#0F172A` | `3.50` | `1.50` | `1.50` | `8` |
| `BR-003` | `hero_screen_time` | `#0F172A` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-004` | `endcard_hold` | `#0F172A` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-005` | `claims_regulatory` | `#0F172A` | `3.50` | `1.50` | `1.50` | `5` |

## Guardrail Violations & Advisories
| Violation ID | Scene | Category | Severity | Measured | Expected Bound | Remediation Hint |
|---|---|---|---|---|---|---|
| `-` | `-` | `ALL` | `pass` | `0 violations` | `0 blocking` | All guardrails cleared |

## Client Revision Patch Operations
| Patch ID | Review Note | Scene | Target Field | Old Value | New Value | Status | Rationale |
|---|---|---|---|---|---|---|---|
| `PATCH-001` | `REV-KINE-S01-01` | 1 | `scene_duration` | `8s` | `10s` | `proposed` | 1.0x real-time kinetic contact chain and match-on-action axis continuity verified. |
| `PATCH-002` | `REV-KINE-S02-01` | 2 | `prompt_copy` | `The camera executes a smooth backward robotic dolly move at 1.0x` | `Review Edit Delta [Scene 2 'The Airflow Ignition' @ 00:00:11:05]: Refine camera framing and blocking centered at frame coordinates (0.46, 0.46): 90-degree shutter motion clarity and aerodynamic streamline particles cleared. Preserve <image_1> character identity and <image_2> environment invariants.` | `proposed` | 90-degree shutter motion clarity and aerodynamic streamline particles cleared. |
| `PATCH-003` | `REV-KINE-S03-01` | 3 | `audio_lufs` | `-23.0 LUFS` | `-24.0 LUFS` | `proposed` | Transient impact foley punch and percussive score lock verified at -24 LKFS. |
| `PATCH-004` | `REV-KINE-S04-01` | 4 | `prompt_copy` | `The camera punches in smoothly on the fabric center from the fro` | `Review Edit Delta [Scene 4 'The Deceleration & The Form Lock' @ 00:00:27:05]: Refine camera framing and blocking centered at frame coordinates (0.50, 0.44): Performance textile tension and hero brand mark legible across all social crops. Preserve <image_1> character identity and <image_2> environment invariants.` | `proposed` | Performance textile tension and hero brand mark legible across all social crops. |

## Cross-Department Patch Blast Radius
| Metric | Delta |
|---|---|
| Runtime (sec) | `+0.00s` |
| AICP Bid (USD) | `$+0.00` |
| Render Compute (USD) | `$+0.00` |
| VFX Vendor Bid (USD) | `$+0.00` |
| Insurance Wrap Variance (USD) | `$+0.00` |
| OTIO Checks Impacted | `none` |
| Requires Re-Render | `False` |
