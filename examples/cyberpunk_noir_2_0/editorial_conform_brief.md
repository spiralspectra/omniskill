# Online Editorial Conform & Multi-Channel Trafficking Brief — `AUTO6668901H`

- **Manifest Version**: `2.31.0`
- **Domain Archetype**: `automotive_robotics`
- **Ad-ID Root**: `AUTO6668901H`
- **Broadcast Leader**: Head Slate `00:59:50:00` | 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **SCTE-35 Splice PTS (90kHz)**: `324900000`
- **Total Program Frames**: `240`
- **Max Frame Drift / Status**: `0f` (`CONFORM LOCKED (0f DRIFT)`)

## 3-Base Timecode Conform Matrix (NLE / FFOA / VFX 1001 Pull)
| Scene | NLE TC (00:00) | FFOA TC (01:00) | VFX 1001 Pull | Promoted Take | NLE Frames | VFX Frames | Drift | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | `00:00:00:00` -> `00:00:05:00` | `01:00:00:00` -> `01:00:05:00` | `1001-1144` | `SC01_T1` | 120f | 120f | 0f | `locked` |
| SC02 | `00:00:05:00` -> `00:00:10:00` | `01:00:05:00` -> `01:00:10:00` | `1001-1144` | `SC02_T3` | 120f | 120f | 0f | `locked` |

## Multi-Channel Mezzanine Trafficking Matrix
| Destination | Ad-ID | Resolution | Aspect | Codec / Container | Bitrate | Loudness | Safe Title | Clearcast/ARPP |
|---|---|---|---|---|---|---|---|---|
| `linear_broadcast` | `AUTO6668901H` | `1920x1080` | `16:9` | `MXF OP1a / ProRes 422 HQ` | `50 Mbps` | `-24.0 LUFS` | `90%` | `True` |
| `ctv_streaming` | `AUTO6668901HC` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.1` | `15 Mbps` | `-24.0 LUFS` | `93%` | `True` |
| `youtube_instream` | `AUTO6668901HY` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.2` | `20 Mbps` | `-14.0 LUFS` | `93%` | `False` |
| `social_vertical_9x16` | `AUTO6668901HV` | `1080x1920` | `9:16` | `MP4 / H.264 High@L4.1` | `12 Mbps` | `-14.0 LUFS` | `90%` | `False` |
| `theatrical_preshow` | `AUTO6668901HD` | `1998x1080` | `1.85:1` | `SMPTE DCP MXF / JPEG2000` | `250 Mbps` | `-27.0 LUFS` | `95%` | `False` |

## IAB VAST 4.2 Tracking Beacons
| Event | Offset (s) | Endpoint Template |
|---|---|---|
| `start` | `0.00s` | `https://track.omni-adserver.example/vast42?ad_id=AUTO6668901H&event=start&cb=[CACHEBUSTING]` |
| `firstQuartile` | `2.50s` | `https://track.omni-adserver.example/vast42?ad_id=AUTO6668901H&event=firstQuartile&cb=[CACHEBUSTING]` |
| `midpoint` | `5.00s` | `https://track.omni-adserver.example/vast42?ad_id=AUTO6668901H&event=midpoint&cb=[CACHEBUSTING]` |
| `thirdQuartile` | `7.50s` | `https://track.omni-adserver.example/vast42?ad_id=AUTO6668901H&event=thirdQuartile&cb=[CACHEBUSTING]` |
| `complete` | `10.00s` | `https://track.omni-adserver.example/vast42?ad_id=AUTO6668901H&event=complete&cb=[CACHEBUSTING]` |
| `skip` | `2.00s` | `https://track.omni-adserver.example/vast42?ad_id=AUTO6668901H&event=skip&cb=[CACHEBUSTING]` |
