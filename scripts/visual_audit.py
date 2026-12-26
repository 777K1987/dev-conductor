#!/usr/bin/env python3
"""Dev Conductor 零依赖透明图像/玩偶白边体检、4 宫格对照拼图与无损去白边工具。

仅依赖 Python 3 标准库（zlib + struct），0 外部依赖、毫秒级运行、0 Token 预检：
- inspect <file_or_dir> [--sheet out.png] [--json]
    扫描 RGBA PNG 透明轮廓的软白边（半透边带亮度跳变）、硬白壳与孤立飞点；
    PASS 时直接放行无需 AI 看图；WARN/FAIL 或指定 --sheet 时合成 1 张 4 宫格高对比图。
- defringe <in.png> <out.png> [--erode-rim 0|1]
    基于多源 BFS 最近实心像素颜色扩展（Color Decontamination）洗掉半透边缘白底污染，
    保留原有平滑 Alpha 羽化并将全透明像素 RGB 清零（防缩放插值渗白）。
"""

from __future__ import annotations

import argparse
from collections import deque
import io
import json
import struct
import sys
import zlib
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png_rgba(path: Path) -> tuple[int, int, bytearray]:
    """用纯标准库解码 8-bit 非隔行 PNG 为紧凑 RGBA bytearray；罕见格式回退 Pillow。"""
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != PNG_SIG:
        return _read_via_pillow(path, "Not a PNG file")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    palette: bytes = b""
    trns: bytes = b""
    idat_parts: list[bytes] = []

    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, comp, flt, interlace = struct.unpack(">IIBBBBB", chunk)
            if comp != 0 or flt != 0:
                return _read_via_pillow(path, "Unsupported PNG compression/filter")
        elif ctype == b"PLTE":
            palette = chunk
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat_parts.append(chunk)
        elif ctype == b"IEND":
            break

    if width <= 0 or height <= 0 or bit_depth != 8 or interlace != 0 or color_type not in (0, 2, 3, 4, 6):
        return _read_via_pillow(path, f"Unsupported PNG mode (depth={bit_depth}, type={color_type}, interlace={interlace})")

    bpp_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    bpp = bpp_map[color_type]
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat_parts))
    if len(raw) < height * (stride + 1):
        raise ValueError(f"Truncated PNG image data: {path}")

    recon = bytearray(height * stride)
    prev_row = bytearray(stride)
    src_off = 0
    for y in range(height):
        ftype = raw[src_off]
        src_off += 1
        row_off = y * stride
        row = bytearray(raw[src_off : src_off + stride])
        src_off += stride
        if ftype == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev_row[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev_row[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev_row[i]
                up_left = prev_row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, up_left)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Unknown PNG filter type {ftype}")
        recon[row_off : row_off + stride] = row
        prev_row = row

    if color_type == 6:
        return width, height, recon

    rgba = bytearray(width * height * 4)
    if color_type == 2:
        tr_rgb = struct.unpack(">HHH", trns[:6]) if len(trns) >= 6 else None
        for i in range(width * height):
            r, g, b = recon[i * 3], recon[i * 3 + 1], recon[i * 3 + 2]
            a = 0 if (tr_rgb and (r, g, b) == tr_rgb) else 255
            o = i * 4
            rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = r, g, b, a
    elif color_type == 3:
        n_pal = len(palette) // 3
        for i in range(width * height):
            idx = recon[i]
            o = i * 4
            if idx < n_pal:
                rgba[o] = palette[idx * 3]
                rgba[o + 1] = palette[idx * 3 + 1]
                rgba[o + 2] = palette[idx * 3 + 2]
                rgba[o + 3] = trns[idx] if idx < len(trns) else 255
            else:
                rgba[o + 3] = 255
    elif color_type == 4:
        for i in range(width * height):
            v, a = recon[i * 2], recon[i * 2 + 1]
            o = i * 4
            rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = v, v, v, a
    elif color_type == 0:
        tr_g = struct.unpack(">H", trns[:2])[0] if len(trns) >= 2 else None
        for i in range(width * height):
            v = recon[i]
            o = i * 4
            rgba[o], rgba[o + 1], rgba[o + 2] = v, v, v
            rgba[o + 3] = 0 if (tr_g is not None and v == tr_g) else 255
    return width, height, rgba


def _read_via_pillow(path: Path, reason: str) -> tuple[int, int, bytearray]:
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as im:
            rgba_im = im.convert("RGBA")
            w, h = rgba_im.size
            return w, h, bytearray(rgba_im.tobytes())
    except Exception as exc:
        raise ValueError(f"{path}: {reason}（且未安装 Pillow 回退：{exc}）") from exc


def _png_chunk(ctype: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(ctype)
    crc = zlib.crc32(payload, crc) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", crc)


def write_png_rgba(path: Path, width: int, height: int, rgba: bytes | bytearray) -> None:
    """用纯标准库写出 8-bit RGBA PNG。"""
    stride = width * 4
    rows = bytearray((stride + 1) * height)
    for y in range(height):
        dst = y * (stride + 1)
        src = y * stride
        rows[dst] = 0  # Filter None
        rows[dst + 1 : dst + 1 + stride] = rgba[src : src + stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=6)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(PNG_SIG + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b""))


def _luma(r: int, g: int, b: int) -> float:
    return 0.299 * r + 0.587 * g + 0.114 * b


def _nearest_trusted_map(
    w: int, h: int, rgba: bytearray, trusted_mask: bytearray, max_dist: int = 8
) -> tuple[list[int], bytearray]:
    """多源 BFS 找每个非信任像素最近的信任像素索引（0 依赖近似 EDT）。"""
    total = w * h
    owner = [-1] * total
    dist = bytearray([255] * total)
    q: deque[int] = deque()

    for idx in range(total):
        if trusted_mask[idx]:
            owner[idx] = idx
            dist[idx] = 0
            # 只将实心边界点入队，大幅加速大尺寸图片
            x = idx % w
            y = idx // w
            if (
                (x > 0 and not trusted_mask[idx - 1])
                or (x + 1 < w and not trusted_mask[idx + 1])
                or (y > 0 and not trusted_mask[idx - w])
                or (y + 1 < h and not trusted_mask[idx + w])
            ):
                q.append(idx)

    while q:
        cur = q.popleft()
        d = dist[cur]
        if d >= max_dist:
            continue
        nd = d + 1
        src_owner = owner[cur]
        x = cur % w
        y = cur // w
        if x > 0:
            n = cur - 1
            if dist[n] > nd:
                dist[n] = nd
                owner[n] = src_owner
                q.append(n)
        if x + 1 < w:
            n = cur + 1
            if dist[n] > nd:
                dist[n] = nd
                owner[n] = src_owner
                q.append(n)
        if y > 0:
            n = cur - w
            if dist[n] > nd:
                dist[n] = nd
                owner[n] = src_owner
                q.append(n)
        if y + 1 < h:
            n = cur + w
            if dist[n] > nd:
                dist[n] = nd
                owner[n] = src_owner
                q.append(n)

    return owner, dist


def inspect_rgba(w: int, h: int, rgba: bytearray) -> dict:
    """分析透明边缘软白边、硬白壳与孤立飞点，返回定量指标与诊断掩码。"""
    total = w * h
    transparent_count = 0
    semi_count = 0
    opaque_count = 0

    for idx in range(total):
        a = rgba[idx * 4 + 3]
        if a <= 10:
            transparent_count += 1
        elif a < 246:
            semi_count += 1
        else:
            opaque_count += 1

    if transparent_count == 0:
        return {
            "status": "OPAQUE",
            "width": w,
            "height": h,
            "transparent_pct": 0.0,
            "boundary_pixels": 0,
            "soft_white_halo": 0,
            "hard_white_rim": 0,
            "stray_dots": 0,
            "white_halo_pct": 0.0,
            "note": "图像无透明像素（未抠背景或非透明贴图）",
            "_flags": bytearray(total),
        }

    if opaque_count == 0 and semi_count == 0:
        return {
            "status": "EMPTY",
            "width": w,
            "height": h,
            "transparent_pct": 100.0,
            "boundary_pixels": 0,
            "soft_white_halo": 0,
            "hard_white_rim": 0,
            "stray_dots": 0,
            "white_halo_pct": 0.0,
            "note": "图像全透明",
            "_flags": bytearray(total),
        }

    # 1. 从透明背景出发做半径 4 的 BFS，算出前景像素到背景的精确距离 bg_dist（避免 2px 硬白壳互相包庇）
    bg_mask = bytearray(total)
    for idx in range(total):
        if rgba[idx * 4 + 3] <= 15:
            bg_mask[idx] = 1
    _, bg_dist = _nearest_trusted_map(w, h, rgba, bg_mask, max_dist=4)

    # 外缘 1~2px 不透明轮廓环（二值抠图/TransparencyKey 常见硬白壳位置）
    rim_opaque = bytearray(total)
    for idx in range(total):
        if rgba[idx * 4 + 3] >= 246 and 1 <= bg_dist[idx] <= 2:
            rim_opaque[idx] = 1

    # 构造远离背景 >=3px 的内部核心实心区作为真实主体色彩参照
    core_solid = bytearray(total)
    for idx in range(total):
        if rgba[idx * 4 + 3] >= 250 and bg_dist[idx] >= 3:
            core_solid[idx] = 1
    if not any(core_solid):
        for idx in range(total):
            if rgba[idx * 4 + 3] >= 246 and bg_dist[idx] >= 2:
                core_solid[idx] = 1
    if not any(core_solid):
        for idx in range(total):
            if rgba[idx * 4 + 3] >= 246:
                core_solid[idx] = 1

    owner, dist = _nearest_trusted_map(w, h, rgba, core_solid, max_dist=8)

    # flags: 0=正常, 1=普通半透明边缘, 2=软白边/硬白壳, 3=孤立飞点
    flags = bytearray(total)
    boundary_pixels = 0
    soft_white_halo = 0
    hard_white_rim = 0
    stray_dots = 0

    for y in range(h):
        row = y * w
        for x in range(w):
            idx = row + x
            o = idx * 4
            r, g, b, a = rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3]
            if a <= 10:
                continue

            # 检查孤立飞点（8 邻域中 >=7 个几乎全透明）
            if a < 246 or bg_dist[idx] == 1:
                bg_n = 0
                total_n = 0
                for dy in (-1, 0, 1):
                    ny = y + dy
                    if 0 <= ny < h:
                        nrow = ny * w
                        for dx in (-1, 0, 1):
                            if dx == 0 and dy == 0:
                                continue
                            nx = x + dx
                            if 0 <= nx < w:
                                total_n += 1
                                if rgba[(nrow + nx) * 4 + 3] <= 10:
                                    bg_n += 1
                if total_n >= 5 and bg_n >= total_n - 1:
                    stray_dots += 1
                    flags[idx] = 3
                    continue

            ref_idx = owner[idx]
            if ref_idx < 0:
                continue
            ro = ref_idx * 4
            rr, rg, rb = rgba[ro], rgba[ro + 1], rgba[ro + 2]
            l_cur = _luma(r, g, b)
            l_ref = _luma(rr, rg, rb)
            sat_cur = max(r, g, b) - min(r, g, b)
            min_cur = min(r, g, b)

            # 1. 半透明边缘带（软白边检测）
            if 10 < a < 246:
                boundary_pixels += 1
                flags[idx] = 1
                # 白底污染特征：当前像素偏亮偏白，且比最近核心实心色显著提亮（自动豁免本身就是白色的玩偶身体）
                if (min_cur >= 195 and sat_cur <= 50 and (l_cur - l_ref) >= 24.0) or (
                    l_cur >= 225 and (l_cur - l_ref) >= 35.0
                ):
                    soft_white_halo += 1
                    flags[idx] = 2
            # 2. 外缘 1~2px 不透明轮廓（二值抠图/TransparencyKey 遗留硬白壳检测）
            elif rim_opaque[idx] and dist[idx] <= 6:
                boundary_pixels += 1
                if min_cur >= 220 and sat_cur <= 32 and (l_cur - l_ref) >= 42.0:
                    hard_white_rim += 1
                    flags[idx] = 2

    halo_total = soft_white_halo + hard_white_rim
    halo_pct = round((halo_total / boundary_pixels * 100.0), 2) if boundary_pixels > 0 else 0.0

    if halo_pct >= 12.0:
        status = "FAIL"
        note = f"检出明显外形白边（{halo_pct}% 边缘像素存在白底污染：软白边 {soft_white_halo} + 硬白壳 {hard_white_rim}）"
    elif halo_pct >= 3.0 or stray_dots >= 20:
        status = "WARN"
        note = f"检出轻微边缘白边或飞点（白边率 {halo_pct}%，孤立飞点 {stray_dots}），建议查看 4 宫格对照图"
    else:
        status = "PASS"
        note = "透明边缘干净，无明显白边与飞点（可直接放行，无需 AI 读图）"

    return {
        "status": status,
        "width": w,
        "height": h,
        "transparent_pct": round(transparent_count / total * 100.0, 2),
        "boundary_pixels": boundary_pixels,
        "soft_white_halo": soft_white_halo,
        "hard_white_rim": hard_white_rim,
        "stray_dots": stray_dots,
        "white_halo_pct": halo_pct,
        "note": note,
        "_flags": flags,
    }


def _alpha_composite_pixel(r: int, g: int, b: int, a: int, bg: tuple[int, int, int]) -> tuple[int, int, int]:
    inv = 255 - a
    return (
        (r * a + bg[0] * inv) // 255,
        (g * a + bg[1] * inv) // 255,
        (b * a + bg[2] * inv) // 255,
    )


def build_contrast_sheet(w: int, h: int, rgba: bytearray, flags: bytearray, tile_max: int = 384) -> tuple[int, int, bytearray]:
    """生成 1 张 2x2 高对比四宫格审图拼图（黑底 / 品红底 / 白底 / 红青诊断热力图）。"""
    # 自动裁切到主体外接框 + 10px 边距，聚焦轮廓、极省看图 Token
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        row = y * w
        for x in range(w):
            if rgba[(row + x) * 4 + 3] > 5:
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y
    if max_x < min_x:
        min_x, min_y, max_x, max_y = 0, 0, w - 1, h - 1
    else:
        pad = max(8, min(20, max(max_x - min_x, max_y - min_y) // 12))
        min_x = max(0, min_x - pad)
        min_y = max(0, min_y - pad)
        max_x = min(w - 1, max_x + pad)
        max_y = min(h - 1, max_y + pad)

    cw = max_x - min_x + 1
    ch = max_y - min_y + 1
    # 计算整数/合理缩放，保持边缘锐利（最近邻，不模糊 1px 白边）
    scale = min(tile_max / cw, tile_max / ch)
    if scale > 3.0:
        scale = 3.0
    tw = max(32, int(round(cw * scale)))
    th = max(32, int(round(ch * scale)))

    gap = 4
    out_w = tw * 2 + gap
    out_h = th * 2 + gap
    out = bytearray(out_w * out_h * 4)
    # 灰分隔线背景
    for i in range(out_w * out_h):
        o = i * 4
        out[o], out[o + 1], out[o + 2], out[o + 3] = 56, 56, 62, 255

    panels = [
        (0, 0, "bg", (17, 17, 20)),       # 左上：深黑底（抓白边）
        (tw + gap, 0, "bg", (255, 0, 255)),  # 右上：品红底（抓白边/黑边/杂点）
        (0, th + gap, "bg", (255, 255, 255)),  # 左下：纯白底（抓暗边）
        (tw + gap, th + gap, "diag", (18, 22, 28)),  # 右下：红=白边 青=半透 黄=飞点
    ]

    for ty in range(th):
        sy = min(max_y, min_y + int(ty * ch / th))
        srow = sy * w
        for tx in range(tw):
            sx = min(max_x, min_x + int(tx * cw / tw))
            sidx = srow + sx
            so = sidx * 4
            r, g, b, a = rgba[so], rgba[so + 1], rgba[so + 2], rgba[so + 3]
            fl = flags[sidx]

            for ox, oy, mode, bg in panels:
                do = ((oy + ty) * out_w + (ox + tx)) * 4
                if mode == "bg":
                    cr, cg, cb = _alpha_composite_pixel(r, g, b, a, bg)
                else:
                    if fl == 2:  # 白边高亮红
                        cr, cg, cb = 255, 23, 68
                    elif fl == 3:  # 孤立飞点高亮黄
                        cr, cg, cb = 255, 234, 0
                    elif fl == 1:  # 普通半透明边缘青色
                        cr, cg, cb = 0, 210, 235
                    elif a > 10:  # 主体压暗做参考轮廓
                        cr, cg, cb = r // 3 + 20, g // 3 + 20, b // 3 + 20
                    else:
                        cr, cg, cb = bg
                out[do], out[do + 1], out[do + 2], out[do + 3] = cr, cg, cb, 255

    return out_w, out_h, out


def defringe_rgba(w: int, h: int, rgba: bytearray, erode_rim: int = 0, radius: int = 8) -> bytearray:
    """用多源 BFS 最近实心内部色替换半透明边缘带 RGB（去白边），保留平滑 Alpha 并将透明区 RGB 归零。"""
    total = w * h
    report = inspect_rgba(w, h, rgba)
    flags = report["_flags"]

    trusted = bytearray(total)
    for idx in range(total):
        a = rgba[idx * 4 + 3]
        if a >= 250 and not (erode_rim > 0 and flags[idx] == 2):
            trusted[idx] = 1

    if not any(trusted):
        return bytearray(rgba)

    owner, _ = _nearest_trusted_map(w, h, rgba, trusted, max_dist=radius)
    out = bytearray(rgba)

    for idx in range(total):
        o = idx * 4
        a = rgba[o + 3]
        if a == 0:
            # 清除全透明区残留白色 RGB，避免前端/GPU 缩放双线性插值渗出白边
            out[o], out[o + 1], out[o + 2], out[o + 3] = 0, 0, 0, 0
            continue
        if flags[idx] == 3:
            # 清除孤立飞点杂渣
            out[o], out[o + 1], out[o + 2], out[o + 3] = 0, 0, 0, 0
            continue
        if not trusted[idx]:
            ref = owner[idx]
            if ref >= 0:
                ro = ref * 4
                out[o], out[o + 1], out[o + 2] = rgba[ro], rgba[ro + 1], rgba[ro + 2]
            if erode_rim > 0 and flags[idx] == 2 and a >= 246:
                # 若是 1px 硬白壳，轻柔降 alpha 消除锯齿台阶
                out[o + 3] = 160
    return out


def collect_pngs(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        return sorted(
            p
            for p in target.rglob("*.png")
            if ".git" not in p.parts
            and "node_modules" not in p.parts
            and not p.name.endswith("_contrast_sheet.png")
        )
    raise FileNotFoundError(f"Path not found: {target}")


def cmd_inspect(args: argparse.Namespace) -> int:
    target = Path(args.target)
    files = collect_pngs(target)
    if not files:
        print(f"[visual_audit] No PNG files found under {target}")
        return 0

    results = []
    worst_code = 0
    for p in files:
        w, h, rgba = read_png_rgba(p)
        rep = inspect_rgba(w, h, rgba)
        flags = rep.pop("_flags")
        rep["file"] = str(p)

        sheet_path = None
        if args.sheet and len(files) == 1:
            sheet_path = Path(args.sheet)
        elif args.sheet_on_issue and rep["status"] in ("WARN", "FAIL"):
            sheet_dir = Path(args.sheet_on_issue)
            sheet_path = sheet_dir / f"{p.stem}_contrast_sheet.png"

        if sheet_path is not None:
            sw, sh, srgba = build_contrast_sheet(w, h, rgba, flags)
            write_png_rgba(sheet_path, sw, sh, srgba)
            rep["contrast_sheet"] = str(sheet_path)

        results.append(rep)
        if rep["status"] == "FAIL":
            worst_code = max(worst_code, 2)
        elif rep["status"] == "WARN":
            worst_code = max(worst_code, 1)

    if args.json:
        print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=2))
    else:
        for r in results:
            sheet_info = f" | sheet={r['contrast_sheet']}" if r.get("contrast_sheet") else ""
            print(
                f"[{r['status']}] {r['file']} ({r['width']}x{r['height']}) "
                f"halo={r['white_halo_pct']}% (soft={r['soft_white_halo']}, hard={r['hard_white_rim']}) "
                f"stray={r['stray_dots']}{sheet_info} -- {r['note']}"
            )
    return worst_code if args.strict else 0


def cmd_defringe(args: argparse.Namespace) -> int:
    src = Path(args.input)
    dst = Path(args.output)
    w, h, rgba = read_png_rgba(src)
    before = inspect_rgba(w, h, rgba)
    before.pop("_flags")

    cleaned = defringe_rgba(w, h, rgba, erode_rim=args.erode_rim)
    write_png_rgba(dst, w, h, cleaned)

    after = inspect_rgba(w, h, cleaned)
    after_flags = after.pop("_flags")
    if args.sheet:
        sw, sh, srgba = build_contrast_sheet(w, h, cleaned, after_flags)
        write_png_rgba(Path(args.sheet), sw, sh, srgba)

    print(
        f"[defringe] {src.name} -> {dst} | "
        f"halo: {before['white_halo_pct']}% ({before['status']}) -> {after['white_halo_pct']}% ({after['status']}) | "
        f"stray: {before['stray_dots']} -> {after['stray_dots']}"
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Dev Conductor 0 依赖透明素材白边体检与去污染工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="0 Token 定量体检透明 PNG 白边/飞点，按需输出 4 宫格对照拼图")
    p_ins.add_argument("target", help="单个 PNG 文件或目录")
    p_ins.add_argument("--sheet", help="单文件模式：强制输出 4 宫格高对比拼图路径")
    p_ins.add_argument("--sheet-on-issue", help="仅在 WARN/FAIL 时输出 4 宫格拼图到指定目录（最省 Token）")
    p_ins.add_argument("--strict", action="store_true", help="WARN 返回 1、FAIL 返回 2")
    p_ins.add_argument("--json", action="store_true", help="输出 JSON 格式")
    p_ins.set_defaults(func=cmd_inspect)

    p_def = sub.add_parser("defringe", help="一键去半透边缘白边污染（多源 BFS 最近实心色扩展）")
    p_def.add_argument("input", help="输入透明 PNG")
    p_def.add_argument("output", help="输出干净 PNG")
    p_def.add_argument("--erode-rim", type=int, default=0, choices=(0, 1), help="1=同时柔化 1px 硬白壳轮廓")
    p_def.add_argument("--sheet", help="可选：顺手输出修复后 4 宫格对照图")
    p_def.set_defaults(func=cmd_defringe)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
