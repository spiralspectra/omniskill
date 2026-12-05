# DCO Creative Matrix & Compute Deduplication Brief — `DCO-LUXF8641007H-7E97E4`

- **Project**: `SEPHORA: London Pulse (Midnight Velvet)`
- **Domain Archetype**: `luxury_fashion`
- **Total Variants**: `12`
- **Render Deduplication**: `9` unique units vs `48` naive (`81.2%` compute saved)
- **Total Compute Saved**: `$124.80`
- **Trafficking Status**: `ALL VARIANTS CLEARED`
- **Telemetry Token**: `[DCO_MATRIX: campaign=DCO-LUXF8641007H-7E97E4 | ad_id_root=LUXF8641007H | modules=9 | variants=12 | unique=9 | naive=48 | savings=81.2% | saved_usd=$124.80 | blocked=0]`

## Modular Creative Pool
| Module ID | Role | Variant Label | Scenes | Duration | Legal Super | Cache Key (SHA-256) |
|---|---|---|---|---|---|---|
| `HOOK-01` | `hook` | Kinetic Cold Open | `SC01` | `4.80s` | `False` (0.0s) | `84f60615e6de` |
| `HOOK-02` | `hook` | ASMR Macro Reveal | `SC01` | `4.30s` | `False` (0.0s) | `75cb5376484c` |
| `HOOK-03` | `hook` | Editorial Cut-In Hook | `SC01,SC02` | `5.30s` | `False` (0.0s) | `a8c87d302b40` |
| `BODY-01` | `body` | Runway Steadicam Cut (15s) | `SC02,SC03` | `12.00s` | `False` (0.0s) | `a56ef44253be` |
| `BODY-02` | `body` | Atelier Texture Proof (24s) | `SC02,SC03` | `16.00s` | `False` (0.0s) | `1b194c7c500c` |
| `OFFR-01` | `offer` | Private Salon Preview | `SC03` | `3.60s` | `False` (0.0s) | `07060c780bcd` |
| `OFFR-02` | `offer` | Limited Capsule Drop | `SC03` | `3.10s` | `False` (0.0s) | `9353e20ef09b` |
| `CTA-01` | `cta_endcard` | End-Card: Shop the Capsule | `SC04` | `2.80s` | `False` (0.0s) | `a4cc460029d6` |
| `CTA-02` | `cta_endcard` | End-Card: Book Private Styling | `SC04` | `2.55s` | `False` (0.0s) | `fe40d37d376d` |

## Variant Trafficking Matrix
| Variant ID | Ad-ID Suffix | Platform | Aspect | Target Dur | Modules (H/B/O/C) | Reused Scenes | Saved USD | Status |
|---|---|---|---|---|---|---|---|---|
| `DCO-H1B1O1C1` | `LUXF8641007H-V01` | `meta_advantage_plus` | `9:16` | `23.2s` | `HOOK-01/BODY-01/OFFR-01/CTA-01` | `-` | `$0.00` | `traffic_ready` |
| `DCO-H1B1O2C2` | `LUXF8641007H-V02` | `tiktok_smart_creative` | `9:16` | `22.4s` | `HOOK-01/BODY-01/OFFR-02/CTA-02` | `SC01,SC02,SC03` | `$6.40` | `traffic_ready` |
| `DCO-H1B2O2C1` | `LUXF8641007H-V03` | `youtube_abcd` | `16:9` | `26.7s` | `HOOK-01/BODY-02/OFFR-02/CTA-01` | `SC01,SC03,SC04` | `$9.60` | `traffic_ready` |
| `DCO-H1B2O1C2` | `LUXF8641007H-V04` | `ctv_innovid` | `16:9` | `26.9s` | `HOOK-01/BODY-02/OFFR-01/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H2B1O2C1` | `LUXF8641007H-V05` | `meta_advantage_plus` | `4:5` | `22.2s` | `HOOK-02/BODY-01/OFFR-02/CTA-01` | `SC02,SC03,SC04` | `$9.60` | `traffic_ready` |
| `DCO-H2B1O1C2` | `LUXF8641007H-V06` | `meta_advantage_plus` | `1:1` | `22.4s` | `HOOK-02/BODY-01/OFFR-01/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H2B2O1C1` | `LUXF8641007H-V07` | `meta_advantage_plus` | `9:16` | `26.7s` | `HOOK-02/BODY-02/OFFR-01/CTA-01` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H2B2O2C2` | `LUXF8641007H-V08` | `tiktok_smart_creative` | `9:16` | `25.9s` | `HOOK-02/BODY-02/OFFR-02/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H3B1O1C1` | `LUXF8641007H-V09` | `youtube_abcd` | `16:9` | `23.7s` | `HOOK-03/BODY-01/OFFR-01/CTA-01` | `SC02,SC03,SC04` | `$9.60` | `traffic_ready` |
| `DCO-H3B1O2C2` | `LUXF8641007H-V10` | `ctv_innovid` | `16:9` | `22.9s` | `HOOK-03/BODY-01/OFFR-02/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H3B2O2C1` | `LUXF8641007H-V11` | `meta_advantage_plus` | `4:5` | `27.2s` | `HOOK-03/BODY-02/OFFR-02/CTA-01` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H3B2O1C2` | `LUXF8641007H-V12` | `meta_advantage_plus` | `1:1` | `27.4s` | `HOOK-03/BODY-02/OFFR-01/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |

## Scene Shared-Backbone Participation
| Scene | Module Role | Variant Usage | Shared Backbone | Token |
|---|---|---|---|---|
| SC01 | `hook` | `12` | `True` | `[DCO_MATRIX: SC01 | campaign=DCO-LUXF8641007H-7E97E4 | role=hook | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC02 | `body` | `12` | `True` | `[DCO_MATRIX: SC02 | campaign=DCO-LUXF8641007H-7E97E4 | role=body | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC03 | `offer` | `12` | `True` | `[DCO_MATRIX: SC03 | campaign=DCO-LUXF8641007H-7E97E4 | role=offer | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC04 | `cta_endcard` | `12` | `True` | `[DCO_MATRIX: SC04 | campaign=DCO-LUXF8641007H-7E97E4 | role=cta_endcard | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
