# DCO Creative Matrix & Compute Deduplication Brief — `DCO-LUXF6958170H-680B44`

- **Project**: `Minimalist Luxury Haute Couture Silk Vel`
- **Domain Archetype**: `luxury_fashion`
- **Total Variants**: `12`
- **Render Deduplication**: `9` unique units vs `48` naive (`81.2%` compute saved)
- **Total Compute Saved**: `$124.80`
- **Trafficking Status**: `ALL VARIANTS CLEARED`
- **Telemetry Token**: `[DCO_MATRIX: campaign=DCO-LUXF6958170H-680B44 | ad_id_root=LUXF6958170H | modules=9 | variants=12 | unique=9 | naive=48 | savings=81.2% | saved_usd=$124.80 | blocked=0]`

## Modular Creative Pool
| Module ID | Role | Variant Label | Scenes | Duration | Legal Super | Cache Key (SHA-256) |
|---|---|---|---|---|---|---|
| `HOOK-01` | `hook` | Kinetic Cold Open | `SC01` | `3.00s` | `False` (0.0s) | `0000452e0339` |
| `HOOK-02` | `hook` | ASMR Macro Reveal | `SC01` | `2.50s` | `False` (0.0s) | `699a874a4706` |
| `HOOK-03` | `hook` | Editorial Cut-In Hook | `SC01,SC02` | `3.50s` | `False` (0.0s) | `e7f7b942a95e` |
| `BODY-01` | `body` | Runway Steadicam Cut (15s) | `SC02` | `6.00s` | `False` (0.0s) | `15df046ad164` |
| `BODY-02` | `body` | Atelier Texture Proof (24s) | `SC02` | `8.00s` | `False` (0.0s) | `1da882d9c893` |
| `OFFR-01` | `offer` | Private Salon Preview | `SC02` | `2.50s` | `False` (0.0s) | `d1fc0d8415e5` |
| `OFFR-02` | `offer` | Limited Capsule Drop | `SC02` | `2.00s` | `False` (0.0s) | `fe7b5e8327d3` |
| `CTA-01` | `cta_endcard` | End-Card: Shop the Capsule | `SC02` | `2.00s` | `False` (0.0s) | `f01e9e7b975b` |
| `CTA-02` | `cta_endcard` | End-Card: Book Private Styling | `SC02` | `2.00s` | `False` (0.0s) | `788782dbf7ea` |

## Variant Trafficking Matrix
| Variant ID | Ad-ID Suffix | Platform | Aspect | Target Dur | Modules (H/B/O/C) | Reused Scenes | Saved USD | Status |
|---|---|---|---|---|---|---|---|---|
| `DCO-H1B1O1C1` | `LUXF6958170H-V01` | `meta_advantage_plus` | `9:16` | `13.5s` | `HOOK-01/BODY-01/OFFR-01/CTA-01` | `-` | `$0.00` | `traffic_ready` |
| `DCO-H1B1O2C2` | `LUXF6958170H-V02` | `tiktok_smart_creative` | `9:16` | `13.0s` | `HOOK-01/BODY-01/OFFR-02/CTA-02` | `SC01,SC02` | `$6.40` | `traffic_ready` |
| `DCO-H1B2O2C1` | `LUXF6958170H-V03` | `youtube_abcd` | `16:9` | `15.0s` | `HOOK-01/BODY-02/OFFR-02/CTA-01` | `SC01,SC02` | `$9.60` | `traffic_ready` |
| `DCO-H1B2O1C2` | `LUXF6958170H-V04` | `ctv_innovid` | `16:9` | `15.5s` | `HOOK-01/BODY-02/OFFR-01/CTA-02` | `SC01,SC02` | `$12.80` | `traffic_ready` |
| `DCO-H2B1O2C1` | `LUXF6958170H-V05` | `meta_advantage_plus` | `4:5` | `12.5s` | `HOOK-02/BODY-01/OFFR-02/CTA-01` | `SC02` | `$9.60` | `traffic_ready` |
| `DCO-H2B1O1C2` | `LUXF6958170H-V06` | `meta_advantage_plus` | `1:1` | `13.0s` | `HOOK-02/BODY-01/OFFR-01/CTA-02` | `SC01,SC02` | `$12.80` | `traffic_ready` |
| `DCO-H2B2O1C1` | `LUXF6958170H-V07` | `meta_advantage_plus` | `9:16` | `15.0s` | `HOOK-02/BODY-02/OFFR-01/CTA-01` | `SC01,SC02` | `$12.80` | `traffic_ready` |
| `DCO-H2B2O2C2` | `LUXF6958170H-V08` | `tiktok_smart_creative` | `9:16` | `14.5s` | `HOOK-02/BODY-02/OFFR-02/CTA-02` | `SC01,SC02` | `$12.80` | `traffic_ready` |
| `DCO-H3B1O1C1` | `LUXF6958170H-V09` | `youtube_abcd` | `16:9` | `14.0s` | `HOOK-03/BODY-01/OFFR-01/CTA-01` | `SC02` | `$9.60` | `traffic_ready` |
| `DCO-H3B1O2C2` | `LUXF6958170H-V10` | `ctv_innovid` | `16:9` | `13.5s` | `HOOK-03/BODY-01/OFFR-02/CTA-02` | `SC01,SC02` | `$12.80` | `traffic_ready` |
| `DCO-H3B2O2C1` | `LUXF6958170H-V11` | `meta_advantage_plus` | `4:5` | `15.5s` | `HOOK-03/BODY-02/OFFR-02/CTA-01` | `SC01,SC02` | `$12.80` | `traffic_ready` |
| `DCO-H3B2O1C2` | `LUXF6958170H-V12` | `meta_advantage_plus` | `1:1` | `16.0s` | `HOOK-03/BODY-02/OFFR-01/CTA-02` | `SC01,SC02` | `$12.80` | `traffic_ready` |

## Scene Shared-Backbone Participation
| Scene | Module Role | Variant Usage | Shared Backbone | Token |
|---|---|---|---|---|
| SC01 | `hook` | `12` | `True` | `[DCO_MATRIX: SC01 | campaign=DCO-LUXF6958170H-680B44 | role=hook | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
| SC02 | `cta_endcard` | `12` | `True` | `[DCO_MATRIX: SC02 | campaign=DCO-LUXF6958170H-680B44 | role=cta_endcard | shared=True | variants=12 | savings=81.2% | status=CLEARED]` |
