#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用高清纯字母终端真彩 ASCII 动画生成器
- 默认严格只扫描脚本文件所在目录内的视频（不再受 PowerShell 当前目录影响）
- 仅使用纯英文字母（无 / \ | - 等任何标点符号），按视觉密度 52 级渐变
- 生成的成品 .py 零第三方依赖、纯黑背景、24-bit TrueColor、自适应窗口缩放
"""
import argparse
import base64
import importlib.util
import lzma
import os
import py_compile
import shutil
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
BG_BLACK = "\x1b[48;2;0;0;0m"
LUT5 = tuple(min(255, int(round(i * 255.0 / 31.0))) for i in range(32))
FG_CACHE = {}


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


def decode_planes():
    raw = lzma.decompress(base64.b85decode(DATA_B85.replace("\n", "")))
    fsize = GRID_W * GRID_H
    psize = N_FRAMES * fsize

    def unpack(offset):
        frames, prev_i = [], 0
        for f in range(N_FRAMES):
            chunk = raw[offset + f * fsize : offset + (f + 1) * fsize]
            if f == 0:
                prev_i = int.from_bytes(chunk, "little")
                frames.append(chunk)
            else:
                prev_i ^= int.from_bytes(chunk, "little")
                frames.append(prev_i.to_bytes(fsize, "little"))
        return frames

    return unpack(0), unpack(psize), unpack(psize * 2), unpack(psize * 3)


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


def render_frame(ch_f, r_f, g_f, b_f, layout):
    avail_w, avail_h, out_w, out_h, pad_x, pad_y, x_map, y_map = layout
    ramp, lut, gw, fg_cache = RAMP, LUT5, GRID_W, FG_CACHE
    lpad, rpad, blank = " " * pad_x, " " * max(0, avail_w - pad_x - out_w), " " * avail_w
    out = ["\x1b[H", BG_BLACK]
    for _ in range(pad_y):
        out.extend((blank, "\n"))
    for row_i, sy in enumerate(y_map):
        row_off, last_rgb = sy * gw, -1
        if pad_x:
            out.append(lpad)
        for sx in x_map:
            idx = row_off + sx
            ci = ch_f[idx]
            if ci == 0:
                out.append(" ")
            else:
                r5, g5, b5 = r_f[idx], g_f[idx], b_f[idx]
                key = (r5 << 10) | (g5 << 5) | b5
                if key != last_rgb:
                    esc = fg_cache.get(key)
                    if esc is None:
                        esc = f"\x1b[38;2;{lut[r5]};{lut[g5]};{lut[b5]}m"
                        fg_cache[key] = esc
                    out.append(esc)
                    last_rgb = key
                out.append(ramp[ci])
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
    ch_p, r_p, g_p, b_p = decode_planes()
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
                    sys.stdout.write(render_frame(ch_p[-1], r_p[-1], g_p[-1], b_p[-1], layout))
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
                sys.stdout.write(render_frame(ch_p[cur_f], r_p[cur_f], g_p[cur_f], b_p[cur_f], layout))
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


DATA_B85 = """
__DATA_B85__
"""

if __name__ == "__main__":
    main()
'''


def read_video_frames(video_path: str, max_fps: float = 0.0) -> tuple[list[np.ndarray], float]:
    """安全读取任意视频（自动兜底 Windows 中文路径问题）。"""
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

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    if tmp_dir:
        tmp_dir.cleanup()
    if not frames:
        raise RuntimeError(f"未读取到任何视频帧: {video_path}")

    if max_fps > 0 and src_fps > max_fps + 0.5:
        duration = len(frames) / src_fps
        n_out = max(1, int(round(duration * max_fps)))
        idxs = [min(len(frames) - 1, int(round(i * src_fps / max_fps))) for i in range(n_out)]
        frames = [frames[i] for i in idxs]
        return frames, max_fps
    return frames, src_fps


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


def detect_bg_and_trim(frames: list[np.ndarray], bg_arg: str, rm_wm: bool, trim_bars: bool):
    """自动判定背景类型 (white / black / none) 并裁除大片黑边。"""
    h, w = frames[0].shape[:2]
    step = max(1, len(frames) // 32)
    samples = frames[::step]

    if bg_arg != "auto":
        bg_mode = bg_arg
    else:
        white_ratio_list, black_ratio_list = [], []
        for f in samples:
            hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
            b_v = np.concatenate([hsv[:3, :, 2].ravel(), hsv[-3:, :, 2].ravel(), hsv[:, :3, 2].ravel(), hsv[:, -3:, 2].ravel()])
            b_s = np.concatenate([hsv[:3, :, 1].ravel(), hsv[-3:, :, 1].ravel(), hsv[:, :3, 1].ravel(), hsv[:, -3:, 1].ravel()])
            b_g = np.concatenate([gray[:3, :].ravel(), gray[-3:, :].ravel(), gray[:, :3].ravel(), gray[:, -3:].ravel()])
            white_ratio_list.append(float(np.mean((b_v > 215) & (b_s < 40))))
            black_ratio_list.append(float(np.mean(b_g < 26)))
        if np.mean(white_ratio_list) > 0.65:
            bg_mode = "white"
        elif np.mean(black_ratio_list) > 0.72:
            bg_mode = "black"
        else:
            bg_mode = "none"

    y0, y1, x0, x1 = 0, h, 0, w
    if trim_bars and bg_mode == "black":
        max_fg = np.zeros((h, w), dtype=bool)
        for f in samples:
            cf = remove_tr_watermark(f, "black") if rm_wm else f
            hsv = cv2.cvtColor(cf, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(cf, cv2.COLOR_BGR2GRAY)
            max_fg |= ((gray > 40) & (hsv[:, :, 1] > 40)) | (gray > 85)
        ys, xs = np.where(max_fg)
        if len(ys) > 0:
            py = max(6, int((ys.max() - ys.min()) * 0.06))
            px = max(6, int((xs.max() - xs.min()) * 0.04))
            cy0, cy1 = max(0, int(ys.min()) - py), min(h, int(ys.max()) + py)
            cx0, cx1 = max(0, int(xs.min()) - px), min(w, int(xs.max()) + px)
            if (cy1 - cy0) * (cx1 - cx0) < 0.85 * h * w and (cy1 - cy0) > h * 0.15 and (cx1 - cx0) > w * 0.15:
                y0, y1, x0, x1 = cy0, cy1, cx0, cx1

    return bg_mode, (y0, y1, x0, x1)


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


def sharpen_frame(bgr: np.ndarray, amount: float = 0.65) -> np.ndarray:
    if amount <= 0:
        return bgr
    blur = cv2.GaussianBlur(bgr, (0, 0), sigmaX=1.2)
    return cv2.addWeighted(bgr, 1.0 + amount, blur, -amount, 0)


def frame_to_planes(
    bgr_grid: np.ndarray,
    bg_mask: np.ndarray,
    ramp: str,
    bayer_tiled: np.ndarray,
    clahe,
    dither_amp: float,
    gamma: float,
):
    rgb = cv2.cvtColor(bgr_grid, cv2.COLOR_BGR2RGB)
    r = rgb[:, :, 0].astype(np.float32)
    g = rgb[:, :, 1].astype(np.float32)
    b = rgb[:, :, 2].astype(np.float32)

    r5 = np.clip(np.round(r * 31.0 / 255.0), 0, 31).astype(np.uint8)
    g5 = np.clip(np.round(g * 31.0 / 255.0), 0, 31).astype(np.uint8)
    b5 = np.clip(np.round(b * 31.0 / 255.0), 0, 31).astype(np.uint8)

    lum_raw = np.clip(0.299 * r + 0.587 * g + 0.114 * b, 0, 255).astype(np.uint8)
    lum_eq = clahe.apply(lum_raw).astype(np.float32) / 255.0
    lum_lin = np.power(lum_raw.astype(np.float32) / 255.0, gamma)
    lum_mix = 0.55 * lum_eq + 0.45 * lum_lin

    fg = ~bg_mask
    if np.any(fg):
        p2, p98 = np.percentile(lum_mix[fg], (2, 98))
        if p98 - p2 > 0.08:
            lum_mix = np.clip((lum_mix - p2) / (p98 - p2), 0.0, 1.0)

    lum_dither = np.clip(lum_mix + bayer_tiled * dither_amp, 0.0, 1.0)
    max_ci = len(ramp) - 1
    ci = np.clip(np.round(lum_dither * (max_ci - 1)) + 1, 1, max_ci).astype(np.uint8)

    ci[bg_mask] = 0
    r5[bg_mask] = 0
    g5[bg_mask] = 0
    b5[bg_mask] = 0
    return ci, r5, g5, b5


def convert_video(video_path: str, args):
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.dirname(os.path.abspath(video_path))
    out_path = args.output if (args.output and not os.path.isdir(args.output)) else os.path.join(out_dir, f"{base_name}_hd_ascii.py")

    ramp = {"letters": RAMP_LETTERS, "upper": RAMP_UPPER, "lower": RAMP_LOWER}[args.charset]

    print(f"\n>>> 读取视频: {video_path}")
    frames, fps = read_video_frames(video_path, max_fps=args.max_fps)
    bg_mode, (y0, y1, x0, x1) = detect_bg_and_trim(frames, args.bg, args.rm_wm, not args.no_trim)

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

    print(f"    模式: bg={bg_mode} | 有效画幅: {crop_w}x{crop_h} -> 字母网格: {grid_w}x{grid_h} | {len(frames)} 帧 @ {fps:.2f} FPS")

    bayer_tiled = np.tile(BAYER4, (grid_h // 4 + 1, grid_w // 4 + 1))[:grid_h, :grid_w]
    clahe = cv2.createCLAHE(clipLimit=args.clahe, tileGridSize=(8, 8))

    ch_list, r_list, g_list, b_list = [], [], [], []
    for f in frames:
        cf = remove_tr_watermark(f, bg_mode) if args.rm_wm else f
        cropped = cf[y0:y1, x0:x1]
        sharp = sharpen_frame(cropped, amount=args.sharpen)
        grid = cv2.resize(sharp, (grid_w, grid_h), interpolation=cv2.INTER_AREA)
        bg_mask = compute_bg_mask(grid, bg_mode)
        ci, r5, g5, b5 = frame_to_planes(
            grid,
            bg_mask,
            ramp,
            bayer_tiled,
            clahe,
            dither_amp=args.dither,
            gamma=args.gamma,
        )
        ch_list.append(ci)
        r_list.append(r5)
        g_list.append(g5)
        b_list.append(b5)

    print("    正在进行帧间 XOR + LZMA 极限压缩...")
    planes = []
    for seq in (ch_list, r_list, g_list, b_list):
        arr = np.stack(seq, axis=0).astype(np.uint8)
        xor_arr = np.empty_like(arr)
        xor_arr[0] = arr[0]
        if len(arr) > 1:
            xor_arr[1:] = np.bitwise_xor(arr[1:], arr[:-1])
        planes.append(xor_arr.tobytes())

    compressed = lzma.compress(b"".join(planes), preset=args.lzma_preset)
    b85 = base64.b85encode(compressed).decode("ascii")
    data_b85 = "\n".join(b85[i : i + 100] for i in range(0, len(b85), 100))

    code = (
        PLAYER_TEMPLATE
        .replace("__GRID_W__", str(grid_w))
        .replace("__GRID_H__", str(grid_h))
        .replace("__N_FRAMES__", str(len(ch_list)))
        .replace("__NATIVE_FPS__", f"{fps:.3f}")
        .replace("__RAMP__", repr(ramp))
        .replace("__DATA_B85__", data_b85)
    )
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(code)

    py_compile.compile(out_path, doraise=True)
    spec = importlib.util.spec_from_file_location("qa_hd_mod", out_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    t0 = time.perf_counter()
    ch_p, r_p, g_p, b_p = mod.decode_planes()
    dec_s = time.perf_counter() - t0

    layout = mod.build_mapping(grid_w + 2, grid_h + 2, True, 1.0)
    t1 = time.perf_counter()
    sample_n = min(mod.N_FRAMES, 120)
    for idx in range(sample_n):
        mod.render_frame(ch_p[idx], r_p[idx], g_p[idx], b_p[idx], layout)
    avg_ms = (time.perf_counter() - t1) * 1000.0 / max(1, sample_n)

    used_chars = len(set(np.unique(np.stack(ch_list[:: max(1, len(ch_list) // 20)])).tolist()) - {0})
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"[QA PASS] {out_path}")
    print(f"          体积: {size_kb:.1f} KB | 实际使用字母种类: {used_chars}/{len(ramp)-1} 种")
    print(f"          decode: {dec_s:.3f}s | render 均耗: {avg_ms:.2f}ms")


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
    p.add_argument("--height", type=int, default=80, help="目标行数，越高越清晰（默认 80，推荐 75~95）")
    p.add_argument("--max-width", type=int, default=240, help="最大列数上限（默认 240）")
    p.add_argument("--width", type=int, default=0, help="配合 --force-size 强制指定列数")
    p.add_argument("--force-size", action="store_true", help="强制拉伸至 --width x --height")
    p.add_argument("--bg", choices=["auto", "none", "black", "white"], default="auto", help="背景抠图模式（默认 auto）")
    p.add_argument("--charset", choices=["letters", "upper", "lower"], default="letters", help="纯字母集：letters(大小写52字母)/upper(仅大写)/lower(仅小写)")
    p.add_argument("--rm-wm", action="store_true", help="自动去除右上角水印")
    p.add_argument("--no-trim", action="store_true", help="禁用黑底大片留白自动裁切")
    p.add_argument("--sharpen", type=float, default=0.65, help="缩放前锐化强度（默认 0.65）")
    p.add_argument("--clahe", type=float, default=2.8, help="局部对比度增强，越大字母层次越丰富（默认 2.8）")
    p.add_argument("--dither", type=float, default=0.06, help="静态纹理抖动幅度（默认 0.06）")
    p.add_argument("--gamma", type=float, default=0.92, help="亮度 Gamma（默认 0.92）")
    p.add_argument("--max-fps", type=float, default=0.0, help="限制最大帧率（0 表示保持原帧率）")
    p.add_argument("--lzma-preset", type=int, default=6, help="LZMA 压缩等级 1~9（默认 6）")
    args = p.parse_args()

    videos = resolve_videos(args)
    if not videos:
        raise SystemExit("未找到视频文件（支持 .mp4/.mov/.mkv/.avi/.webm）。")

    for vp in videos:
        convert_video(vp, args)


if __name__ == "__main__":
    main()