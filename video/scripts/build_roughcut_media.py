#!/usr/bin/env python3
"""
Phase 2 Rough-Cut Media Builder (Read-Only on Original Footage).
Builds:
  1. Word-boundary edited rough-cut audio (48 kHz stereo WAV) with 40 ms
     triangular crossfades across all 10 kept segments + preview listening gain.
  2. Tightly cropped (~720p proxy, 540x540 @ 30 fps) muted PiP video clips
     for Intro (Beats 01-02) and early Closing (Beat 11, exiting before 02:51 flub).
  3. Optional 4-second audio audit slices centered on Take 2 start & all 4 flub cuts.
"""

import argparse
import json
import os
import subprocess
import sys

VIDEO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SPEC_PATH = os.path.join(VIDEO_ROOT, "data", "timeline_spec.json")


def run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print("FFmpeg error:\n", res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)


def probe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ],
        text=True,
    ).strip()
    return float(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="Path to read-only original MP4")
    ap.add_argument("--mode", choices=["proxy", "fullres"], default="proxy")
    ap.add_argument("--audit-dir", default=None, help="Optional dir for 4s cut-transition MP3 audit slices")
    args = ap.parse_args()

    spec = json.load(open(SPEC_PATH, "r", encoding="utf-8"))
    segs = spec["segments"]
    xf = float(spec["crossfade_s"])

    audio_dir = os.path.join(VIDEO_ROOT, "assets", "audio")
    media_dir = os.path.join(VIDEO_ROOT, "assets", "media")
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(media_dir, exist_ok=True)

    # 1. Build FFmpeg filter_complex for exact 10-segment acrossfade audio assembly
    # Note: preview listening gain (+26 dB + highpass 80 Hz + soft limiter) only for audible Phase 2 review;
    # Phase 4 will perform full mastering (-14 LUFS, gentle denoise, subtle de-ess) from the raw original.
    fc_parts = []
    for i, s in enumerate(segs):
        fc_parts.append(
            f"[0:a]atrim=start={s['src_in']:.3f}:end={s['src_out']:.3f},asetpts=PTS-STARTPTS[a{i}]"
        )
    prev = "a0"
    for i in range(1, len(segs)):
        nxt = f"m{i}"
        fc_parts.append(f"[{prev}][a{i}]acrossfade=d={xf:.3f}:c1=tri:c2=tri[{nxt}]")
        prev = nxt
    fc_parts.append(
        f"[{prev}]aresample=48000,highpass=f=80,volume=26dB,alimiter=limit=0.92,afade=t=in:st=0:d=0.025[aout]"
    )

    out_wav = os.path.join(audio_dir, "narration_roughcut.wav")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", args.source,
        "-filter_complex", ";".join(fc_parts),
        "-map", "[aout]",
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
        out_wav,
    ])
    wav_dur = probe_duration(out_wav)
    print(f"Built rough-cut audio -> {out_wav} (duration = {wav_dur:.3f} s)")

    # Print exact timeline offset of every segment & join
    t_cur = 0.0
    join_times = {}
    for i, s in enumerate(segs):
        d = s["src_out"] - s["src_in"]
        t_start = t_cur if i == 0 else t_cur - xf
        t_end = t_start + d
        if i > 0:
            join_times[s["id"]] = round(t_start, 3)
        print(f"  {s['id']:10s} | src {s['src_in']:7.3f}->{s['src_out']:7.3f} ({d:6.3f}s) | tl {t_start:7.3f}->{t_end:7.3f}")
        t_cur = t_end

    # 2. Build cropped muted PiP video clips (proxy 540x540 or fullres 1080x1080)
    size = 540 if args.mode == "proxy" else 1080
    crf = "22" if args.mode == "proxy" else "16"
    suffix = "proxy" if args.mode == "proxy" else "fullres"
    for clip in spec["pip_clips"]:
        out_mp4 = os.path.join(media_dir, f"{clip['id']}_{suffix}.mp4")
        vf = f"{spec['pip_crop']},scale={size}:{size}:flags=lanczos,fps=30,format=yuv420p"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{clip['src_in']:.3f}",
            "-i", args.source,
            "-t", f"{clip['duration']:.3f}",
            "-an", "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", crf,
            "-g", "15", "-keyint_min", "15", "-movflags", "+faststart",
            out_mp4,
        ])
        cdur = probe_duration(out_mp4)
        print(f"Built PiP clip ({args.mode} {size}x{size}) -> {out_mp4} (duration = {cdur:.3f} s)")

    # 3. Extract 5 short cut-transition MP3 audit slices for ear inspection
    if args.audit_dir:
        os.makedirs(args.audit_dir, exist_ok=True)
        audits = [
            ("01_take2_start.mp3", 0.0, 4.2),
            ("02_flub1_con_ctrl.mp3", max(0.0, join_times["seg05_s4b"] - 2.0), 4.5),
            ("03_flub2_naive_clip.mp3", max(0.0, join_times["seg07_s5b"] - 2.0), 4.5),
            ("04_flub3_5_6_times.mp3", max(0.0, join_times["seg08_s5c"] - 2.0), 4.5),
            ("05_flub4_reproducible_end.mp3", max(0.0, join_times["seg10_s6b"] - 2.2), 4.9),
        ]
        for fname, st, dur in audits:
            out_mp3 = os.path.join(args.audit_dir, fname)
            run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{st:.3f}", "-t", f"{dur:.3f}",
                "-i", out_wav,
                "-c:a", "libmp3lame", "-b:a", "128k",
                out_mp3,
            ])
            print(f"Audit slice -> {out_mp3} (tl {st:.2f}s -> {st+dur:.2f}s)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
