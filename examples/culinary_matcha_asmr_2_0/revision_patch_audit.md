# Brand Safety Guardrails & Client Revision Patch Audit — `rev-01`

- **Manifest Version**: `2.33.0`
- **Domain Archetype**: `culinary_asmr`
- **Brand Safety Score**: `100.0 / 100.0`
- **Blocking Violations**: `0`
- **Rollback Snapshot SHA-256**: `e7da2bdd10923913b813cb48c43a4c0e31cbff9f4dd910bb3c9e24b2b1342549`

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
| `PATCH-001` | `REV-CULI-S01-01` | 1 | `lighting_kelvin` | `5600K` | `3600K` | `proposed` | Warm 3600K tungsten key and tactile steam specular highlights verified for appetite appeal. |
| `PATCH-002` | `REV-CULI-S02-01` | 2 | `audio_lufs` | `-23.0 LUFS` | `-24.0 LUFS` | `proposed` | Binaural ASMR sizzle, ceramic clink, and room tone floor verified clean. |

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
