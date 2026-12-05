# DCO Creative Matrix & Compute Deduplication Brief — `DCO-LUXF0720006H-7A064E`

- **Project**: `SEPHORA: London Pulse (Continuous 40s Oner)`
- **Domain Archetype**: `luxury_fashion`
- **Total Variants**: `12`
- **Render Deduplication**: `9` unique units vs `48` naive (`81.2%` compute saved)
- **Total Compute Saved**: `$124.80`
- **Trafficking Status**: `ALL VARIANTS CLEARED`
- **Telemetry Token**: `[DCO_MATRIX: campaign=DCO-LUXF0720006H-7A064E | ad_id_root=LUXF0720006H | modules=9 | variants=12 | unique=9 | naive=48 | savings=81.2% | saved_usd=$124.80 | blocked=0]`

## Modular Creative Pool
| Module ID | Role | Variant Label | Scenes | Duration | Legal Super | Cache Key (SHA-256) |
|---|---|---|---|---|---|---|
| `HOOK-01` | `hook` | Kinetic Cold Open | `SC01` | `6.00s` | `False` (0.0s) | `b9f2ca6265ae` |
| `HOOK-02` | `hook` | ASMR Macro Reveal | `SC01` | `5.50s` | `False` (0.0s) | `772229067f39` |
| `HOOK-03` | `hook` | Editorial Cut-In Hook | `SC01,SC02` | `6.50s` | `False` (0.0s) | `4f61df2cfdd9` |
| `BODY-01` | `body` | Runway Steadicam Cut (15s) | `SC02,SC03` | `14.00s` | `False` (0.0s) | `aee99d65bea9` |
| `BODY-02` | `body` | Atelier Texture Proof (24s) | `SC02,SC03` | `18.00s` | `False` (0.0s) | `b84d3650421a` |
| `OFFR-01` | `offer` | Private Salon Preview | `SC03` | `4.50s` | `False` (0.0s) | `30d721e86d57` |
| `OFFR-02` | `offer` | Limited Capsule Drop | `SC03` | `4.00s` | `False` (0.0s) | `9970e8227e92` |
| `CTA-01` | `cta_endcard` | End-Card: Shop the Capsule | `SC04` | `3.50s` | `False` (0.0s) | `c2893ccee362` |
| `CTA-02` | `cta_endcard` | End-Card: Book Private Styling | `SC04` | `3.25s` | `False` (0.0s) | `f8ef38e32cc0` |

## Variant Trafficking Matrix
| Variant ID | Ad-ID Suffix | Platform | Aspect | Target Dur | Modules (H/B/O/C) | Reused Scenes | Saved USD | Status |
|---|---|---|---|---|---|---|---|---|
| `DCO-H1B1O1C1` | `LUXF0720006H-V01` | `meta_advantage_plus` | `9:16` | `28.0s` | `HOOK-01/BODY-01/OFFR-01/CTA-01` | `-` | `$0.00` | `traffic_ready` |
| `DCO-H1B1O2C2` | `LUXF0720006H-V02` | `tiktok_smart_creative` | `9:16` | `27.2s` | `HOOK-01/BODY-01/OFFR-02/CTA-02` | `SC01,SC02,SC03` | `$6.40` | `traffic_ready` |
| `DCO-H1B2O2C1` | `LUXF0720006H-V03` | `youtube_abcd` | `16:9` | `31.5s` | `HOOK-01/BODY-02/OFFR-02/CTA-01` | `SC01,SC03,SC04` | `$9.60` | `traffic_ready` |
| `DCO-H1B2O1C2` | `LUXF0720006H-V04` | `ctv_innovid` | `16:9` | `31.8s` | `HOOK-01/BODY-02/OFFR-01/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H2B1O2C1` | `LUXF0720006H-V05` | `meta_advantage_plus` | `4:5` | `27.0s` | `HOOK-02/BODY-01/OFFR-02/CTA-01` | `SC02,SC03,SC04` | `$9.60` | `traffic_ready` |
| `DCO-H2B1O1C2` | `LUXF0720006H-V06` | `meta_advantage_plus` | `1:1` | `27.2s` | `HOOK-02/BODY-01/OFFR-01/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H2B2O1C1` | `LUXF0720006H-V07` | `meta_advantage_plus` | `9:16` | `31.5s` | `HOOK-02/BODY-02/OFFR-01/CTA-01` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H2B2O2C2` | `LUXF0720006H-V08` | `tiktok_smart_creative` | `9:16` | `30.8s` | `HOOK-02/BODY-02/OFFR-02/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H3B1O1C1` | `LUXF0720006H-V09` | `youtube_abcd` | `16:9` | `28.5s` | `HOOK-03/BODY-01/OFFR-01/CTA-01` | `SC02,SC03,SC04` | `$9.60` | `traffic_ready` |
| `DCO-H3B1O2C2` | `LUXF0720006H-V10` | `ctv_innovid` | `16:9` | `27.8s` | `HOOK-03/BODY-01/OFFR-02/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H3B2O2C1` | `LUXF0720006H-V11` | `meta_advantage_plus` | `4:5` | `32.0s` | `HOOK-03/BODY-02/OFFR-02/CTA-01` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |
| `DCO-H3B2O1C2` | `LUXF0720006H-V12` | `meta_advantage_plus` | `1:1` | `32.2s` | `HOOK-03/BODY-02/OFFR-01/CTA-02` | `SC01,SC02,SC03,SC04` | `$12.80` | `traffic_ready` |

## Scene Shared-Backbone Participation
| Scene | Module Role | Variant Usage | Shared Backbone | Token |
|---|---|---|---|---|
| SC01 | `hook` | `12` | `True` | `[DCO_MATRIX: SC01 | campaign=DCO-LUXF0720006H-7A064E | role=hook | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC02 | `body` | `12` | `True` | `[DCO_MATRIX: SC02 | campaign=DCO-LUXF0720006H-7A064E | role=body | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC03 | `offer` | `12` | `True` | `[DCO_MATRIX: SC03 | campaign=DCO-LUXF0720006H-7A064E | role=offer | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC04 | `cta_endcard` | `12` | `True` | `[DCO_MATRIX: SC04 | campaign=DCO-LUXF0720006H-7A064E | role=cta_endcard | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
