# Brand Safety Guardrails & Client Revision Patch Audit — `rev-01`

- **Manifest Version**: `2.26.0`
- **Domain Archetype**: `automotive_robotics`
- **Brand Safety Score**: `100.0 / 100.0`
- **Blocking Violations**: `0`
- **Rollback Snapshot SHA-256**: `77d83cd71e738515fb53d8a470e83f075b2b24384f9361455bc8df6eb40e5300`

## Brand Guardrail Rules
| Rule ID | Category | Primary Brand Hex | Max Delta-E | Min Hero (s) | Min End-Card (s) | Forbidden Terms |
|---|---|---|---|---|---|---|
| `BR-001` | `palette_delta_e` | `#0B0E14` | `3.00` | `1.50` | `1.50` | `0` |
| `BR-002` | `forbidden_term` | `#0B0E14` | `3.50` | `1.50` | `1.50` | `9` |
| `BR-003` | `hero_screen_time` | `#0B0E14` | `3.50` | `2.00` | `1.50` | `0` |
| `BR-004` | `endcard_hold` | `#0B0E14` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-005` | `claims_regulatory` | `#0B0E14` | `3.50` | `1.50` | `1.50` | `5` |

## Guardrail Violations & Advisories
| Violation ID | Scene | Category | Severity | Measured | Expected Bound | Remediation Hint |
|---|---|---|---|---|---|---|
| `-` | `-` | `ALL` | `pass` | `0 violations` | `0 blocking` | All guardrails cleared |

## Client Revision Patch Operations
| Patch ID | Review Note | Scene | Target Field | Old Value | New Value | Status | Rationale |
|---|---|---|---|---|---|---|---|
| `PATCH-001` | `REV-AUTO-S01-01` | 1 | `prompt_copy` | `Wide establishing tracking shot. Cyberpunk neon-lit high-speed e` | `Review Edit Delta [Scene 1 'Cyberpunk Neon-Lit High-Speed Electric M - Initiation' @ 00:00:02:00]: Refine camera framing and blocking centered at frame coordinates (0.46, 0.50): Russian Arm lateral left-to-right pursuit velocity and low-angle horizon lock verified. Preserve <image_1> character identity and <image_2> environment invariants.` | `proposed` | Russian Arm lateral left-to-right pursuit velocity and low-angle horizon lock verified. |
| `PATCH-002` | `REV-AUTO-S02-01` | 2 | `lighting_kelvin` | `5600K` | `4800K` | `proposed` | Raytraced wet tarmac neon reflections and carbon-fiber chassis speculars cleared. |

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
