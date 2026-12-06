# Brand Safety Guardrails & Client Revision Patch Audit — `rev-01`

- **Manifest Version**: `2.28.0`
- **Domain Archetype**: `architectural_sanctuary`
- **Brand Safety Score**: `100.0 / 100.0`
- **Blocking Violations**: `0`
- **Rollback Snapshot SHA-256**: `1f1fc8ec61f2523bf34799b2e529e7034d4fe3712c6b1c357d8eb7023eb3b50e`

## Brand Guardrail Rules
| Rule ID | Category | Primary Brand Hex | Max Delta-E | Min Hero (s) | Min End-Card (s) | Forbidden Terms |
|---|---|---|---|---|---|---|
| `BR-001` | `palette_delta_e` | `#1E293B` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-002` | `forbidden_term` | `#1E293B` | `3.50` | `1.50` | `1.50` | `8` |
| `BR-003` | `hero_screen_time` | `#1E293B` | `3.50` | `2.00` | `1.50` | `0` |
| `BR-004` | `endcard_hold` | `#1E293B` | `3.50` | `1.50` | `1.50` | `0` |
| `BR-005` | `claims_regulatory` | `#1E293B` | `3.50` | `1.50` | `1.50` | `5` |

## Guardrail Violations & Advisories
| Violation ID | Scene | Category | Severity | Measured | Expected Bound | Remediation Hint |
|---|---|---|---|---|---|---|
| `-` | `-` | `ALL` | `pass` | `0 violations` | `0 blocking` | All guardrails cleared |

## Client Revision Patch Operations
| Patch ID | Review Note | Scene | Target Field | Old Value | New Value | Status | Rationale |
|---|---|---|---|---|---|---|---|
| `PATCH-001` | `REV-ARCH-S01-01` | 1 | `prompt_copy` | `A locked-off wide-angle architectural shot captures an empty, pr` | `Review Edit Delta [Scene 1 'The Awakening Box' @ 00:00:03:05]: Refine camera framing and blocking centered at frame coordinates (0.50, 0.46): Architectural wide-to-medium axial reveal and plumb vertical perspective verified. Preserve <image_1> character identity and <image_2> environment invariants.` | `proposed` | Architectural wide-to-medium axial reveal and plumb vertical perspective verified. |
| `PATCH-002` | `REV-ARCH-S02-01` | 2 | `lighting_kelvin` | `5600K` | `4800K` | `proposed` | Daylight shaft balance across pale ash flooring and matte limewashed walls approved. |
| `PATCH-003` | `REV-ARCH-S03-01` | 3 | `brand_palette` | `#1E293B` | `#1E293B` | `proposed` | Bespoke furniture geometry, textile drape, and brand color palette fidelity signed off. |
| `PATCH-004` | `REV-ARCH-S04-01` | 4 | `audio_lufs` | `-23.0 LUFS` | `-24.0 LUFS` | `proposed` | Acoustic room-tone transition from resonant space to dampened sanctuary cleared. |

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
