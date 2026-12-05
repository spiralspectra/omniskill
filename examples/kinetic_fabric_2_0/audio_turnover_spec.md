# Pro Tools AAF/BWF Audio Turnover & Picture-Lock Recon Spec — `The Kinetic Fabric: Grounded Innovation`

- **Domain Archetype**: `kinetic_action`
- **Turnover Format**: `aaf_linked_bwf`
- **Sample Rate / Bit Depth**: `48000 Hz / 24-bit BWF`
- **Frame Rate / Pull Mode**: `24 fps` (`no_pull_true_24`)
- **Audio Handle Pulls**: `144 frames`
- **Leader Sync**: 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **Total BWF Stem Clips**: `24`
- **Total Recon Delta**: `0f` (`ZERO DRIFT VERIFIED`)
- **Telemetry Token**: `[AUDIO_TURNOVER: format=aaf_linked_bwf | 48000Hz/24b | fps=24 | pull=no_pull_true_24 | handles=144f | 2pop=00:59:58:00 | ffoa=01:00:00:00 | buses=6 | clips=24 | recon_delta=0f | zero_drift=True]`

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
| SC01 | The Microscopic Weave | `01:00:00:00` -> `01:00:08:00` | `00:59:54:00` -> `01:00:14:00` (`±144f`) | 192f | `060A2B3401010105-81A19CBF4288` | `0.55` | `0.000 ms` |
| SC02 | The Airflow Ignition | `01:00:08:00` -> `01:00:16:00` | `01:00:02:00` -> `01:00:22:00` (`±144f`) | 192f | `060A2B3401010105-E04B8CED198F` | `0.55` | `0.000 ms` |
| SC03 | The Aerodynamic Deflection | `01:00:16:00` -> `01:00:24:00` | `01:00:10:00` -> `01:00:30:00` (`±144f`) | 192f | `060A2B3401010105-FA0752260BB2` | `0.55` | `0.000 ms` |
| SC04 | The Deceleration & The Form Lock | `01:00:24:00` -> `01:00:32:00` | `01:00:18:00` -> `01:00:38:00` (`±144f`) | 192f | `060A2B3401010105-2CC41764ED84` | `0.55` | `0.000 ms` |

## Picture-Lock Re-Conform Change-List
| Event ID | Scene | Opcode | Old In -> Out | New In -> Out | Delta | Affected Stems | Notes |
|---|---|---|---|---|---|---|---|
| `RECON-001` | SC01 | `unchanged` | `01:00:00:00` -> `01:00:08:00` | `01:00:00:00` -> `01:00:08:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (192f). |
| `RECON-002` | SC02 | `unchanged` | `01:00:08:00` -> `01:00:16:00` | `01:00:08:00` -> `01:00:16:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (192f). |
| `RECON-003` | SC03 | `unchanged` | `01:00:16:00` -> `01:00:24:00` | `01:00:16:00` -> `01:00:24:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (192f). |
| `RECON-004` | SC04 | `unchanged` | `01:00:24:00` -> `01:00:32:00` | `01:00:24:00` -> `01:00:32:00` | `+0f` | `DX,FX,AMB,MX,VO,AD` | Picture-lock verified unchanged (192f). |
