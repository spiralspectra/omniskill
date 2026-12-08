# Online Editorial Conform & Multi-Channel Trafficking Brief — `KINA3258905H`

- **Manifest Version**: `2.30.0`
- **Domain Archetype**: `kinetic_action`
- **Ad-ID Root**: `KINA3258905H`
- **Broadcast Leader**: Head Slate `00:59:50:00` | 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **SCTE-35 Splice PTS (90kHz)**: `326880000`
- **Total Program Frames**: `768`
- **Max Frame Drift / Status**: `0f` (`CONFORM LOCKED (0f DRIFT)`)

## 3-Base Timecode Conform Matrix (NLE / FFOA / VFX 1001 Pull)
| Scene | NLE TC (00:00) | FFOA TC (01:00) | VFX 1001 Pull | Promoted Take | NLE Frames | VFX Frames | Drift | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | `00:00:00:00` -> `00:00:08:00` | `01:00:00:00` -> `01:00:08:00` | `1001-1216` | `SC01_T4` | 192f | 192f | 0f | `locked` |
| SC02 | `00:00:08:00` -> `00:00:16:00` | `01:00:08:00` -> `01:00:16:00` | `1001-1216` | `SC02_T2` | 192f | 192f | 0f | `locked` |
| SC03 | `00:00:16:00` -> `00:00:24:00` | `01:00:16:00` -> `01:00:24:00` | `1001-1216` | `SC03_T3` | 192f | 192f | 0f | `locked` |
| SC04 | `00:00:24:00` -> `00:00:32:00` | `01:00:24:00` -> `01:00:32:00` | `1001-1216` | `SC04_T2` | 192f | 192f | 0f | `locked` |

## Multi-Channel Mezzanine Trafficking Matrix
| Destination | Ad-ID | Resolution | Aspect | Codec / Container | Bitrate | Loudness | Safe Title | Clearcast/ARPP |
|---|---|---|---|---|---|---|---|---|
| `linear_broadcast` | `KINA3258905H` | `1920x1080` | `16:9` | `MXF OP1a / ProRes 422 HQ` | `50 Mbps` | `-24.0 LUFS` | `90%` | `True` |
| `ctv_streaming` | `KINA3258905HC` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.1` | `15 Mbps` | `-24.0 LUFS` | `93%` | `True` |
| `youtube_instream` | `KINA3258905HY` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.2` | `20 Mbps` | `-14.0 LUFS` | `93%` | `False` |
| `social_vertical_9x16` | `KINA3258905HV` | `1080x1920` | `9:16` | `MP4 / H.264 High@L4.1` | `12 Mbps` | `-14.0 LUFS` | `90%` | `False` |
| `theatrical_preshow` | `KINA3258905HD` | `1998x1080` | `1.85:1` | `SMPTE DCP MXF / JPEG2000` | `250 Mbps` | `-27.0 LUFS` | `95%` | `False` |

## IAB VAST 4.2 Tracking Beacons
| Event | Offset (s) | Endpoint Template |
|---|---|---|
| `start` | `0.00s` | `https://track.omni-adserver.example/vast42?ad_id=KINA3258905H&event=start&cb=[CACHEBUSTING]` |
| `firstQuartile` | `8.00s` | `https://track.omni-adserver.example/vast42?ad_id=KINA3258905H&event=firstQuartile&cb=[CACHEBUSTING]` |
| `midpoint` | `16.00s` | `https://track.omni-adserver.example/vast42?ad_id=KINA3258905H&event=midpoint&cb=[CACHEBUSTING]` |
| `thirdQuartile` | `24.00s` | `https://track.omni-adserver.example/vast42?ad_id=KINA3258905H&event=thirdQuartile&cb=[CACHEBUSTING]` |
| `complete` | `32.00s` | `https://track.omni-adserver.example/vast42?ad_id=KINA3258905H&event=complete&cb=[CACHEBUSTING]` |
| `skip` | `5.00s` | `https://track.omni-adserver.example/vast42?ad_id=KINA3258905H&event=skip&cb=[CACHEBUSTING]` |
