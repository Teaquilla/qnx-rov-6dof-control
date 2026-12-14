#!/usr/bin/env python3
"""
Phase 4 — Broadcast Audio Mastering & Static/Hum Removal Pipeline.

Reads the original narration source strictly read-only (--source), measures the
exact stationary noise profile from pure-silence windows, applies staged
cleaning + Ephraim-Malah MMSE-LSA spectral suppression, assembles the exact 10
timeline segments with 40 ms triangular crossfades, applies gentle soft
downward expansion (no hard gating), and finishes with two-pass FFmpeg loudnorm
to -14.0 LUFS / <= -1.0 dBTP at 48 kHz stereo PCM WAV.

Generates two A/B mastered tracks + short (~19 s) A/B review samples in
video/out/ plus an automated acoustic telemetry JSON report:
  - Preset A (Clean Balanced): Natural voice presence + clean noise floor
  - Preset B (Stronger Static Removal): Ultra-quiet pauses + deep static removal

Zero-Leak compliant: never hardcodes user paths or PII.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

VIDEO_DIR = Path(__file__).resolve().parent.parent
SPEC_PATH = VIDEO_DIR / "data" / "timeline_spec.json"
CACHE_DIR = VIDEO_DIR / ".cache" / "audio_work"
AUDIO_OUT_DIR = VIDEO_DIR / "assets" / "audio"
PREVIEW_OUT_DIR = VIDEO_DIR / "out"


def run_cmd(cmd: List[str], capture: bool = False) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    tmp_dir = str(VIDEO_DIR / ".cache" / "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    env["TEMP"] = tmp_dir
    env["TMP"] = tmp_dir
    return subprocess.run(
        cmd,
        env=env,
        check=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        text=capture,
    )


def read_wav_mono(path: Path) -> Tuple[int, np.ndarray]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        n = wf.getnframes()
        raw = wf.readframes(n)
    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f"Unsupported sample width: {sw}")
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return sr, data


def write_wav_stereo_32(path: Path, sr: int, mono: np.ndarray) -> None:
    """Write 32-bit signed integer PCM WAV (-192 dBFS floor) for lossless intermediate stages."""
    clipped = np.clip(mono, -0.999999, 0.999999)
    pcm = np.round(clipped * 2147483647.0).astype(np.int32)
    stereo = np.column_stack([pcm, pcm]).ravel()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(4)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())


def detect_silence_windows(
    mono: np.ndarray, sr: int, win_s: float = 0.10, min_dur_s: float = 0.40
) -> Tuple[List[Tuple[float, float]], float]:
    """Locate pure-silence windows near the recording's noise floor."""
    win = int(round(win_s * sr))
    rms_list = []
    for i in range(0, len(mono) - win, win):
        seg = mono[i : i + win]
        rms_db = 20.0 * math.log10(math.sqrt(float(np.mean(seg * seg)) + 1e-18))
        rms_list.append((i / sr, rms_db))
    dbs = np.array([x[1] for x in rms_list])
    p10 = float(np.percentile(dbs, 10))
    thr = p10 + 1.5
    runs: List[Tuple[float, float]] = []
    start = None
    for t, db in rms_list:
        if db <= thr:
            if start is None:
                start = t
        else:
            if start is not None and (t - start) >= min_dur_s:
                # Trim 50ms edges to avoid syllable onset/decay bleed
                runs.append((start + 0.05, t - 0.05))
            start = None
    if start is not None and (rms_list[-1][0] - start) >= min_dur_s:
        runs.append((start + 0.05, rms_list[-1][0] - 0.05))
    runs = [(s, e) for s, e in runs if (e - s) >= 0.30]
    runs.sort(key=lambda x: -(x[1] - x[0]))
    return runs, p10


def expint_e1(v: np.ndarray) -> np.ndarray:
    """Abramowitz & Stegun 5.1.53 / 5.1.56 vectorized E_1(v), accurate to <2e-7."""
    v = np.maximum(v, 1e-8)
    out = np.empty_like(v, dtype=np.float64)

    lo = v <= 1.0
    if np.any(lo):
        x = v[lo]
        out[lo] = (
            -np.log(x)
            - 0.57721566
            + x
            * (
                0.99999193
                + x
                * (
                    -0.24991055
                    + x * (0.05519968 + x * (-0.00976004 + x * 0.00107857))
                )
            )
        )

    hi = ~lo
    if np.any(hi):
        x = v[hi]
        num = (((x + 8.5733287401) * x + 18.0590169730) * x + 8.6347608925) * x + 0.2677737343
        den = (((x + 9.5733223454) * x + 25.6329561486) * x + 21.0996530827) * x + 3.9584969228
        # Guard against exp(-x) underflow cleanly
        x_safe = np.minimum(x, 700.0)
        out[hi] = (np.exp(-x_safe) / x_safe) * (num / den)

    return out


def mmse_lsa_denoise(
    signal: np.ndarray,
    sr: int,
    silence_windows: List[Tuple[float, float]],
    nfft: int = 2048,
    hop: int = 256,
    alpha: float = 0.98,
    beta_broad: float = 1.35,
    beta_tonal: float = 2.40,
    g_min_db: float = -24.0,
) -> Tuple[np.ndarray, Dict[str, float]]:
    """
    High-resolution STFT Optimally-Modified MMSE-LSA (Cohen-Berdugo OM-LSA).
    Uses exact multi-window silence Welch PSD, resolves 50 Hz harmonic buzz comb
    lines cleanly, and blends speech-presence probability in log-gain space so
    pauses drop cleanly to g_min without robotic gating or musical noise.
    """
    win = np.hanning(nfft)
    # Collect pure-silence samples from the pre-conditioned stream
    q_chunks = [signal[int(s * sr) : int(e * sr)] for s, e in silence_windows[:12]]
    quiet = np.concatenate(q_chunks)
    if len(quiet) < nfft:
        raise RuntimeError("Insufficient silence samples for noise profile estimation.")

    # Estimate per-bin noise PSD across quiet regions (mean + slight 75th-pct safety for variance)
    psd_frames = []
    for i in range(0, len(quiet) - nfft + 1, hop):
        spec = np.fft.rfft(quiet[i : i + nfft] * win)
        psd_frames.append(np.abs(spec) ** 2)
    psd_mat = np.asarray(psd_frames, dtype=np.float64)
    noise_psd = np.maximum(np.mean(psd_mat, axis=0), 1e-24)

    # Identify narrowband tonal comb peaks (> 4.0 dB above local 15-bin median) + ±1 Hann lobe
    psd_db = 10.0 * np.log10(noise_psd)
    med_w = 15
    padded = np.pad(psd_db, med_w // 2, mode="edge")
    local_med = np.median(sliding_window_view(padded, med_w), axis=1)
    raw_tonal = (psd_db - local_med) > 4.0
    is_tonal = raw_tonal.copy()
    is_tonal[1:] |= raw_tonal[:-1]
    is_tonal[:-1] |= raw_tonal[1:]

    beta_vec = np.where(is_tonal, beta_tonal, beta_broad)
    lambda_d = beta_vec * noise_psd

    # Pad signal for perfect COLA overlap-add reconstruction
    pad_len = nfft
    sig_pad = np.pad(signal, (pad_len, pad_len), mode="reflect")
    n_frames = 1 + (len(sig_pad) - nfft) // hop

    g_min = 10.0 ** (g_min_db / 20.0)
    log_g_min = math.log(g_min)
    xi_min = 10.0 ** (-35.0 / 10.0)
    n_bins = nfft // 2 + 1
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    speech_band = (freqs >= 120.0) & (freqs <= 4200.0)

    # Overlap-add output & window normalization buffer
    out_buf = np.zeros(len(sig_pad), dtype=np.float64)
    win_buf = np.zeros(len(sig_pad), dtype=np.float64)
    win_sq = win * win

    prev_g2_gamma = np.ones(n_bins, dtype=np.float64) * xi_min
    zeta_local = np.ones(n_bins, dtype=np.float64) * xi_min
    zeta_frame = xi_min

    # 5-bin triangular frequency smoother for local speech presence probability
    k_freq = np.array([0.1, 0.2, 0.4, 0.2, 0.1], dtype=np.float64)

    for m in range(n_frames):
        idx = m * hop
        frame = sig_pad[idx : idx + nfft] * win
        Y = np.fft.rfft(frame)
        mag2 = (Y.real * Y.real) + (Y.imag * Y.imag)

        gamma = np.clip(mag2 / lambda_d, 1e-6, 1000.0)
        xi = alpha * prev_g2_gamma + (1.0 - alpha) * np.maximum(gamma - 1.0, 0.0)
        xi = np.clip(xi, xi_min, 1000.0)

        frac = xi / (1.0 + xi)
        v = np.clip(frac * gamma, 1e-6, 500.0)
        g_lsa = np.clip(frac * np.exp(np.minimum(0.5 * expint_e1(v), 20.0)), g_min, 1.0)

        # Smooth local & global speech presence probability (Cohen-Berdugo OM-LSA)
        zeta_local = 0.70 * zeta_local + 0.30 * xi
        xi_f = np.convolve(np.pad(zeta_local, 2, mode="edge"), k_freq, mode="valid")
        frame_snr = float(np.mean(xi[speech_band]))
        zeta_frame = 0.75 * zeta_frame + 0.25 * frame_snr

        xi_f_db = 10.0 * np.log10(np.maximum(xi_f, 1e-12))
        frame_db = 10.0 * math.log10(max(zeta_frame, 1e-12))
        # Smooth continuous sigmoid ramps (zero abrupt hard switching!)
        p_local = 1.0 / (1.0 + np.exp(-0.55 * (xi_f_db + 4.5)))
        p_global = 1.0 / (1.0 + math.exp(-0.65 * (frame_db + 5.5)))
        # Combine local & global smoothly (preserves quiet fricatives during speech)
        p_speech = np.clip(0.35 * p_local + 0.65 * p_global * p_local + 0.30 * p_global, 0.0, 1.0)
        # During genuine speech frames (p_global > 0.6), ensure gentle high-freq consonants survive
        p_speech = np.maximum(p_speech, p_local * p_global)

        # Geometric log-gain interpolation: G = (G_lsa ^ p) * (g_min ^ (1 - p))
        G = np.exp(p_speech * np.log(g_lsa) + (1.0 - p_speech) * log_g_min)
        G = np.clip(G, g_min, 1.0)

        prev_g2_gamma = (G * G) * gamma

        y_clean = np.fft.irfft(Y * G, n=nfft)
        out_buf[idx : idx + nfft] += y_clean * win
        win_buf[idx : idx + nfft] += win_sq

    out_sig = out_buf / np.maximum(win_buf, 1e-12)
    out_sig = out_sig[pad_len : pad_len + len(signal)]

    # Measure silence RMS before vs after OM-LSA
    q_before = np.concatenate([signal[int(s * sr) : int(e * sr)] for s, e in silence_windows[:12]])
    q_after = np.concatenate([out_sig[int(s * sr) : int(e * sr)] for s, e in silence_windows[:12]])
    rms_b = 20.0 * math.log10(math.sqrt(float(np.mean(q_before ** 2)) + 1e-18))
    rms_a = 20.0 * math.log10(math.sqrt(float(np.mean(q_after ** 2)) + 1e-18))

    stats = {
        "silence_windows_used": len(silence_windows[:12]),
        "silence_total_s": round(sum(e - s for s, e in silence_windows[:12]), 2),
        "tonal_bins_detected": int(np.sum(is_tonal)),
        "pre_mmse_silence_rms_dbfs": round(rms_b, 2),
        "post_mmse_silence_rms_dbfs": round(rms_a, 2),
        "mmse_noise_reduction_db": round(rms_b - rms_a, 2),
    }
    return out_sig, stats


def assemble_segments_40ms(
    src_wav: Path, out_wav: Path, segments: List[dict], xfade: float
) -> None:
    """Slice exact 10 timeline segments and join with 40 ms triangular crossfades."""
    filters = []
    for i, seg in enumerate(segments):
        filters.append(
            f"[0:a]atrim=start={seg['src_in']:.3f}:end={seg['src_out']:.3f},"
            f"asetpts=PTS-STARTPTS[s{i}]"
        )
    prev = "[s0]"
    for i in range(1, len(segments)):
        nxt = f"[s{i}]"
        out_tag = f"[m{i}]" if i < len(segments) - 1 else "[outa]"
        filters.append(
            f"{prev}{nxt}acrossfade=d={xfade:.3f}:c1=tri:c2=tri{out_tag}"
        )
        prev = out_tag

    fc = ";".join(filters)
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src_wav),
            "-filter_complex",
            fc,
            "-map",
            "[outa]",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s32le",
            str(out_wav),
        ]
    )


def measure_ebur128(wav_path: Path) -> Dict[str, float]:
    res = run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(wav_path),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture=True,
    )
    txt = res.stderr
    # Grab Summary block at end
    summary = txt.split("Summary:")[-1]
    def grab(pattern: str) -> float:
        m = re.search(pattern, summary)
        return float(m.group(1)) if m else float("nan")

    return {
        "integrated_lufs": grab(r"I:\s*([-\d.]+)\s*LUFS"),
        "lra_lu": grab(r"LRA:\s*([-\d.]+)\s*LU"),
        "true_peak_dbtp": grab(r"Peak:\s*([-\d.]+)\s*dBFS"),
    }


def measure_assembled_noise_floor(wav_path: Path) -> Dict[str, float]:
    """Measure p5/p10 (quiet pauses) and p90 (speech) RMS on an assembled WAV."""
    sr, mono = read_wav_mono(wav_path)
    win = int(0.10 * sr)
    dbs = []
    for i in range(0, len(mono) - win, win):
        seg = mono[i : i + win]
        r = math.sqrt(float(np.mean(seg * seg)) + 1e-18)
        dbs.append(20.0 * math.log10(r))
    arr = np.array(dbs)
    return {
        "p5_pause_rms_dbfs": round(float(np.percentile(arr, 5)), 2),
        "p10_pause_rms_dbfs": round(float(np.percentile(arr, 10)), 2),
        "p50_median_rms_dbfs": round(float(np.percentile(arr, 50)), 2),
        "p90_speech_rms_dbfs": round(float(np.percentile(arr, 90)), 2),
        "effective_snr_db": round(
            float(np.percentile(arr, 90) - np.percentile(arr, 5)), 2
        ),
        "duration_s": round(len(mono) / sr, 3),
    }


def polish_and_loudnorm_two_pass(
    assembled_wav: Path,
    final_wav: Path,
    pre_polish_chain: str,
    target_i: float = -14.0,
    target_tp: float = -1.0,
    target_lra: float = 7.0,
) -> Dict[str, float]:
    """
    1) Pre-level to -14 LUFS working reference so the soft downward expander
       operates at an exact calibrated threshold.
    2) Apply gentle vocal polish + soft downward expander (NO hard gate).
    3) Execute strict two-pass FFmpeg loudnorm (linear=true) to -14.0 LUFS / <= -1.0 dBTP.
    """
    pre_stats = measure_ebur128(assembled_wav)
    work_gain_db = target_i - pre_stats["integrated_lufs"]

    # Step 1+2: calibrated gain + gentle soft downward expander + soft peak guard
    polished_wav = CACHE_DIR / f"{final_wav.stem}_polished.wav"
    chain = (
        f"volume={work_gain_db:.2f}dB,{pre_polish_chain},"
        f"alimiter=limit=0.85:attack=5:release=65:level=false"
    )
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(assembled_wav),
            "-af",
            chain,
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s32le",
            str(polished_wav),
        ]
    )

    # Step 3a: loudnorm pass 1 (measure)
    p1 = run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(polished_wav),
            "-af",
            f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm pass-1 JSON:\n{p1.stderr[-600:]}")
    ln = json.loads(m.group(0))

    # Step 3b: loudnorm pass 2 (linear=true)
    ln_filter = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
        f"measured_I={ln['input_i']}:measured_LRA={ln['input_lra']}:"
        f"measured_TP={ln['input_tp']}:measured_thresh={ln['input_thresh']}:"
        f"offset={ln['target_offset']}:linear=true:print_format=summary"
    )
    final_wav.parent.mkdir(parents=True, exist_ok=True)
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(polished_wav),
            "-af",
            ln_filter,
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(final_wav),
        ]
    )
    return measure_ebur128(final_wav)


def export_sample_clip(
    src_wav: Path, out_wav: Path, start_s: float, duration_s: float
) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{start_s:.3f}",
            "-t",
            f"{duration_s:.3f}",
            "-i",
            str(src_wav),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Phase 4 broadcast voice mastering with static & hum removal."
    )
    parser.add_argument(
        "--source",
        required=True,
        help="Path to the read-only source narration video/audio file.",
    )
    parser.add_argument(
        "--sample-start",
        type=float,
        default=0.0,
        help="Start time (timeline seconds) for the 19 s A/B review sample.",
    )
    parser.add_argument(
        "--sample-dur",
        type=float,
        default=19.0,
        help="Duration (seconds) for the A/B review sample.",
    )
    args = parser.parse_args()

    src_path = Path(args.source)
    if not src_path.exists():
        print(f"ERROR: Source file not found: {src_path}", file=sys.stderr)
        return 1

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    segments = spec["segments"]
    xfade = float(spec["crossfade_s"])

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Extract read-only source audio to 48 kHz PCM WAV
    raw_wav = CACHE_DIR / "raw_48k.wav"
    print("[1/5] Extracting read-only 48 kHz PCM audio...")
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src_path),
            "-vn",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s32le",
            str(raw_wav),
        ]
    )

    # Measure raw baseline + baseline lifted to -14 LUFS (simulating uncleaned roughcut)
    raw_ebur = measure_ebur128(raw_wav)
    sr, raw_mono = read_wav_mono(raw_wav)
    silence_windows, raw_p10 = detect_silence_windows(raw_mono, sr)
    print(
        f"      Raw EBU R128: I={raw_ebur['integrated_lufs']:.2f} LUFS, "
        f"TP={raw_ebur['true_peak_dbtp']:.2f} dBTP, "
        f"raw silence p10={raw_p10:.2f} dBFS ({len(silence_windows)} quiet windows)"
    )

    # Also build an uncleaned reference assembled at -14 LUFS solely for before/after metric comparison
    uncleaned_assembled = CACHE_DIR / "uncleaned_assembled.wav"
    assemble_segments_40ms(raw_wav, uncleaned_assembled, segments, xfade)
    uncleaned_14 = CACHE_DIR / "uncleaned_at_14lufs.wav"
    uncleaned_ebur = polish_and_loudnorm_two_pass(
        uncleaned_assembled, uncleaned_14, "anull"
    )
    uncleaned_nf = measure_assembled_noise_floor(uncleaned_14)
    print(
        f"      Baseline (no denoise @ -14 LUFS): I={uncleaned_ebur['integrated_lufs']:.2f} LUFS, "
        f"pause p5={uncleaned_nf['p5_pause_rms_dbfs']:.2f} dBFS, SNR={uncleaned_nf['effective_snr_db']:.1f} dB"
    )

    # 2. Stage 1 Linear Pre-Conditioning: Highpass 85 Hz + Surgical 100 Hz Rectifier Hum Notch + Lowpass 15 kHz
    print("[2/5] Applying Stage 1 pre-conditioning (HPF 85 Hz, 100 Hz hum notch Q=18, LPF 15 kHz)...")
    precond_wav = CACHE_DIR / "precond_48k.wav"
    run_cmd(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(raw_wav),
            "-af",
            "highpass=f=85:p=2,bandreject=f=99.6:t=q:w=18,lowpass=f=15000:p=2",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s32le",
            str(precond_wav),
        ]
    )
    sr, precond_mono = read_wav_mono(precond_wav)

    # 3. Run both presets (Preset A: Clean Balanced, Preset B: Stronger Static Removal)
    presets = {
        "A_balanced": {
            "label": "Preset A — Clean Balanced",
            "beta_broad": 1.35,
            "beta_tonal": 2.40,
            "g_min_db": -24.0,
            # Gentle soft downward expander (-8 dB smooth attenuation in quiet pauses, wide 6 dB knee)
            "polish_chain": (
                "compand=attacks=0.015:decays=0.30:"
                "points=-90/-98|-56/-64|-44/-44|-18/-18|-6/-10|0/-6:"
                "soft-knee=6:gain=0,"
                "deesser=i=0.10:m=0.45:f=0.5:s=o"
            ),
            "full_out": AUDIO_OUT_DIR / "narration_mastered_A_balanced.wav",
            "sample_out": PREVIEW_OUT_DIR / "qnx-rov-audio-sample-A-balanced.wav",
        },
        "B_strong": {
            "label": "Preset B — Stronger Static Removal",
            "beta_broad": 1.70,
            "beta_tonal": 3.00,
            "g_min_db": -34.0,
            # Deeper yet smooth downward expander (-14 dB below -40 dBFS, 6 dB knee, 320ms release)
            # + subtle -1.8 dB shelf above 9.5 kHz for velvety hiss-free top end + gentle de-ess
            "polish_chain": (
                "highshelf=f=9500:g=-1.8:w=0.7,"
                "compand=attacks=0.015:decays=0.32:"
                "points=-90/-104|-52/-66|-38/-38|-18/-18|-6/-10|0/-6:"
                "soft-knee=6:gain=0,"
                "deesser=i=0.14:m=0.50:f=0.5:s=o"
            ),
            "full_out": AUDIO_OUT_DIR / "narration_mastered_B_strong.wav",
            "sample_out": PREVIEW_OUT_DIR / "qnx-rov-audio-sample-B-strong.wav",
        },
    }

    report: Dict[str, object] = {
        "raw_source": {
            "ebur128": raw_ebur,
            "raw_silence_p10_dbfs": round(raw_p10, 2),
            "silence_windows_count": len(silence_windows),
        },
        "baseline_uncleaned_at_14lufs": {
            "ebur128": uncleaned_ebur,
            "noise_floor": uncleaned_nf,
        },
        "presets": {},
    }

    for key, cfg in presets.items():
        print(f"[3/5] Running Ephraim-Malah MMSE-LSA + assembly + 2-pass loudnorm for {cfg['label']}...")
        clean_mono, mmse_stats = mmse_lsa_denoise(
            precond_mono,
            sr,
            silence_windows,
            nfft=2048,
            hop=256,
            alpha=0.98,
            beta_broad=cfg["beta_broad"],
            beta_tonal=cfg["beta_tonal"],
            g_min_db=cfg["g_min_db"],
        )
        clean_full_wav = CACHE_DIR / f"clean_full_{key}.wav"
        write_wav_stereo_32(clean_full_wav, sr, clean_mono)

        assembled_wav = CACHE_DIR / f"assembled_{key}.wav"
        assemble_segments_40ms(clean_full_wav, assembled_wav, segments, xfade)

        final_ebur = polish_and_loudnorm_two_pass(
            assembled_wav, cfg["full_out"], cfg["polish_chain"]
        )
        final_nf = measure_assembled_noise_floor(cfg["full_out"])

        # Export 19 s A/B review sample in video/out/
        export_sample_clip(
            cfg["full_out"], cfg["sample_out"], args.sample_start, args.sample_dur
        )

        report["presets"][key] = {
            "label": cfg["label"],
            "mmse_stats": mmse_stats,
            "ebur128": final_ebur,
            "noise_floor": final_nf,
            "full_path": str(cfg["full_out"].relative_to(VIDEO_DIR)).replace("\\", "/"),
            "sample_path": str(cfg["sample_out"].relative_to(VIDEO_DIR)).replace("\\", "/"),
        }
        print(
            f"      {cfg['label']}: I={final_ebur['integrated_lufs']:.2f} LUFS, "
            f"LRA={final_ebur['lra_lu']:.2f} LU, TP={final_ebur['true_peak_dbtp']:.2f} dBTP | "
            f"pause p5={final_nf['p5_pause_rms_dbfs']:.2f} dBFS (SNR {final_nf['effective_snr_db']:.1f} dB)"
        )

    # Save baseline reference sample too in .cache for internal listening comparison
    export_sample_clip(
        uncleaned_14,
        CACHE_DIR / "sample_baseline_uncleaned_14lufs.wav",
        args.sample_start,
        args.sample_dur,
    )

    report_path = CACHE_DIR / "phase4_audio_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[5/5] Done. Acoustic report saved to {report_path.relative_to(VIDEO_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
