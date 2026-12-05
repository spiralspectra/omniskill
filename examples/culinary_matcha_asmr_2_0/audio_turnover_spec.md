# Pro Tools AAF/BWF Audio Turnover & Picture-Lock Recon Spec — `Artisanal Japanese Culinary Ceremonial M`

- **Domain Archetype**: `culinary_asmr`
- **Turnover Format**: `aaf_linked_bwf`
- **Sample Rate / Bit Depth**: `96000 Hz / 24-bit BWF`
- **Frame Rate / Pull Mode**: `24 fps` (`no_pull_true_24`)
- **Audio Handle Pulls**: `144 frames`
- **Leader Sync**: 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **Total BWF Stem Clips**: `12`
- **Total Recon Delta**: `0f` (`ZERO DRIFT VERIFIED`)
- **Telemetry Token**: `[AUDIO_TURNOVER: format=aaf_linked_bwf | 96000Hz/24b | fps=24 | pull=no_pull_true_24 | handles=144f | 2pop=00:59:58:00 | ffoa=01:00:00:00 | buses=6 | clips=12 | recon_delta=0f | zero_drift=True]`

## Pro Tools Bus & VCA Routing Matrix
| Track # | Track Name | Width | VCA Group | Bus Output | LUFS Target | Sample Rate | Bit Depth |
|---|---|---|---|---|---|---|---|
| 1 | `A1-A2_DX_Dialogue` | `Mono/Stereo` | `VCA_DX` | `DX` | `-23.0 LUFS` | `96000 Hz` | `24-bit` |
| 2 | `A3-A4_FX_HardDesign` | `Stereo` | `VCA_FX` | `FX` | `-23.0 LUFS` | `96000 Hz` | `24-bit` |
| 3 | `A5-A6_AMB_RoomTone` | `5.1 / Stereo` | `VCA_AMB` | `AMB` | `-30.0 LUFS` | `96000 Hz` | `24-bit` |
| 4 | `A7-A8_MX_ScoreStems` | `Stereo` | `VCA_MX` | `MX` | `-26.0 LUFS` | `96000 Hz` | `24-bit` |
| 5 | `A9_VO_Narration` | `Mono` | `VCA_VO` | `VO` | `-23.0 LUFS` | `96000 Hz` | `24-bit` |
| 6 | `A10_AD_AudioDesc` | `Mono` | `VCA_AD` | `AD` | `-23.0 LUFS` | `96000 Hz` | `24-bit` |

## Scene AAF/BWF Handle Pull Matrix
| Scene | Title | Cut In -> Out | Pull In -> Out (Handles) | Frames | BWF UMID Prefix | Phase Min | Drift (ms) |
|---|---|---|---|---|---|---|---|
| SC01 | Artisanal Japanese Culinary Ceremonial M - Initiation | `01:00:00:00` -> `01:00:05:00` | `00:59:54:00` -> `01:00:11:00` (`±144f`) | 120f | `060A2B3401010105-CCDC544FEE27` | `0.70` | `0.000 ms` |
| SC02 | Artisanal Japanese Culinary Ceremonial M - Climax | `01:00:05:00` -> `01:00:10:00` | `00:59:59:00` -> `01:00:16:00` (`±144f`) | 120f | `060A2B3401010105-0922DE36EAF0` | `0.70` | `0.000 ms` |

## Picture-Lock Re-Conform Change-List
| Event ID | Scene | Opcode | Old In -> Out | New In -> Out | Delta | Affected Stems | Notes |
|---|---|---|---|---|---|---|---|
| `RECON-001` | SC01 | `unchanged` | `01:00:00:00` -> `01:00:05:00` | `01:00:00:00` -> `01:00:05:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (120f). |
| `RECON-002` | SC02 | `unchanged` | `01:00:05:00` -> `01:00:10:00` | `01:00:05:00` -> `01:00:10:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (120f). |
