# Brand Safety Guardrails & Client Revision Patch Audit — `rev-01`

- **Manifest Version**: `2.26.0`
- **Domain Archetype**: `tech_hardware`
- **Brand Safety Score**: `100.0 / 100.0`
- **Blocking Violations**: `0`
- **Rollback Snapshot SHA-256**: `a5d9dcf143f2da0ccee22d701af5c6606e102a9642257d9840ed35d894530c2d`

## Brand Guardrail Rules
| Rule ID | Category | Primary Brand Hex | Max Delta-E | Min Hero (s) | Min End-Card (s) | Forbidden Terms |
|---|---|---|---|---|---|---|
| `BR-001` | `palette_delta_e` | `#030712` | `2.50` | `1.50` | `1.50` | `0` |
| `BR-002` | `forbidden_term` | `#030712` | `3.50` | `1.50` | `1.50` | `9` |
| `BR-003` | `hero_screen_time` | `#030712` | `3.50` | `2.00` | `1.50` | `0` |
| `BR-004` | `endcard_hold` | `#030712` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-005` | `claims_regulatory` | `#030712` | `3.50` | `1.50` | `1.50` | `4` |

## Guardrail Violations & Advisories
| Violation ID | Scene | Category | Severity | Measured | Expected Bound | Remediation Hint |
|---|---|---|---|---|---|---|
| `-` | `-` | `ALL` | `pass` | `0 violations` | `0 blocking` | All guardrails cleared |

## Client Revision Patch Operations
| Patch ID | Review Note | Scene | Target Field | Old Value | New Value | Status | Rationale |
|---|---|---|---|---|---|---|---|
| `PATCH-001` | `REV-TECH-S01-01` | 1 | `lighting_kelvin` | `5600K` | `6000K` | `proposed` | Cleanroom 6000K precision rim highlight across chamfered metal edges verified. |
| `PATCH-002` | `REV-TECH-S02-01` | 2 | `prompt_copy` | `Continuation of Scene 1 following the subject. Continuation of A` | `Review Edit Delta [Scene 2 'Advanced Quantum Computing Silicon Proce - Climax' @ 00:00:07:00]: Refine camera framing and blocking centered at frame coordinates (0.50, 0.48): Hero industrial design proportions and display UI sharpness signed off. Preserve <image_1> character identity and <image_2> environment invariants.` | `proposed` | Hero industrial design proportions and display UI sharpness signed off. |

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
