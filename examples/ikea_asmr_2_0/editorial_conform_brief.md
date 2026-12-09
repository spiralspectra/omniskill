# Online Editorial Conform & Multi-Channel Trafficking Brief — `ARCH6680829H`

- **Manifest Version**: `2.31.0`
- **Domain Archetype**: `architectural_sanctuary`
- **Ad-ID Root**: `ARCH6680829H`
- **Broadcast Leader**: Head Slate `00:59:50:00` | 2-Pop `00:59:58:00` | FFOA `01:00:00:00`
- **SCTE-35 Splice PTS (90kHz)**: `326880000`
- **Total Program Frames**: `768`
- **Max Frame Drift / Status**: `0f` (`CONFORM LOCKED (0f DRIFT)`)

## 3-Base Timecode Conform Matrix (NLE / FFOA / VFX 1001 Pull)
| Scene | NLE TC (00:00) | FFOA TC (01:00) | VFX 1001 Pull | Promoted Take | NLE Frames | VFX Frames | Drift | Status |
|---|---|---|---|---|---|---|---|---|
| SC01 | `00:00:00:00` -> `00:00:08:00` | `01:00:00:00` -> `01:00:08:00` | `1001-1208` | `SC01_T1` | 192f | 192f | 0f | `locked` |
| SC02 | `00:00:08:00` -> `00:00:16:00` | `01:00:08:00` -> `01:00:16:00` | `1001-1208` | `SC02_T2` | 192f | 192f | 0f | `locked` |
| SC03 | `00:00:16:00` -> `00:00:24:00` | `01:00:16:00` -> `01:00:24:00` | `1001-1208` | `SC03_T2` | 192f | 192f | 0f | `locked` |
| SC04 | `00:00:24:00` -> `00:00:32:00` | `01:00:24:00` -> `01:00:32:00` | `1001-1208` | `SC04_T1` | 192f | 192f | 0f | `locked` |

## Multi-Channel Mezzanine Trafficking Matrix
| Destination | Ad-ID | Resolution | Aspect | Codec / Container | Bitrate | Loudness | Safe Title | Clearcast/ARPP |
|---|---|---|---|---|---|---|---|---|
| `linear_broadcast` | `ARCH6680829H` | `1920x1080` | `16:9` | `MXF OP1a / ProRes 422 HQ` | `50 Mbps` | `-23.0 LUFS` | `90%` | `True` |
| `ctv_streaming` | `ARCH6680829HC` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.1` | `15 Mbps` | `-23.0 LUFS` | `93%` | `True` |
| `youtube_instream` | `ARCH6680829HY` | `1920x1080` | `16:9` | `MP4 / H.264 High@L4.2` | `20 Mbps` | `-14.0 LUFS` | `93%` | `False` |
| `social_vertical_9x16` | `ARCH6680829HV` | `1080x1920` | `9:16` | `MP4 / H.264 High@L4.1` | `12 Mbps` | `-14.0 LUFS` | `90%` | `False` |

## IAB VAST 4.2 Tracking Beacons
| Event | Offset (s) | Endpoint Template |
|---|---|---|
| `start` | `0.00s` | `https://track.omni-adserver.example/vast42?ad_id=ARCH6680829H&event=start&cb=[CACHEBUSTING]` |
| `firstQuartile` | `8.00s` | `https://track.omni-adserver.example/vast42?ad_id=ARCH6680829H&event=firstQuartile&cb=[CACHEBUSTING]` |
| `midpoint` | `16.00s` | `https://track.omni-adserver.example/vast42?ad_id=ARCH6680829H&event=midpoint&cb=[CACHEBUSTING]` |
| `thirdQuartile` | `24.00s` | `https://track.omni-adserver.example/vast42?ad_id=ARCH6680829H&event=thirdQuartile&cb=[CACHEBUSTING]` |
| `complete` | `32.00s` | `https://track.omni-adserver.example/vast42?ad_id=ARCH6680829H&event=complete&cb=[CACHEBUSTING]` |
| `skip` | `5.00s` | `https://track.omni-adserver.example/vast42?ad_id=ARCH6680829H&event=skip&cb=[CACHEBUSTING]` |
