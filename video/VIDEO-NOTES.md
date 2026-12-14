# VIDEO-NOTES — QNX 8.0 6-DoF ROV Hackathon Demo (`v2` — Hallmark `Midnight`)

- **Project:** Deterministic 6-DoF ROV Flight Control & Fault-Tolerant QP Allocator on QNX 8.0 (*QNX Global Hackathon 2026 — Robotics & Medical Track*)
- **Repository:** `https://github.com/Teaquilla/qnx-rov-6dof-control`
- **Production Branch:** `demo-video` (isolated strictly under `video/`; zero modifications to QNX C11/Python application code)
- **Active Release:** **`v2`** — Visual redesign using **Hallmark `Midnight`** (*by request*: OKLCH deep-indigo editorial instrument aesthetic, single variable font family `Mona Sans`, sharp `0 px` geometry, single cool azure accent `< 5%` screen area, zero AI-slop decorative patterns). Preserved `v1` baseline artifacts remain untouched alongside `v2`.
- **Final Runtime:** **`02:45.00`** (`165.000 s` = `4,950` frames @ `30 fps` — inside `2:30–2:50` target, strictly `< 3:00` hard cap)
  - Edited voiceover track: `161.220 s` (including `0.40 s` post-word tail hold after *"Thank you for watching!"*)
  - Silent branded End Card: `3.780 s` (`02:41.22 – 02:45.00`)
- **Primary Source Clip (Read-Only):** `2026-12-14 10-41-49.mp4` (`175.000 s`, `1920x1080` 60 fps H.264 High, active `1440x1080` 4:3 webcam region, AAC `48 kHz` stereo; raw loudness `-45.4 LUFS`, true peak `-23.5 dBFS`). Never modified, renamed, or deleted.

---

## 1. Deliverables Summary

### Current Release (`v2` — Hallmark `Midnight`)

| Deliverable | Repo-Relative Path | Format / Spec | Notes |
| :--- | :--- | :--- | :--- |
| **Final Demo Video (`v2`)** | `video/out/qnx-rov-demo-v2.mp4` *(gitignored)* | `1920x1080`, `30 fps`, H.264 High (`CRF 18`, `yuv420p`, `bt709`), AAC-LC `192 kbps` (`48 kHz` stereo), `-movflags +faststart`, `14.21 MB`, `02:45.00` | Hallmark `Midnight` visual system, mastered audio **Preset B** (`-14.3 LUFS`, `LRA 2.8 LU`, `-1.2 dBTP`), full-res `1080x1080` PiP |
| **Subtitles (`v2`, `.srt`)** | `video/qnx-rov-demo-v2.srt` | UTF-8 SubRip, `42` cues (`SHA-256: 4E5F5484...`) | 100% verbatim match to burned-in captions & final narration; `<= 42` chars/line, max 2 lines, zero orphan words |
| **Thumbnail (`v2`)** | `video/qnx-rov-thumbnail-v2.png` | `1280x720` PNG (`rgb24`, `87.0 KB`) | Hallmark `Midnight` editorial composition (`Mona Sans 300 Expanded`, `0 / 3,000`, `7.0 ms`, `99 / 100`), bottom-right clear for platform timestamp |
| **Editable Video Project** | `video/` (`index.html`, `compositions/*.html`, `thumbnail_v2.html`, `scripts/build_midnight_v2.py`, `scripts/build_thumbnail_v2.py`, `data/*.json`) | HyperFrames `0.10.43` + local GSAP `3.15.0` + local `MonaSans-Variable.woff2` (SIL OFL 1.1) | Self-contained offline project (`npx --no-install hyperframes preview` / `npx --no-install hyperframes check --json`) |
| **Production Notes** | `video/VIDEO-NOTES.md` | Markdown | Cut list, `v2` Midnight spec, privacy/framing log, transcript edits, licenses, tool versions, exact render commands, QA verification |

### Preserved Baseline (`v1` — Untouched Archive)

| Artifact | Repo-Relative Path | Spec | Status |
| :--- | :--- | :--- | :--- |
| Baseline Demo Video (`v1`) | `video/out/qnx-rov-demo-v1.mp4` *(gitignored)* | `1920x1080`, `30 fps`, `18.41 MB`, `02:45.00` | Preserved untouched |
| Baseline Subtitles (`v1`) | `video/qnx-rov-demo-v1.srt` | UTF-8 SubRip, `42` cues | Preserved untouched |
| Baseline Thumbnail (`v1`) | `video/qnx-rov-thumbnail.png` | `1280x720` PNG (`423 KB`) | Preserved untouched |

---

## 2. Visual Redesign Notes (`v2` — Hallmark `Midnight`)

- **Theme Selection:** Hallmark `Midnight` (*by request*) — calibrated for calm, authoritative real-time telemetry without dark-mode dashboard clichés.
- **Color & Surface Tokens (OKLCH):**
  - Stepped indigo-ink paper layers: `--color-paper: oklch(14% 0.048 264)`, `--color-paper-2: oklch(18.5% 0.052 264)`, `--color-paper-3: oklch(23% 0.055 264)`.
  - High-contrast cool paper ink (`--color-ink`, `--color-ink-2`, `--color-muted`) and crisp `1 px` rules (`--color-rule`, `--color-rule-2`).
  - **Single cold accent:** `--color-accent: oklch(80% 0.11 230)` kept strictly under `5%` of screen area (2 px meter rules, active histogram/trace series, key progress bar). Zero warm neon accents, zero glows, zero gradients, zero cyber grids.
- **Typography (`MonaSans-Variable.woff2`, SIL OFL 1.1):**
  - Bundled locally from official `github/mona-sans` `v2.0.27` (`MonaSansVF[wdth,opsz,wght].woff2`, `307,976 B`).
  - Verified OpenType `fvar` axes: `wdth` (`75–125`), `wght` (`200–900`), `opsz` (`0–100`); verified live Chrome expansion (`1.148x` width at `font-stretch: 125%; font-weight: 300` vs `100% / 400`) and native `μ` (`U+03BC`), `×`, `−`, `°`, `0–9` (`tabular-nums`) glyphs with zero system font fallback.
  - Display headlines (`H1`/`H2`) and monumental proof figures (`.fig`, up to `120–144 px`) use `Mona Sans 300 Expanded (125%)`; body, tables, terminal/code wells, and burned-in captions use `Mona Sans 400/500 (100%)`.
- **Anti-Slop Floor Compliance:**
  - Zero eyebrow pills, zero tracked ALL-CAPS labels (calm sentence case throughout), zero middle-dot meta strings (`•`), zero decorative status dots, zero colored mid-headline words, zero card-inside-card borders, zero hand-drawn macOS traffic-light dots (`● ● ●`), and sharp `0 px` radii everywhere (`--radius-card: 0; --radius-pill: 0`, including PiP frame and caption plates).
  - Static check (`sloplint.mjs --genre atmospheric` across `index.html`, all 7 `compositions/*.html`, and `thumbnail_v2.html`): **`0 FAIL, 0 REFLEX, 0 WARN, 0 REJECTED, 1 NOTE`** (`copy: verbatim` em-dash in `captions.html`, exit `0`, zero waivers).
  - Mathematical WCAG 2.1 check across all 12 OKLCH `Midnight` surface/ink pairs: **100% WCAG AAA (`7.10:1` to `17.27:1`)**.

---

## 3. Final Cut List & Source Timecodes

All 10 kept audio segments were assembled from read-only `2026-12-14 10-41-49.mp4` at word boundaries using `40 ms` (`0.040 s`) triangular `acrossfade` joins (`9` joins = `-0.360 s` overlap) in 32-bit PCM intermediate precision (`video/data/timeline_spec.json`). Identical locked timeline across `v1` and `v2`.

### Kept Timeline Segments (`161.220 s` Narration + `3.780 s` End Card = `165.000 s`)

| Seg # | Segment ID | Source In–Out (`2026-12-14 10-41-49.mp4`) | Seg Dur | Timeline Out (`02:45.00`) | Beats Covered & Visual Mode |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `seg01_s1` | `00:05.380 – 00:28.280` | `22.900 s` | `00:00.000 – 00:22.900` | **Beats 01–02** (Hook & 5-Process QNX Architecture) — **Full-res `1080x1080` PiP ON** (`00:00.00 – 00:22.86`) |
| 2 | `seg02_s2` | `00:28.860 – 00:56.200` | `27.340 s` | `00:22.860 – 00:50.200` | **Beats 03–04** (Zero-Heap C11/`qcc` & `_IO_MAX`/200 Hz IPC) — Full-screen motion graphics |
| 3 | `seg03_s3` | `00:57.150 – 01:29.500` | `32.350 s` | `00:50.160 – 01:22.510` | **Beats 05–06** (Signature Wipe #1 + R4 Default Prio vs `SCHED_FIFO` + QEMU disclaimer) — Full-screen |
| 4 | `seg04_s4a` | `01:30.620 – 01:45.950` | `15.330 s` | `01:22.470 – 01:37.800` | **Beat 07 + Beat 08a** (Signature Wipe #2 + Demo C / R5 `SIGKILL` to `dob_node`) — Full-screen |
| 5 | `seg05_s4b` | `01:46.420 – 02:02.950` | `16.530 s` | `01:37.760 – 01:54.290` | **Beat 08b** (`demo_c_fault.csv` 2,400-step trace, 5-tick fallback, `7.017 ms` respawn) — Full-screen |
| 6 | `seg06_s5a` | `02:03.680 – 02:12.850` | `9.170 s` | `01:54.250 – 02:03.420` | **Beat 09a** (Signature Wipe #3 + 100-seed paired Monte Carlo S2 intro) — Full-screen |
| 7 | `seg07_s5b` | `02:13.620 – 02:30.980` | `17.360 s` | `02:03.380 – 02:20.740` | **Beat 09b + Beat 10a** (`99 / 100` S2 wins, `0.0000 rad` S4 T0 loss, M4 SciPy BVLS intro) — Full-screen |
| 8 | `seg08_s5c` | `02:32.120 – 02:40.300` | `8.180 s` | `02:20.700 – 02:28.880` | **Beat 10b** (`5.588e−09` gap, `R1b` 100k iters, `R6` 8-decimal `0.00000000` parity) — Full-screen |
| 9 | `seg09_s6a` | `02:40.920 – 02:51.000` | `10.080 s` | `02:28.840 – 02:38.920` | **Beat 11** (`V&V40` / Colab / Codelab — **PiP ON `02:28.84 – 02:37.70`**, fades out before Flub #4) + Beat 12a |
| 10 | `seg10_s6b` | `02:51.660 – 02:54.000` | `2.340 s` | `02:38.880 – 02:41.220` | **Beat 12b** (Quickstart commands + `0.40 s` tail hold after *"Thank you for watching!"*) — Full-screen |
| — | `end_card` | *(Generated in HyperFrames)* | `3.780 s` | `02:41.220 – 02:45.000` | **Beat 13** (Silent Branded End Card — title, tagline, GitHub URL, credibility footer) |

### Removed Windows (11 Surgical Word-Boundary Trims)

| Cut # | Type | Removed Source Window | Trimmed | Rationale & Visual Cover |
| :---: | :--- | :---: | :---: | :--- |
| 1 | False start + throat clear | `00:00.000 – 00:05.380` | `-5.38 s` | Removed Take 1 false start (*"Autonomous underwater ROV"*) + cough/throat clear; opens cleanly on Take 2. |
| 2 | Excess pause (S1 → S2) | `00:28.280 – 00:28.860` | `-0.58 s` | Tightened inter-scene pause; PiP fades out smoothly into full-screen Beat 03. |
| 3 | Excess pause (S2 → S3) | `00:56.200 – 00:57.150` | `-0.95 s` | Tightened inter-scene pause for Signature Wipe #1 (`700 ms`). |
| 4 | Excess pause (S3 → S4) | `01:29.500 – 01:30.620` | `-1.12 s` | Tightened inter-scene pause for Signature Wipe #2 (`700 ms`). |
| 5 | **Micro-flub #1** (`con-`) | `01:45.950 – 01:46.420` | `-0.47 s` | Removed partial syllable *"con-"* before `ctrl_node`; covered by full-screen Beat 08 (`40 ms` crossfade). |
| 6 | Excess pause (S4 → S5) | `02:02.950 – 02:03.680` | `-0.73 s` | Tightened inter-scene pause for Signature Wipe #3 (`700 ms`). |
| 7 | **Micro-flub #2** (`na-if... if`) | `02:12.850 – 02:13.620` | `-0.77 s` | Removed repeated syllable hesitation before *"clipping"*; covered by full-screen Beat 09 (`40 ms` crossfade). |
| 8 | **Micro-flub #3** (`tim-`) | `02:30.980 – 02:32.120` | `-1.14 s` | Removed isolated *"tim-"* + dead air before *"times 10 to the minus 9"*; covered by full-screen Beat 10 (also hides `02:30–02:32` hand movement). |
| 9 | Excess pause (S5 → S6) | `02:40.300 – 02:40.920` | `-0.62 s` | Tightened pause into Closing Beat 11 as PiP returns. |
| 10 | **Micro-flub #4** (`repro-`) | `02:51.000 – 02:51.660` | `-0.66 s` | Removed partial *"repro-"* + breath before *"reproducible"*; PiP already exited cleanly at `02:49.80` (source), covered by full-screen Beat 12 (`40 ms` crossfade). |
| 11 | Trailing dead air | `02:54.000 – 02:55.000` | `-1.00 s` | Kept `0.40 s` natural post-word tail after `"watching!"`, then dissolved cleanly to Beat 13 End Card. |

---

## 4. Privacy, Framing & Transcript Corrections

- **Privacy & Secret Scan (Phase 0 & Phase 6 `v2`):**
  - Source webcam footage (`2026-12-14 10-41-49.mp4`): plain dark backdrop only — zero browser tabs, OS notifications, terminal hostnames, `.env` files, API keys, or third-party PII visible.
  - All technical visuals (QNX 8.0 QEMU terminals, `include/ipc_protocol.h`, `R4`/`Demo C`/`S2`/`S4`/`M4`/`R6` charts) are rendered deterministically in HyperFrames + SVG/GSAP directly from verified repo logs/CSVs (`video/data/verified_telemetry.json`) using clean generic prompt labels (`qnxuser@qnx`) with zero local machine paths or hostnames.
  - Repo-wide Zero-Leak hygiene scan verified **`0` hits** across all non-ignored tracked files in `video/`.
- **Framing Fixes Applied:**
  - Raw OBS canvas (`1920x1080`) contained `240 px` vertical black pillarbox bars on both left and right sides of the `1440x1080` webcam frame.
  - Cropped tightly to `crop=1080:1080:420:0` (full-res `1080x1080` 1:1 square, zero black bars, zero stretching) and mounted in `v2` inside a sharp-cornered `344x344 px` square PiP frame (`border-radius: 0`, `1 px` hairline rule, right safe edge `1824 px` = 5% margin) ONLY in Beats 01–02 and Beat 11, paired with frame-0 PiP posters (`pip_intro_poster.jpg`, `pip_closing_poster.jpg`, gitignored under `assets/media/`).
- **Transcript & Caption Corrections:**
  - Removed Take 1 false start and all 4 micro-flubs (`con-`, `na-if... if`, `tim-`, `repro-`) completely from audio, burned-in captions, and `video/qnx-rov-demo-v2.srt`.
  - Preserved natural minor spoken phrasing *"as a emulated"* (`01:27` source) in audio per user approval; captions & `.srt` render clean technical English (*"explicitly labeled as emulated, not bare-metal."*).
  - Normalized ASR misrecognitions of technical terms (`MsgSend`, `MsgReply`, `qcc`, `name_attach`, `_IO_MAX`, `timer_create`, `ClockCycles()`, `SCHED_FIFO`, `SIGKILL`, `dob_node`, `plant_sim`, `ctrl_node`, `alloc_node`, `waitpid`, `SciPy`, `BVLS`, `V&V40`) strictly verbatim against the approved script.

---

## 5. Audio Mastering Summary (Approved Preset B — Stronger Static Removal)

- **Music / SFX:** `none` (*voice-only*, 100% license-clean).
- **Pipeline (`video/scripts/master_audio.py`, 32-bit `pcm_s32le` intermediates):**
  1. Measured 16 pure-silence windows (`-77.3 dBFS` raw floor; detected 50 Hz full-wave rectifier/ground-loop harmonic comb at `100/150/250–1850 Hz` + broadband hiss).
  2. Pre-conditioning: `highpass=f=85:poles=2`, surgical hum notch `equalizer=f=99.6:t=q:w=18:g=-14`, `lowpass=f=15000:poles=2`.
  3. Custom Cohen-Berdugo **OM-LSA** (`NFFT=2048`, `hop=256`, Hann window, `49` tonal harmonic bins + broadband floor, `G_min = -26 dB` Preset B) eliminating static hiss & harmonic buzz while preserving natural vocal warmth.
  4. Exact 10-segment word-boundary assembly with `40 ms` triangular `acrossfade` joins.
  5. Soft downward expander (`compand`, `soft-knee=6`, `-36 dB` threshold) + subtle de-esser (`deesser=i=0.20:m=0.5:f=0.5:s=o`) + two-pass EBU R128 `loudnorm`.
  6. Final MP4 delivery encode from lossless 48 kHz WAV master with gentle `-1.4 dBFS` pre-AAC true-peak ceiling (`alimiter=limit=0.85:attack=2:release=40:level=disabled`) → AAC-LC `192 kbps`, `48 kHz` stereo.
- **Measured Directly on Final `video/out/qnx-rov-demo-v2.mp4`:**
  - Integrated Loudness: **`-14.3 LUFS`** (target `-14 LUFS`)
  - Loudness Range: **`2.8 LU`**
  - True Peak: **`-1.2 dBTP`** (strictly `<= -1.0 dBTP`, **`0` clipped samples**, DC offset `-0.000042`)
  - Opening (`0.00–0.05 s`): smooth onset (`-55.45 dBFS` RMS, `-38.64 dBFS` peak, `0.0005` max sample step — zero click)
  - All 4 Flub Seams (`97.76 s`, `123.38 s`, `140.70 s`, `158.88 s`): continuous natural speech (`-16.77` to `-17.92 dBFS` RMS, `-1.41 dBFS` peak, zero click/discontinuity)
  - End Card Tail (`161.30–165.00 s`): pure digital silence (`-120.0 dBFS`)
  - Pause Noise Floor (mastered WAV): **`-77.2 dBFS`** (`64.7 dB` effective SNR, `-32.1 dB` quieter than uncleaned `-14 LUFS` baseline)

---

## 6. Licenses (Fonts, Libraries, Media)

| Asset | Version / Files | License | Source |
| :--- | :--- | :--- | :--- |
| **Mona Sans Variable (`v2`)** | `MonaSans-Variable.woff2` (`v2.0.27`, `wdth 75–125`, `wght 200–900`, `opsz 0–100`, bundled locally in `video/assets/fonts/`) | **SIL OFL 1.1** | GitHub (`github/mona-sans`, Degarism Studio) |
| **Space Grotesk (`v1` archive)** | `600`, `700` (`.woff2`, bundled locally in `video/assets/fonts/`) | **SIL OFL 1.1** | Florian Karsten / `@fontsource/space-grotesk` |
| **Inter (`v1` archive)** | `400`, `500`, `600`, `700` (`.woff2`, bundled locally) | **SIL OFL 1.1** | Rasmus Andersson / `@fontsource/inter` |
| **JetBrains Mono (`v1` archive)** | `400`, `500`, `700` (`.woff2`, bundled locally) | **SIL OFL 1.1** | JetBrains s.r.o. / `@fontsource/jetbrains-mono` |
| **GSAP** | `3.15.0` (`video/assets/vendor/gsap.min.js`, bundled locally) | **Standard "No Charge" GSAP License** | GreenSock / Webflow |
| **Background Music / SFX** | `none` | N/A (*voice-only*) | — |
| **Presenter Narration Clip** | `2026-12-14 10-41-49.mp4` | Original author recording | User-provided read-only source |
| **Telemetry & Curves** | `video/data/verified_telemetry.json` | Project repository data (`MIT` / repo license) | Extracted verbatim from `build/qnx_bench/layer4_results.txt`, `r4_*.csv`, `demo_c_fault.csv`, `mc_results.csv`, `traj_demo_*.csv` |

---

## 7. Tool Versions & Exact Reproducible Build / Render Commands (`v2`)

### Tool Versions
- **Node.js:** `v24.21.0`
- **HyperFrames CLI:** `0.10.43`
- **GSAP:** `3.15.0` (bundled locally)
- **FFmpeg / FFprobe:** `9.0-full_build-www.gyan.dev`
- **Python:** `3.14.7` (with `numpy` & `Pillow`)
- **Headless Browser (Chrome):** `158.0.8127.109`
- **Design QA Linter:** Hallmark `sloplint.mjs` (`--genre atmospheric`, `Midnight` theme spec)

### Exact Commands (PowerShell — Cache Relocated Under `video/.cache/`)

```powershell
# 0. Relocate temp & HyperFrames frame extraction cache inside video/.cache/
$env:TEMP = "$PWD\video\.cache\tmp"
$env:TMP = "$PWD\video\.cache\tmp"
$env:HYPERFRAMES_EXTRACT_CACHE_DIR = "$PWD\video\.cache\extract"
$env:HYPERFRAMES_BROWSER_PATH = "C:\Program Files\Google\Chrome\Application\chrome.exe"

# 1. Extract verified QNX metrics & curves from project logs/CSVs
python video\scripts\extract_telemetry.py

# 2. Build full-res 1080x1080 cropped PiP clips & frame-0 posters (read-only on original MP4)
python video\scripts\build_roughcut_media.py --mode fullres --source "<path-to-2026-12-14 10-41-49.mp4>"
ffmpeg -y -i video\assets\media\pip_intro_fullres.mp4 -frames:v 1 -q:v 2 video\assets\media\pip_intro_poster.jpg
ffmpeg -y -i video\assets\media\pip_closing_fullres.mp4 -frames:v 1 -q:v 2 video\assets\media\pip_closing_poster.jpg

# 3. Master narration audio (Preset B: Stronger Static Removal, -14 LUFS, 48 kHz)
python video\scripts\master_audio.py --source "<path-to-2026-12-14 10-41-49.mp4>"

# 4. Generate Midnight v2 HyperFrames compositions, index.html, and v2 thumbnail (1280x720)
python video\scripts\build_midnight_v2.py
python video\scripts\build_thumbnail_v2.py

# 5. Run Hallmark sloplint + HyperFrames automated QA gates
node "<path-to-hallmark-skill>/scripts/sloplint.mjs" --genre atmospheric `
  video\index.html video\compositions\*.html video\thumbnail_v2.html

Push-Location video
npx --no-install hyperframes check --json

# 6. Render deterministic 1080p30 Midnight v2 master video (H.264 High, CRF 18, yuv420p, 2 workers)
npx --no-install hyperframes render `
  --output .cache\render_hf_v2.mp4 `
  --fps 30 --quality high --crf 18 --chroma-subsampling 420 --sdr `
  --video-frame-format png --workers 2 --frames-cache-dir .cache/extract
Pop-Location

# 7. Zero-loss video copy + fresh AAC 192 kbps 48 kHz master mux with -1.4 dBFS ceiling & +faststart
ffmpeg -y -i video\.cache\render_hf_v2.mp4 -i video\assets\audio\narration_mastered_B_strong.wav `
  -map 0:v:0 -map 1:a:0 -c:v copy `
  -af "alimiter=limit=0.85:attack=2:release=40:level=disabled,apad=whole_dur=165.000" `
  -c:a aac -b:a 192k -ar 48000 -ac 2 -t 165.000 -movflags +faststart `
  video\out\qnx-rov-demo-v2.mp4

# 8. Sync verified verbatim v2 subtitles
Copy-Item video\qnx-rov-demo-v1.srt video\qnx-rov-demo-v2.srt -Force
```

---

## 8. Final `v2` Pre-Export QA Verification Log (All Passed)

- **Runtime:** `165.000 s` (`02:45.00`, `4,950` frames @ `30/1 fps`, both video & audio streams exact `165.000 s`) — within `2:30–2:50`, `< 3:00` hard cap.
- **Script & Caption Parity:** All `42` cues in `video/qnx-rov-demo-v2.srt` (`SHA-256: 4E5F5484...`) match burned-in captions verbatim; zero Take-1 or flub remnants.
- **Real Metrics Only:** All numbers (`3,000 / 3,000`, `52,034.21 μs`, `87,945.12 μs`, `145.7 s`, `0 / 3,000`, `16.01 μs`, `53.64 μs`, `0 / 2,400`, `5 ticks`, `7.017 ms`, `674.00 μs`, `26.19 μs`, `6.909 ms`, `7.328 ms`, `99 / 100`, `0.779 m` vs `0.864 m`, `0.0000 rad` vs `0.0997 rad`, `5.588e−09`, `13 iterations`, `0.00000000`) pulled verbatim from `video/data/verified_telemetry.json`, with QEMU emulated & simulation disclaimers clearly shown.
- **Hallmark `sloplint.mjs` (`--genre atmospheric`):** **`0 FAIL, 0 REFLEX, 0 WARN, 0 REJECTED, 1 NOTE`** (`copy: verbatim`, exit `0`, zero waivers).
- **HyperFrames Check (`v0.10.43`):** `ok: true`, **`0 errors`**; `lint`/`runtime`/`layout`/`contrast`/`audio` all **`0 warnings`**; `craft` reports only 6 explicitly approved Golden Ratio secondary label notices (`19–25 px`) with `0` `dead_stretch`, `0` `line_unread`, `0` `first_frame_empty`. Mathematical WCAG 2.1 AAA (`7.10:1` – `17.27:1`).
- **Decoded MP4 Visual & Mobile Legibility:** Verified decoded H.264 `1920x1080` frames directly from `video/out/qnx-rov-demo-v2.mp4` (Beats 01–13) plus `360x202` 13-tile mobile contact sheet (`video/out/qa_midnight_v2/mobile_360px_grid_v2.png`) and `320x180` thumbnail card preview — **`0` black bars** (uniform solid Midnight border `RGB(0, 4, 27)`), **`0` gradient banding**, sharp `Mona Sans` 300 Expanded rendering, strict 5% safe margins (`>= 96 px` L/R, `>= 54 px` T/B), calm GSAP easing only.
- **Final MP4 Audio & Container:** H.264 High `yuv420p(tv, bt709)` `1920x1080` `30 fps` (`527.7 kbps`), AAC-LC `192 kbps` target (`187.7 kbps` avg) `48 kHz` stereo, `moov` atom at byte `32` ahead of `mdat` (`+faststart` verified), `14.21 MB` (`14,898,490 B`), EBU R128 **`-14.3 LUFS`**, **`LRA 2.8 LU`**, **`-1.2 dBTP`**, `0` clipped samples, verified clean opening, 4 flub seams, and silent End Card tail (`-120.0 dBFS`).
- **Repo Hygiene & Zero-Leak:** Isolated on branch `demo-video` under `video/`; QNX C11/Python app code untouched (`git status --short` shows strictly `?? video/`); raw footage, proxies, `.cache/`, `.hyperframes/`, and `.mp4`/`.wav` exports excluded via `video/.gitignore`; **`0` Zero-Leak findings** across all non-ignored tracked files (`video/`).
