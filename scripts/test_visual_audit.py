#!/usr/bin/env python3
"""visual_audit.py 单元测试：验证白边检出、白玩偶免误报、硬白壳检出、4 宫格拼图与一键去白边。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))
import visual_audit as va  # noqa: E402


def make_circle_doll(
    size: int = 80,
    body_rgb: tuple[int, int, int] = (75, 110, 210),
    halo_white: bool = False,
    hard_white_rim: bool = False,
    stray_dots: int = 0,
) -> bytearray:
    """合成一个模拟玩偶圆形透明 PNG，按需注入软白边、硬白壳或孤立白渣。"""
    rgba = bytearray(size * size * 4)
    cx = cy = size / 2.0
    r_inner = size * 0.30
    r_outer = size * 0.35

    for y in range(size):
        for x in range(size):
            o = (y * size + x) * 4
            dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if dist <= r_inner:
                rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = (*body_rgb, 255)
            elif dist <= r_outer:
                t = (r_outer - dist) / (r_outer - r_inner)
                a = max(20, min(240, int(round(t * 255))))
                if hard_white_rim and dist >= r_outer - 1.2:
                    rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = (248, 248, 250, 255)
                elif halo_white:
                    # 模拟白底抠图混入白色污染
                    br = int(body_rgb[0] * t + 255 * (1 - t))
                    bg = int(body_rgb[1] * t + 255 * (1 - t))
                    bb = int(body_rgb[2] * t + 255 * (1 - t))
                    rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = (br, bg, bb, a)
                else:
                    rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = (*body_rgb, a)
            else:
                rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = (255, 255, 255, 0)

    # 注入孤立飞点
    for i in range(stray_dots):
        px = 2 + (i * 3) % (size - 4)
        py = 2 + ((i * 3) // (size - 4)) * 3
        if py < 12:
            o = (py * size + px) * 4
            rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3] = (250, 250, 250, 180)
    return rgba


class TestVisualAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_clean_doll_passes_without_false_positive(self):
        p = self.tmp_path / "clean.png"
        va.write_png_rgba(p, 80, 80, make_circle_doll(halo_white=False))
        w, h, rgba = va.read_png_rgba(p)
        rep = va.inspect_rgba(w, h, rgba)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["white_halo_pct"], 0.0)

    def test_02_pure_white_doll_not_flagged_as_white_halo(self):
        # 本身是纯白玩偶，边缘本来就是白色，严禁误报为白边
        p = self.tmp_path / "white_bunny.png"
        va.write_png_rgba(p, 80, 80, make_circle_doll(body_rgb=(246, 246, 248), halo_white=True))
        w, h, rgba = va.read_png_rgba(p)
        rep = va.inspect_rgba(w, h, rgba)
        self.assertEqual(rep["status"], "PASS")

    def test_03_soft_white_halo_fails_and_defringe_fixes_it(self):
        src = self.tmp_path / "halo_doll.png"
        dst = self.tmp_path / "fixed_doll.png"
        sheet = self.tmp_path / "sheet.png"
        va.write_png_rgba(src, 80, 80, make_circle_doll(body_rgb=(50, 75, 165), halo_white=True, stray_dots=8))

        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "scripts/visual_audit.py", "inspect", str(src), "--strict", "--json", "--sheet", str(sheet)],
            cwd=str(PLUGIN_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 2)
        rep = json.loads(proc.stdout)
        self.assertEqual(rep["status"], "FAIL")
        self.assertGreater(rep["white_halo_pct"], 25.0)
        self.assertTrue(sheet.is_file() and sheet.stat().st_size > 1000)

        # 一键去白边后复检必须 PASS
        subprocess.run(
            [sys.executable, "-X", "utf8", "scripts/visual_audit.py", "defringe", str(src), str(dst)],
            cwd=str(PLUGIN_ROOT),
            check=True,
            capture_output=True,
        )
        w2, h2, rgba2 = va.read_png_rgba(dst)
        rep2 = va.inspect_rgba(w2, h2, rgba2)
        self.assertEqual(rep2["status"], "PASS")
        self.assertEqual(rep2["white_halo_pct"], 0.0)
        self.assertEqual(rep2["stray_dots"], 0)
        # 验证全透明像素 RGB 已归零防缩放渗白
        self.assertEqual((rgba2[0], rgba2[1], rgba2[2], rgba2[3]), (0, 0, 0, 0))

    def test_04_hard_white_rim_detected_and_erodable(self):
        src = self.tmp_path / "hard_rim.png"
        dst = self.tmp_path / "hard_rim_fixed.png"
        va.write_png_rgba(src, 80, 80, make_circle_doll(body_rgb=(45, 55, 95), hard_white_rim=True))
        w, h, rgba = va.read_png_rgba(src)
        rep = va.inspect_rgba(w, h, rgba)
        self.assertIn(rep["status"], ("WARN", "FAIL"))
        self.assertGreater(rep["hard_white_rim"], 20)

        cleaned = va.defringe_rgba(w, h, rgba, erode_rim=1)
        va.write_png_rgba(dst, w, h, cleaned)
        rep2 = va.inspect_rgba(w, h, cleaned)
        self.assertEqual(rep2["status"], "PASS")

    def test_05_sheet_on_issue_skips_clean_files_to_save_tokens(self):
        clean = self.tmp_path / "ok.png"
        out_dir = self.tmp_path / "sheets"
        va.write_png_rgba(clean, 64, 64, make_circle_doll(halo_white=False))
        subprocess.run(
            [sys.executable, "-X", "utf8", "scripts/visual_audit.py", "inspect", str(clean), "--sheet-on-issue", str(out_dir)],
            cwd=str(PLUGIN_ROOT),
            check=True,
            capture_output=True,
        )
        self.assertFalse(out_dir.exists())


if __name__ == "__main__":
    unittest.main()
