# Pro Tools AAF/BWF Audio Turnover & Picture-Lock Recon Spec — `SEPHORA: London Pulse (Continuous 40s Oner)`

- **Domain Archetype**: `luxury_fashion`
- **Turnover Format**: `aaf_embedded`
- **Sample Rate / Bit Depth**: `48000 Hz / 24-bit BWF`
- **Frame Rate / Pull Mode**: `24 fps` (`no_pull_true_24`)
- **Audio Handle Pulls**: `120 frames`
- **Leader Sync**: 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **Total BWF Stem Clips**: `24`
- **Total Recon Delta**: `0f` (`ZERO DRIFT VERIFIED`)
- **Telemetry Token**: `[AUDIO_TURNOVER: format=aaf_embedded | 48000Hz/24b | fps=24 | pull=no_pull_true_24 | handles=120f | 2pop=00:59:58:00 | ffoa=01:00:00:00 | buses=6 | clips=24 | recon_delta=0f | zero_drift=True]`

## Pro Tools Bus & VCA Routing Matrix
| Track # | Track Name | Width | VCA Group | Bus Output | LUFS Target | Sample Rate | Bit Depth |
|---|---|---|---|---|---|---|---|
| 1 | `A1-A2_DX_Dialogue` | `Mono/Stereo` | `VCA_DX` | `DX` | `-23.0 LUFS` | `48000 Hz` | `24-bit` |
| 2 | `A3-A4_FX_HardDesign` | `Stereo` | `VCA_FX` | `FX` | `-23.0 LUFS` | `48000 Hz` | `24-bit` |
| 3 | `A5-A6_AMB_RoomTone` | `5.1 / Stereo` | `VCA_AMB` | `AMB` | `-30.0 LUFS` | `48000 Hz` | `24-bit` |
| 4 | `A7-A8_MX_ScoreStems` | `Stereo` | `VCA_MX` | `MX` | `-26.0 LUFS` | `48000 Hz` | `24-bit` |
| 5 | `A9_VO_Narration` | `Mono` | `VCA_VO` | `VO` | `-23.0 LUFS` | `48000 Hz` | `24-bit` |
| 6 | `A10_AD_AudioDesc` | `Mono` | `VCA_AD` | `AD` | `-23.0 LUFS` | `48000 Hz` | `24-bit` |

## Scene AAF/BWF Handle Pull Matrix
| Scene | Title | Cut In -> Out | Pull In -> Out (Handles) | Frames | BWF UMID Prefix | Phase Min | Drift (ms) |
|---|---|---|---|---|---|---|---|
| SC01 | The Soho Approach | `01:00:00:00` -> `01:00:10:00` | `00:59:55:00` -> `01:00:15:00` (`±120f`) | 240f | `060A2B3401010105-C5E41CA58AC2` | `0.60` | `0.000 ms` |
| SC02 | The Store Transition | `01:00:10:00` -> `01:00:20:00` | `01:00:05:00` -> `01:00:25:00` (`±120f`) | 240f | `060A2B3401010105-FF69F4BE7F57` | `0.60` | `0.000 ms` |
| SC03 | The Product Flourish | `01:00:20:00` -> `01:00:30:00` | `01:00:15:00` -> `01:00:35:00` (`±120f`) | 240f | `060A2B3401010105-F939C246A257` | `0.60` | `0.000 ms` |
| SC04 | The Climactic Hero Lock | `01:00:30:00` -> `01:00:40:00` | `01:00:25:00` -> `01:00:45:00` (`±120f`) | 240f | `060A2B3401010105-B552854A161B` | `0.60` | `0.000 ms` |

## Picture-Lock Re-Conform Change-List
| Event ID | Scene | Opcode | Old In -> Out | New In -> Out | Delta | Affected Stems | Notes |
|---|---|---|---|---|---|---|---|
| `RECON-001` | SC01 | `unchanged` | `01:00:00:00` -> `01:00:10:00` | `01:00:00:00` -> `01:00:10:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (240f). |
| `RECON-002` | SC02 | `unchanged` | `01:00:10:00` -> `01:00:20:00` | `01:00:10:00` -> `01:00:20:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (240f). |
| `RECON-003` | SC03 | `unchanged` | `01:00:20:00` -> `01:00:30:00` | `01:00:20:00` -> `01:00:30:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (240f). |
| `RECON-004` | SC04 | `unchanged` | `01:00:30:00` -> `01:00:40:00` | `01:00:30:00` -> `01:00:40:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (240f). |
