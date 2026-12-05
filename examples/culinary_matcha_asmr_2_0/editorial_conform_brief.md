# Online Editorial Conform & Multi-Channel Trafficking Brief — `CULN3601403H`

- **Manifest Version**: `2.27.0`
- **Domain Archetype**: `culinary_asmr`
- **Ad-ID Root**: `CULN3601403H`
- **Broadcast Leader**: Head Slate `00:59:50:00` | 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **SCTE-35 Splice PTS (90kHz)**: `324900000`
- **Total Program Frames**: `240`
- **Max Frame Drift / Status**: `0f` (`CONFORM LOCKED (0f DRIFT)`)

## 3-Base Timecode Conform Matrix (NLE / FFOA / VFX 1001 Pull)
| Scene | NLE TC (00:00) | FFOA TC (01:00) | VFX 1001 Pull | Promoted Take | NLE Frames | VFX Frames | Drift | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | `00:00:00:00` -> `00:00:05:00` | `01:00:00:00` -> `01:00:05:00` | `1001-1136` | `SC01_T2` | 120f | 120f | 0f | `locked` |
| SC02 | `00:00:05:00` -> `00:00:10:00` | `01:00:05:00` -> `01:00:10:00` | `1001-1136` | `SC02_T3` | 120f | 120f | 0f | `locked` |

## Multi-Channel Mezzanine Trafficking Matrix
| Destination | Ad-ID | Resolution | Aspect | Codec / Container | Bitrate | Loudness | Safe Title | Clearcast/ARPP |
|---|---|---|---|---|---|---|---|---|
| `linear_broadcast` | `CULN3601403H` | `1920x1080` | `16:9` | `MXF OP1a / ProRes 422 HQ` | `50 Mbps` | `-23.0 LUFS` | `90%` | `True` |
| `ctv_streaming` | `CULN3601403HC` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.1` | `15 Mbps` | `-23.0 LUFS` | `93%` | `True` |
| `youtube_instream` | `CULN3601403HY` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.2` | `20 Mbps` | `-14.0 LUFS` | `93%` | `False` |
| `social_vertical_9x16` | `CULN3601403HV` | `1080x1920` | `9:16` | `MP4 / H.264 High@L4.1` | `12 Mbps` | `-14.0 LUFS` | `90%` | `False` |

## IAB VAST 4.2 Tracking Beacons
| Event | Offset (s) | Endpoint Template |
|---|---|---|
| `start` | `0.00s` | `https://track.omni-adserver.example/vast42?ad_id=CULN3601403H&event=start&cb=[CACHEBUSTING]` |
| `firstQuartile` | `2.50s` | `https://track.omni-adserver.example/vast42?ad_id=CULN3601403H&event=firstQuartile&cb=[CACHEBUSTING]` |
| `midpoint` | `5.00s` | `https://track.omni-adserver.example/vast42?ad_id=CULN3601403H&event=midpoint&cb=[CACHEBUSTING]` |
| `thirdQuartile` | `7.50s` | `https://track.omni-adserver.example/vast42?ad_id=CULN3601403H&event=thirdQuartile&cb=[CACHEBUSTING]` |
| `complete` | `10.00s` | `https://track.omni-adserver.example/vast42?ad_id=CULN3601403H&event=complete&cb=[CACHEBUSTING]` |
| `skip` | `2.00s` | `https://track.omni-adserver.example/vast42?ad_id=CULN3601403H&event=skip&cb=[CACHEBUSTING]` |
