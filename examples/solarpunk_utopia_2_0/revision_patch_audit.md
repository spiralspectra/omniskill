# Brand Safety Guardrails & Client Revision Patch Audit — `rev-01`

- **Manifest Version**: `2.27.0`
- **Domain Archetype**: `architectural_sanctuary`
- **Brand Safety Score**: `100.0 / 100.0`
- **Blocking Violations**: `0`
- **Rollback Snapshot SHA-256**: `35f5b7bb58e895363d0016e53131af3984e9811602a6141631620a2b29a34cf7`

## Brand Guardrail Rules
| Rule ID | Category | Primary Brand Hex | Max Delta-E | Min Hero (s) | Min End-Card (s) | Forbidden Terms |
|---|---|---|---|---|---|---|
| `BR-001` | `palette_delta_e` | `#1C1917` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-002` | `forbidden_term` | `#1C1917` | `3.50` | `1.50` | `1.50` | `8` |
| `BR-003` | `hero_screen_time` | `#1C1917` | `3.50` | `2.00` | `1.50` | `0` |
| `BR-004` | `endcard_hold` | `#1C1917` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-005` | `claims_regulatory` | `#1C1917` | `3.50` | `1.50` | `1.50` | `5` |

## Guardrail Violations & Advisories
| Violation ID | Scene | Category | Severity | Measured | Expected Bound | Remediation Hint |
|---|---|---|---|---|---|---|
| `-` | `-` | `ALL` | `pass` | `0 violations` | `0 blocking` | All guardrails cleared |

## Client Revision Patch Operations
| Patch ID | Review Note | Scene | Target Field | Old Value | New Value | Status | Rationale |
|---|---|---|---|---|---|---|---|
| `PATCH-001` | `REV-ARCH-S01-01` | 1 | `prompt_copy` | `Wide establishing tracking shot. Solarpunk architectural sanctua` | `Review Edit Delta [Scene 1 'Solarpunk Architectural Sanctuary Featur - Initiation' @ 00:00:02:00]: Refine camera framing and blocking centered at frame coordinates (0.50, 0.46): Architectural wide-to-medium axial reveal and plumb vertical perspective verified. Preserve <image_1> character identity and <image_2> environment invariants.` | `proposed` | Architectural wide-to-medium axial reveal and plumb vertical perspective verified. |
| `PATCH-002` | `REV-ARCH-S02-01` | 2 | `lighting_kelvin` | `5600K` | `4800K` | `proposed` | Daylight shaft balance across pale ash flooring and matte limewashed walls approved. |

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
