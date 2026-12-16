# Production Sound Mixer Operational Brief: Cyberpunk Neon-Lit High-Speed Electric M

**Production Sound Token:** `SND-B30EB8A785`  
**Domain Archetype:** `automotive_robotics` | **Storytelling Mode:** `Mode A`  
**Clearance Status:** `CLEARED` | **Production Cleared:** `YES`  
**Open Sound Holds:** `0`

## 1. Acoustic & Sound-Roll Executive Summary

| Metric | Value | Compliance Ceiling/Floor | Status |
|---|---|---|---|
| Peak RT60 Reverberation | `0.539 s` | <= `0.85 s` | PASS |
| Minimum D/R Ratio | `+19.5 dB` | >= `0.0 dB` | PASS |
| Maximum Composite Noise | `26.1 dBA` | <= `38.0 dBA` (ADR <= 52.0 dBA) | PASS |
| Minimum Dialogue SNR | `41.1 dB` | >= `24.0 dB` | PASS |
| Residual Boom/Lav Delay | `0.000 ms` | <= `1.50 ms` | PASS |
| Total Estimated Storage | `0.309 GB` | Multi-Track BWF Roll | CLEARED |

## 2. Boom vs. Lav Comb-Filter & Phase Alignment Protocol
- **Speed of Sound Constant:** `343.2 m/s` at 20°C standard atmosphere.
- **Delay Compensation:** Hardware delay must be inserted on lav tracks matching boom propagation travel.
- **3:1 Acoustic Bleed Rule:** Talent spacing must exceed 3x mic-to-mouth distance to prevent inter-microphone phasing.
- **Boom Shadows & Camera Line:** Boom tip must maintain >= 0.15 m above active frame top, with key light >= 35.0° elevation.

## 3. Scene-by-Scene Production Sound Matrix

| Scene | Room / Location | RT60 | Noise Floor | Dialogue SNR | Boom Delay | Comb Notch | Status |
|---|---|---|---|---|---|---|---|
| S01 | Stage Hangar A Acoustic Baffle | `0.54s` | `26.1dBA` | `41.1dB` | `0.00ms` | `195.0Hz` | `CLEARED` |
| S02 | Stage Hangar A Acoustic Baffle | `0.54s` | `26.1dBA` | `41.1dB` | `0.00ms` | `195.0Hz` | `CLEARED` |

## 5. Sound Mixer Sign-Off Checklist
- [x] 60-Second Head/Tail Room Tone captured on all ISO tracks.
- [x] BWF Timecode synchronized to 24.00 fps Genlock master clock.
- [x] Wireless lavalier transmitters coordinate with RF spectrum coordinator (zero IMD3 collisions).
- [x] Boom shadow inspection verified with Key Grip and Gaffer.
