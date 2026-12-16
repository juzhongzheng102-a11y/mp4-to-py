#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用高清纯字母终端真彩 ASCII 动画生成器（双流极简低内存 + 边缘增强高清版）
- 默认严格只扫描脚本文件所在目录内的视频（不再受 PowerShell 当前目录影响）
- 仅使用纯英文字母（无 / \ | - 等任何标点符号），按视觉密度 52 级渐变
- 转码两遍流式处理（零全量原画帧缓存）；输出双流（变化位图流 + 变化值流）+ 512KB LZMA2 词典
- 播放端流式单帧解压，Python 内存驻留仅约 2~4 MB
"""
import argparse
import base64
import importlib.util
import lzma
import os
import shutil
import sys
import tempfile
import time
import cv2
import numpy as np

VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".avi", ".webm")

# 纯英文字母字符集（索引 0 严格保留给透明背景空格，其余全为纯字母，按视觉密度递增）
RAMP_LETTERS = " iljtrIcfvJLTxzsuYVnoeaCFykSZXhdUPbpqKAEgODGHNwmRBQWM"
RAMP_UPPER = " IJLTYVCFSZXUPKAEODGHNRBQWM"
RAMP_LOWER = " iljtrcfvxzsunoeaykhdbpqgwm"

BAYER4 = (
    np.array(
        [
            [0, 8, 2, 10],
            [12, 4, 14, 6],
            [3, 11, 1, 9],
            [15, 7, 13, 5],
        ],
        dtype=np.float32,
    )
    / 16.0
    - 0.5
)

PLAYER_TEMPLATE = r'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse, base64, ctypes, lzma, os, shutil, sys, time

GRID_W = __GRID_W__
GRID_H = __GRID_H__
N_FRAMES = __N_FRAMES__
NATIVE_FPS = __NATIVE_FPS__
RAMP = __RAMP__
PAL_RAW = __PAL__
DICT_SZ = __DICT_SZ__
BG_BLACK = "\x1b[48;2;0;0;0m"
PAL_FG = ("",) + tuple(f"\x1b[38;2;{r};{g};{b}m" for r, g, b, _ in PAL_RAW)
PAL_CH = (" ",) + tuple(RAMP[ci] for _, _, _, ci in PAL_RAW)
LZ_FLT = [{"id": lzma.FILTER_LZMA2, "dict_size": DICT_SZ}]
BIT_LUT = tuple(tuple(b for b in range(8) if m & (128 >> b)) for m in range(256))
POPCNT = tuple(len(x) for x in BIT_LUT)


def enable_windows_ansi():
    if os.name == "nt":
        try:
            k32 = ctypes.windll.kernel32
            h = k32.GetStdHandle(-11)
            m = ctypes.c_uint32()
            if k32.GetConsoleMode(h, ctypes.byref(m)):
                k32.SetConsoleMode(h, m.value | 0x0004)
        except Exception:
            pass


class _LzReader:
    def __init__(self, data: bytes):
        self.data = data
        self.reset()

    def reset(self):
        self.dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=LZ_FLT)
        self.pos = 0
        self.buf = bytearray()

    def read(self, n: int) -> bytes:
        if n <= 0:
            return b""
        buf, dec, data = self.buf, self.dec, self.data
        while len(buf) < n:
            need = n - len(buf)
            if dec.needs_input:
                if self.pos >= len(data):
                    break
                out = dec.decompress(data[self.pos : self.pos + 16384], max_length=need)
                self.pos += 16384
            else:
                out = dec.decompress(b"", max_length=need)
            if out:
                buf.extend(out)
            elif dec.eof:
                break
        res = bytes(buf[:n])
        del buf[:n]
        return res


class FrameStream:
    """流式双通道按帧解压，内存中仅驻留压缩流、512KB词典与当前单帧缓冲。"""

    def __init__(self, mask_lz: bytes, vals_lz: bytes):
        self.rm = _LzReader(mask_lz)
        self.rv = _LzReader(vals_lz)
        self.fsize = GRID_W * GRID_H
        self.mask_len = (self.fsize + 7) >> 3
        self.cur = bytearray(self.fsize)
        self.cur_idx = -1

    def reset(self):
        self.rm.reset()
        self.rv.reset()
        self.cur_idx = -1

    def _next_frame(self):
        if self.cur_idx < 0:
            first = self.rv.read(self.fsize)
            if len(first) < self.fsize:
                return
            self.cur[:] = first
            self.cur_idx = 0
            return
        mb = self.rm.read(self.mask_len)
        if len(mb) < self.mask_len:
            return
        n_chg = sum(POPCNT[b] for b in mb)
        vb = self.rv.read(n_chg)
        if len(vb) < n_chg:
            return
        cur, fsize, lut = self.cur, self.fsize, BIT_LUT
        vi, base = 0, 0
        for b in mb:
            if b:
                for bit in lut[b]:
                    p = base + bit
                    if p < fsize:
                        cur[p] = vb[vi]
                        vi += 1
            base += 8
        self.cur_idx += 1

    def get(self, target_idx: int) -> bytearray:
        if target_idx < self.cur_idx:
            self.reset()
        while self.cur_idx < target_idx:
            before = self.cur_idx
            self._next_frame()
            if self.cur_idx == before:
                break
        return self.cur


def _b85_decode_chunked(s: str) -> bytes:
    raw = s.replace("\n", "")
    return b"".join(base64.b85decode(raw[i : i + 50000]) for i in range(0, len(raw), 50000))


def init_stream():
    global MASK_B85, VALS_B85
    m_lz = _b85_decode_chunked(MASK_B85)
    MASK_B85 = ""
    v_lz = _b85_decode_chunked(VALS_B85)
    VALS_B85 = ""
    return FrameStream(m_lz, v_lz)


def build_mapping(term_w, term_h, allow_resize=True, user_scale=1.0):
    avail_w, avail_h = max(20, term_w - 1), max(12, term_h - 1)
    base = min(avail_w / float(GRID_W), avail_h / float(GRID_H)) if allow_resize else 1.0
    scale = max(0.1, base * max(0.1, user_scale))
    sw, sh = max(16, int(round(GRID_W * scale))), max(8, int(round(GRID_H * scale)))
    ow, oh = min(avail_w, sw), min(avail_h, sh)
    ox0, oy0 = (sw - ow) // 2, (sh - oh) // 2
    x_map = [min(GRID_W - 1, int((ox0 + x) * GRID_W / sw)) for x in range(ow)]
    y_map = [min(GRID_H - 1, int((oy0 + y) * GRID_H / sh)) for y in range(oh)]
    return avail_w, avail_h, ow, oh, max(0, (avail_w - ow) // 2), max(0, (avail_h - oh) // 2), x_map, y_map


def render_frame(frame, layout):
    avail_w, avail_h, out_w, out_h, pad_x, pad_y, x_map, y_map = layout
    pal_fg, pal_ch, gw = PAL_FG, PAL_CH, GRID_W
    lpad, rpad, blank = " " * pad_x, " " * max(0, avail_w - pad_x - out_w), " " * avail_w
    out = ["\x1b[H", BG_BLACK]
    for _ in range(pad_y):
        out.extend((blank, "\n"))
    for row_i, sy in enumerate(y_map):
        row_off, last_fg = sy * gw, ""
        if pad_x:
            out.append(lpad)
        for sx in x_map:
            idx = frame[row_off + sx]
            if idx == 0:
                out.append(" ")
            else:
                fg = pal_fg[idx]
                if fg != last_fg:
                    out.append(fg)
                    last_fg = fg
                out.append(pal_ch[idx])
        if rpad:
            out.append(rpad)
        if pad_y + row_i < avail_h - 1:
            out.append("\n")
    bottom = max(0, avail_h - pad_y - out_h)
    for b_i in range(bottom):
        out.append(blank)
        if b_i < bottom - 1:
            out.append("\n")
    return "".join(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--once", action="store_true")
    p.add_argument("--fps", type=float, default=NATIVE_FPS)
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--no-resize", action="store_true")
    args = p.parse_args()

    enable_windows_ansi()
    stream = init_stream()
    eff_fps = max(1.0, args.fps * max(0.1, args.speed))
    duration = N_FRAMES / eff_fps
    allow_resize = not args.no_resize

    ts = shutil.get_terminal_size(fallback=(GRID_W + 2, GRID_H + 2))
    last_term = (ts.columns, ts.lines)
    layout = build_mapping(ts.columns, ts.lines, allow_resize, args.scale)

    sys.stdout.write("\x1b[?1049h\x1b[?25l" + BG_BLACK + "\x1b[2J\x1b[H")
    sys.stdout.flush()
    start, last_f = time.perf_counter(), -1
    try:
        while True:
            elapsed = time.perf_counter() - start
            if args.once and elapsed >= duration:
                if last_f != N_FRAMES - 1:
                    sys.stdout.write(render_frame(stream.get(N_FRAMES - 1), layout))
                    sys.stdout.flush()
                time.sleep(0.15)
                break
            cur_f = int(elapsed * eff_fps) % N_FRAMES
            ts = shutil.get_terminal_size(fallback=last_term)
            if (ts.columns, ts.lines) != last_term:
                last_term = (ts.columns, ts.lines)
                layout = build_mapping(ts.columns, ts.lines, allow_resize, args.scale)
                sys.stdout.write(BG_BLACK + "\x1b[2J")
                last_f = -1
            if cur_f != last_f:
                sys.stdout.write(render_frame(stream.get(cur_f), layout))
                sys.stdout.flush()
                last_f = cur_f
            sleep_s = (start + (int(elapsed * eff_fps) + 1) / eff_fps) - time.perf_counter()
            if sleep_s > 0.001:
                time.sleep(sleep_s)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


MASK_B85 = """
__MASK_B85__
"""

VALS_B85 = """
__VALS_B85__
"""

if __name__ == "__main__":
    main()
'''


def open_video_safe(video_path: str):
    """安全打开视频（自动兜底 Windows 中文路径问题），返回 (cap, tmp_dir)。"""
    tmp_dir = None
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        tmp_dir = tempfile.TemporaryDirectory()
        ext = os.path.splitext(video_path)[1] or ".mp4"
        tmp_file = os.path.join(tmp_dir.name, f"input{ext}")
        shutil.copy2(video_path, tmp_file)
        cap = cv2.VideoCapture(tmp_file)

    if not cap.isOpened():
        if tmp_dir:
            tmp_dir.cleanup()
        raise RuntimeError(f"无法打开视频: {video_path}")
    return cap, tmp_dir


def remove_tr_watermark(bgr: np.ndarray, bg_mode: str) -> np.ndarray:
    """去除右上角常见浅色水印。"""
    h, w = bgr.shape[:2]
    y1, x0 = int(h * 0.13), int(w * 0.65)
    out = bgr.copy()
    if bg_mode == "black":
        out[0:y1, x0:w] = 0
        return out
    if bg_mode == "white":
        out[0:y1, x0:w] = 255
        return out
    roi = out[0:y1, x0:w]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    wm = ((hsv[:, :, 2] > 115) & (hsv[:, :, 1] < 70)).astype(np.uint8) * 255
    if np.any(wm):
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        wm = cv2.dilate(wm, kernel, iterations=1)
        out[0:y1, x0:w] = cv2.inpaint(roi, wm, 4, cv2.INPAINT_TELEA)
    return out


def analyze_video_streaming(cap, bg_arg: str, rm_wm: bool, trim_bars: bool, n_samples: int = 36):
    """流式采样分析背景类型、裁剪框并保留轻量缩略样本（极低内存）。"""
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_est = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    sample_thumbs = []
    white_ratio_list, black_ratio_list = [], []
    fg_accum = None
    src_h, src_w = 0, 0

    def inspect_frame(f):
        nonlocal fg_accum, src_h, src_w
        if src_h == 0:
            src_h, src_w = f.shape[:2]
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        b_v = np.concatenate([hsv[:3, :, 2].ravel(), hsv[-3:, :, 2].ravel(), hsv[:, :3, 2].ravel(), hsv[:, -3:, 2].ravel()])
        b_s = np.concatenate([hsv[:3, :, 1].ravel(), hsv[-3:, :, 1].ravel(), hsv[:, :3, 1].ravel(), hsv[:, -3:, 1].ravel()])
        b_g = np.concatenate([gray[:3, :].ravel(), gray[-3:, :].ravel(), gray[:, :3].ravel(), gray[:, -3:].ravel()])
        white_ratio_list.append(float(np.mean((b_v > 215) & (b_s < 40))))
        black_ratio_list.append(float(np.mean(b_g < 26)))

        if trim_bars and bg_arg in ("auto", "black"):
            cf = remove_tr_watermark(f, "black") if rm_wm else f
            chsv = cv2.cvtColor(cf, cv2.COLOR_BGR2HSV)
            cgray = cv2.cvtColor(cf, cv2.COLOR_BGR2GRAY)
            mask = ((cgray > 40) & (chsv[:, :, 1] > 40)) | (cgray > 85)
            fg_accum = mask if fg_accum is None else (fg_accum | mask)

        scale = min(1.0, 480.0 / max(1, src_w))
        if scale < 1.0:
            thumb = cv2.resize(f, (max(32, int(round(src_w * scale))), max(20, int(round(src_h * scale)))), interpolation=cv2.INTER_AREA)
        else:
            thumb = f.copy()
        sample_thumbs.append((thumb, scale))

    if total_est > 1:
        idxs = sorted({int(x) for x in np.linspace(0, total_est - 1, min(n_samples, total_est), dtype=int)})
        for idx in idxs:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, f = cap.read()
            if ok and f is not None:
                inspect_frame(f)

    if len(sample_thumbs) < 4:
        sample_thumbs.clear()
        white_ratio_list.clear()
        black_ratio_list.clear()
        fg_accum = None
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        stride = max(1, (total_est // n_samples) if total_est > n_samples else 5)
        i = 0
        while True:
            ok = cap.grab()
            if not ok:
                break
            if i % stride == 0:
                ok2, f = cap.retrieve()
                if ok2 and f is not None:
                    inspect_frame(f)
            i += 1

    if not sample_thumbs:
        raise RuntimeError("未读取到任何视频帧")

    if bg_arg != "auto":
        bg_mode = bg_arg
    elif np.mean(white_ratio_list) > 0.65:
        bg_mode = "white"
    elif np.mean(black_ratio_list) > 0.72:
        bg_mode = "black"
    else:
        bg_mode = "none"

    y0, y1, x0, x1 = 0, src_h, 0, src_w
    if trim_bars and bg_mode == "black" and fg_accum is not None:
        ys, xs = np.where(fg_accum)
        if len(ys) > 0:
            py = max(6, int((ys.max() - ys.min()) * 0.06))
            px = max(6, int((xs.max() - xs.min()) * 0.04))
            cy0, cy1 = max(0, int(ys.min()) - py), min(src_h, int(ys.max()) + py)
            cx0, cx1 = max(0, int(xs.min()) - px), min(src_w, int(xs.max()) + px)
            if (cy1 - cy0) * (cx1 - cx0) < 0.85 * src_h * src_w and (cy1 - cy0) > src_h * 0.15 and (cx1 - cx0) > src_w * 0.15:
                y0, y1, x0, x1 = cy0, cy1, cx0, cx1

    return src_fps, bg_mode, (y0, y1, x0, x1), sample_thumbs


def compute_bg_mask(bgr_grid: np.ndarray, bg_mode: str) -> np.ndarray:
    gh, gw = bgr_grid.shape[:2]
    hsv = cv2.cvtColor(bgr_grid, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(bgr_grid, cv2.COLOR_BGR2GRAY)

    if bg_mode == "white":
        cand = ((hsv[:, :, 2] > 210) & (hsv[:, :, 1] < 42)).astype(np.uint8)
        n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=4)
        border = set(labels[0, :]) | set(labels[-1, :]) | set(labels[:, 0]) | set(labels[:, -1])
        border.discard(0)
        bg = np.isin(labels, list(border))
        for lbl in range(1, n_lbl):
            if lbl not in border and int(stats[lbl, cv2.CC_STAT_AREA]) >= 12 and int(stats[lbl, cv2.CC_STAT_TOP]) > int(gh * 0.42):
                bg |= labels == lbl
        return bg

    if bg_mode == "black":
        cand = ((gray < 26) | ((gray < 48) & (hsv[:, :, 1] < 50))).astype(np.uint8)
        n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=4)
        border = set(labels[0, :]) | set(labels[-1, :]) | set(labels[:, 0]) | set(labels[:, -1])
        border.discard(0)
        bg = np.isin(labels, list(border))
        for lbl in range(1, n_lbl):
            if lbl not in border and int(stats[lbl, cv2.CC_STAT_AREA]) >= 10 and int(stats[lbl, cv2.CC_STAT_TOP]) > int(gh * 0.45):
                bg |= labels == lbl
        return bg

    return gray < 8


def sharpen_frame(bgr: np.ndarray, amount: float = 0.55, sigma: float = 1.2) -> np.ndarray:
    if amount <= 0:
        return bgr
    blur = cv2.GaussianBlur(bgr, (0, 0), sigmaX=sigma)
    return cv2.addWeighted(bgr, 1.0 + amount, blur, -amount, 0)


def frame_to_features(
    bgr_grid: np.ndarray,
    bg_mask: np.ndarray,
    bayer_tiled: np.ndarray,
    clahe,
    dither_amp: float,
    gamma: float,
    lum_weight: float = 1.4,
) -> tuple[np.ndarray, np.ndarray]:
    rgb = cv2.cvtColor(bgr_grid, cv2.COLOR_BGR2RGB).astype(np.float32)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    lum_raw = np.clip(0.299 * r + 0.587 * g + 0.114 * b, 0, 255).astype(np.uint8)
    lum_eq = clahe.apply(lum_raw).astype(np.float32) / 255.0
    lum_lin = np.power(lum_raw.astype(np.float32) / 255.0, gamma)
    lum_mix = 0.45 * lum_eq + 0.55 * lum_lin

    if dither_amp > 0:
        lum_mix = np.clip(lum_mix + bayer_tiled * dither_amp, 0.0, 1.0)
    lum_255 = lum_mix * 255.0

    gx = cv2.Sobel(lum_raw, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(lum_raw, cv2.CV_32F, 0, 1, ksize=3)
    edge = np.sqrt(gx * gx + gy * gy)

    feat = np.empty((bgr_grid.shape[0], bgr_grid.shape[1], 4), dtype=np.float32)
    feat[:, :, :3] = rgb
    feat[:, :, 3] = lum_255 * lum_weight
    return feat, edge


def build_codebook(feats: list[np.ndarray], bg_masks: list[np.ndarray], ramp: str, n_colors: int, lum_weight: float = 1.4):
    samples = [f[~m] for f, m in zip(feats, bg_masks) if np.any(~m)]
    if not samples:
        centers = np.array([[255.0, 255.0, 255.0, 255.0 * lum_weight]], dtype=np.float32)
    else:
        pts = np.concatenate(samples, axis=0)
        if len(pts) > 50000:
            rng = np.random.default_rng(42)
            pts = pts[rng.choice(len(pts), 50000, replace=False)]
        k = max(1, min(int(n_colors), 255, len(pts)))
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5)
        _, _, centers = cv2.kmeans(pts, k, None, criteria, 1, cv2.KMEANS_PP_CENTERS)
        order = np.lexsort((centers[:, 2], centers[:, 1], centers[:, 0], np.round(centers[:, 3] / 16.0)))
        centers = centers[order].astype(np.float32)

    max_ci = len(ramp) - 1
    pal = []
    for c in centers:
        r = int(np.clip(round(float(c[0])), 0, 255))
        g = int(np.clip(round(float(c[1])), 0, 255))
        b = int(np.clip(round(float(c[2])), 0, 255))
        lum_val = float(c[3]) / lum_weight
        ci = int(np.clip(round(lum_val / 255.0 * (max_ci - 1)) + 1, 1, max_ci))
        pal.append((r, g, b, ci))
    return centers, pal


def quantize_rdq_frame(
    feat: np.ndarray,
    edge: np.ndarray,
    bg_mask: np.ndarray,
    c_norm2: np.ndarray,
    ct: np.ndarray,
    rd_flat: float,
    rd_edge: float,
    prev_idx: np.ndarray | None,
) -> np.ndarray:
    """率失真去抖量化：按保持上一帧与最优码字的误差差值决策，兼顾边缘清晰与低变化率。"""
    gh, gw = feat.shape[:2]
    fg = ~bg_mask
    cur = np.zeros((gh, gw), dtype=np.uint8)
    if not np.any(fg):
        return cur

    x = feat[fg]
    dists = np.sum(x * x, axis=1, keepdims=True) + c_norm2[None, :] - 2.0 * (x @ ct)
    best = np.argmin(dists, axis=1)
    if prev_idx is None or rd_flat <= 0:
        cur[fg] = (best + 1).astype(np.uint8)
        return cur

    berr = np.min(dists, axis=1)
    p_fg = prev_idx[fg]
    valid_prev = p_fg > 0
    kerr = np.full(len(p_fg), np.inf, dtype=np.float32)
    if np.any(valid_prev):
        vp_idx = (p_fg[valid_prev] - 1).astype(np.intp)
        kerr[valid_prev] = dists[valid_prev, vp_idx]
    lam = np.where(edge[fg] > 50.0, rd_edge, rd_flat)
    keep = valid_prev & ((kerr - berr) <= lam)
    cur[fg] = np.where(keep, p_fg, best + 1).astype(np.uint8)
    return cur


def prepare_grid(
    bgr: np.ndarray,
    crop_box: tuple[int, int, int, int],
    grid_size: tuple[int, int],
    bg_mode: str,
    rm_wm: bool,
    pre_sharpen: float,
    post_sharpen: float,
) -> np.ndarray:
    y0, y1, x0, x1 = crop_box
    grid_w, grid_h = grid_size
    cf = remove_tr_watermark(bgr, bg_mode) if rm_wm else bgr
    cropped = cf[y0:y1, x0:x1]
    sharp = sharpen_frame(cropped, amount=pre_sharpen, sigma=1.2)
    grid = cv2.resize(sharp, (grid_w, grid_h), interpolation=cv2.INTER_AREA)
    return sharpen_frame(grid, amount=post_sharpen, sigma=0.75)


def convert_video(video_path: str, args):
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.dirname(os.path.abspath(video_path))
    out_path = args.output if (args.output and not os.path.isdir(args.output)) else os.path.join(out_dir, f"{base_name}_hd_ascii.py")

    ramp = {"letters": RAMP_LETTERS, "upper": RAMP_UPPER, "lower": RAMP_LOWER}[args.charset]

    print(f"\n>>> 读取视频: {video_path}")
    cap, tmp_dir = open_video_safe(video_path)
    try:
        src_fps, bg_mode, (y0, y1, x0, x1), sample_thumbs = analyze_video_streaming(
            cap, args.bg, args.rm_wm, not args.no_trim
        )

        crop_w, crop_h = x1 - x0, y1 - y0
        if args.width > 0 and args.height > 0 and args.force_size:
            grid_w, grid_h = args.width, args.height
        else:
            grid_h = args.height
            grid_w = max(32, int(round(grid_h * 2.0 * crop_w / float(crop_h))))
            if grid_w > args.max_width:
                scale = args.max_width / float(grid_w)
                grid_w = args.max_width
                grid_h = max(20, int(round(grid_h * scale)))

        eff_fps = args.max_fps if (args.max_fps > 0 and src_fps > args.max_fps + 0.5) else src_fps
        bayer_tiled = np.tile(BAYER4, (grid_h // 4 + 1, grid_w // 4 + 1))[:grid_h, :grid_w]
        clahe = cv2.createCLAHE(clipLimit=args.clahe, tileGridSize=(8, 8))

        s_feats, s_masks = [], []
        for thumb, sc in sample_thumbs:
            th, tw = thumb.shape[:2]
            sy0 = min(th - 1, int(round(y0 * sc)))
            sy1 = max(sy0 + 1, min(th, int(round(y1 * sc))))
            sx0 = min(tw - 1, int(round(x0 * sc)))
            sx1 = max(sx0 + 1, min(tw, int(round(x1 * sc))))
            grid = prepare_grid(thumb, (sy0, sy1, sx0, sx1), (grid_w, grid_h), bg_mode, args.rm_wm, args.sharpen, args.post_sharpen)
            bm = compute_bg_mask(grid, bg_mode)
            feat, _ = frame_to_features(grid, bm, bayer_tiled, clahe, args.dither, args.gamma)
            s_feats.append(feat)
            s_masks.append(bm)
        sample_thumbs.clear()

        centers, pal = build_codebook(s_feats, s_masks, ramp, args.colors)
        del s_feats, s_masks

        dict_sz = max(64, int(args.dict_kb)) * 1024
        lz_flt = [{"id": lzma.FILTER_LZMA2, "preset": args.lzma_preset, "dict_size": dict_sz}]
        cm = lzma.LZMACompressor(format=lzma.FORMAT_RAW, filters=lz_flt)
        cv = lzma.LZMACompressor(format=lzma.FORMAT_RAW, filters=lz_flt)
        m_chunks, v_chunks = [], []

        print(f"    模式: bg={bg_mode} | 有效画幅: {crop_w}x{crop_h} -> 字母网格: {grid_w}x{grid_h} | 采样 {eff_fps:.2f} FPS")
        print(f"    正在流式双通道编码 ({len(pal)} 色码本 + RDQ去抖 + {args.dict_kb}KB LZMA2)...")

        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        c_norm2 = np.sum(centers * centers, axis=1)
        ct = centers.T

        prev_idx = None
        used_mask = np.zeros(len(pal) + 1, dtype=bool)
        src_idx = 0
        out_frames = 0
        next_t = 0.0
        downsample = args.max_fps > 0 and src_fps > args.max_fps + 0.5

        while True:
            ok = cap.grab()
            if not ok:
                break
            if downsample:
                t_cur = src_idx / src_fps
                src_idx += 1
                if t_cur + 1e-6 < next_t:
                    continue
                next_t += 1.0 / eff_fps
            ok2, frame = cap.retrieve()
            if not ok2 or frame is None:
                break

            grid = prepare_grid(frame, (y0, y1, x0, x1), (grid_w, grid_h), bg_mode, args.rm_wm, args.sharpen, args.post_sharpen)
            bm = compute_bg_mask(grid, bg_mode)
            feat, edge = frame_to_features(grid, bm, bayer_tiled, clahe, args.dither, args.gamma)
            cur = quantize_rdq_frame(feat, edge, bm, c_norm2, ct, args.rd_flat, args.rd_edge, prev_idx)

            if prev_idx is None:
                v_chunks.append(cv.compress(cur.tobytes()))
            else:
                chg = cur != prev_idx
                m_chunks.append(cm.compress(np.packbits(chg.ravel(), bitorder="big").tobytes()))
                v_chunks.append(cv.compress(cur[chg].tobytes()))

            used_mask[cur] = True
            prev_idx = cur
            out_frames += 1

        m_chunks.append(cm.flush())
        v_chunks.append(cv.flush())
        m_lz = b"".join(m_chunks)
        v_lz = b"".join(v_chunks)
        del m_chunks, v_chunks
    finally:
        cap.release()
        if tmp_dir:
            tmp_dir.cleanup()

    if out_frames == 0:
        raise RuntimeError(f"流式编码未读取到帧: {video_path}")

    def wrap_b85(b: bytes) -> str:
        s = base64.b85encode(b).decode("ascii")
        return "\n".join(s[i : i + 100] for i in range(0, len(s), 100))

    mask_b85 = wrap_b85(m_lz)
    vals_b85 = wrap_b85(v_lz)
    del m_lz, v_lz

    code = (
        PLAYER_TEMPLATE
        .replace("__GRID_W__", str(grid_w))
        .replace("__GRID_H__", str(grid_h))
        .replace("__N_FRAMES__", str(out_frames))
        .replace("__NATIVE_FPS__", f"{eff_fps:.3f}")
        .replace("__RAMP__", repr(ramp))
        .replace("__PAL__", repr(tuple(pal)))
        .replace("__DICT_SZ__", str(dict_sz))
        .replace("__MASK_B85__", mask_b85)
        .replace("__VALS_B85__", vals_b85)
    )
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(code)

    compile(code, out_path, "exec")
    old_dont_write = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("qa_hd_mod", out_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = old_dont_write

    t0 = time.perf_counter()
    stream = mod.init_stream()
    layout = mod.build_mapping(grid_w + 2, grid_h + 2, True, 1.0)
    sample_n = min(mod.N_FRAMES, 120)
    t_render = 0.0
    for idx in range(sample_n):
        fr = stream.get(idx)
        tr0 = time.perf_counter()
        mod.render_frame(fr, layout)
        t_render += time.perf_counter() - tr0
    total_qa_s = time.perf_counter() - t0
    avg_ms = t_render * 1000.0 / max(1, sample_n)

    used_chars = len({pal[i - 1][3] for i in np.flatnonzero(used_mask) if i > 0})
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"[QA PASS] {out_path}")
    print(f"          体积: {size_kb:.1f} KB | 帧数: {out_frames} | 码本: {len(pal)} 色 | 字母种类: {used_chars}/{len(ramp)-1}")
    print(f"          流式解码+渲染({sample_n}f): {total_qa_s:.3f}s | render 均耗: {avg_ms:.2f}ms")


def resolve_videos(args) -> list[str]:
    script_dir = os.path.dirname(os.path.abspath(__file__))

    if args.inputs:
        resolved = []
        for item in args.inputs:
            if os.path.isfile(item):
                resolved.append(os.path.abspath(item))
            elif os.path.isfile(os.path.join(script_dir, item)):
                resolved.append(os.path.abspath(os.path.join(script_dir, item)))
            else:
                raise SystemExit(f"找不到指定视频: {item}")
        return resolved

    scan_dir = os.path.abspath(args.dir) if args.dir else script_dir
    if not os.path.isdir(scan_dir):
        raise SystemExit(f"目录不存在: {scan_dir}")

    videos = []
    for name in sorted(os.listdir(scan_dir)):
        full = os.path.join(scan_dir, name)
        if os.path.isfile(full) and name.lower().endswith(VIDEO_EXTS):
            videos.append(full)

    print(f"[扫描目录] {scan_dir}")
    print(f"[找到视频] {len(videos)} 个")
    for v in videos:
        print(f"  - {os.path.basename(v)}")
    return videos


def main():
    p = argparse.ArgumentParser(description="通用高清纯字母终端 ASCII 动画生成器")
    p.add_argument("inputs", nargs="*", help="指定单个或多个视频路径（不填则自动扫描脚本同文件夹内所有视频）")
    p.add_argument("--dir", default=None, help="手动指定要批量扫描的文件夹（默认脚本所在文件夹）")
    p.add_argument("-o", "--output", default=None, help="单文件转换时的输出 .py 路径")
    p.add_argument("--out-dir", default=None, help="批量输出目录（默认输出到视频同文件夹）")
    p.add_argument("--height", type=int, default=68, help="目标行数，越高越清晰（默认 68）")
    p.add_argument("--max-width", type=int, default=220, help="最大列数上限（默认 220）")
    p.add_argument("--width", type=int, default=0, help="配合 --force-size 强制指定列数")
    p.add_argument("--force-size", action="store_true", help="强制拉伸至 --width x --height")
    p.add_argument("--bg", choices=["auto", "none", "black", "white"], default="auto", help="背景抠图模式（默认 auto）")
    p.add_argument("--charset", choices=["letters", "upper", "lower"], default="letters", help="纯字母集：letters(大小写52字母)/upper(仅大写)/lower(仅小写)")
    p.add_argument("--rm-wm", action="store_true", help="自动去除右上角水印")
    p.add_argument("--no-trim", action="store_true", help="禁用黑底大片留白自动裁切")
    p.add_argument("--sharpen", type=float, default=0.55, help="缩放前锐化强度（默认 0.55）")
    p.add_argument("--post-sharpen", type=float, default=0.50, help="缩放后网格边缘锐化强度（默认 0.50）")
    p.add_argument("--clahe", type=float, default=2.2, help="局部对比度增强，越大字母层次越丰富（默认 2.2）")
    p.add_argument("--dither", type=float, default=0.0, help="静态纹理抖动幅度（默认 0 关闭以保持边缘锐利并省体积）")
    p.add_argument("--gamma", type=float, default=0.92, help="亮度 Gamma（默认 0.92）")
    p.add_argument("--max-fps", type=float, default=20.0, help="限制最大帧率（默认 20，填 0 保持原帧率）")
    p.add_argument("--colors", type=int, default=96, help="自适应码本色数 16~255（默认 96）")
    p.add_argument("--rd-flat", type=float, default=2400.0, help="平坦区帧间率失真去抖阈值（默认 2400，填 0 关闭）")
    p.add_argument("--rd-edge", type=float, default=350.0, help="高梯度边缘区帧间去抖阈值（默认 350，防拖影）")
    p.add_argument("--dict-kb", type=int, default=512, help="每通道 LZMA2 词典大小 KB（默认 512，控制播放内存）")
    p.add_argument("--lzma-preset", type=int, default=6, help="LZMA 压缩等级 1~9（默认 6）")
    args = p.parse_args()

    videos = resolve_videos(args)
    if not videos:
        raise SystemExit("未找到视频文件（支持 .mp4/.mov/.mkv/.avi/.webm）。")

    for vp in videos:
        convert_video(vp, args)


if __name__ == "__main__":
    main()
