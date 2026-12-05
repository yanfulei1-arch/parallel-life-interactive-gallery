"""Data-driven Diegetic 3D Portfolio Container System ("美术馆容器 vs 展品数据").

Strictly separates the **Portfolio Container** (spatial routing, zone triggers, 📢 broadcast
state machine, 📅 calendar progress tracking, and diegetic signboard texture generation)
from **Exhibit Content** (`portfolio_exhibit_manifest.json` vs `portfolio_mock_swap_manifest.json`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import struct
import wave
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import Image, ImageDraw, ImageFont

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # Embedded Unreal Engine Python lacks Pillow; runtime only needs manifest/controller
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]

TOOLS_DIR = Path(__file__).resolve().parent


def _require_pil() -> None:
    if Image is None or ImageDraw is None or ImageFont is None:
        raise RuntimeError("Pillow (PIL) is required for rendering signboard images")


def _load_font(size: int, bold: bool = False) -> Any:
    _require_pil()
    candidates = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyhbd.ttc"]
    )
    for path in candidates:
        p = Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_real_portfolio_manifest() -> dict[str, Any]:
    """Load the public authored exhibition; presentation data only."""
    return json.loads((TOOLS_DIR.parent / "data" / "exhibits.json").read_text(encoding="utf-8"))


def build_mock_swap_manifest() -> dict[str, Any]:
    """Unrelated synthetic exhibit content for the same container."""
    return json.loads((TOOLS_DIR.parent / "data" / "mock.json").read_text(encoding="utf-8"))


def load_portfolio_manifest(workspace_root: Path | None = None, *, kind: str = "real") -> dict[str, Any]:
    ws = workspace_root or TOOLS_DIR.parent
    out_dir = ws / "outputs" / "diegetic-portfolio-v1"
    fname = "portfolio_exhibit_manifest.json" if kind == "real" else "portfolio_mock_swap_manifest.json"
    p = out_dir / fname
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return build_real_portfolio_manifest() if kind == "real" else build_mock_swap_manifest()


class DiegeticPortfolioGuideController:
    """Data-driven spatial router + 📢 PA broadcast trigger + 📅 calendar checklist tracker."""

    def __init__(self, manifest: dict[str, Any]) -> None:
        ids: set[str] = set()
        for ex in manifest.get("exhibits", []):
            eid = ex.get("exhibit_id")
            if not isinstance(eid, str) or not eid or eid in ids:
                raise ValueError("Exhibit IDs must be unique non-empty strings")
            ids.add(eid)
            xy = ex.get("trigger_xy", [])
            if len(xy) != 2 or not all(math.isfinite(float(v)) for v in xy):
                raise ValueError("Trigger coordinates must contain two finite numbers")
            if not math.isfinite(float(ex["trigger_radius_cm"])) or float(ex["trigger_radius_cm"]) <= 0:
                raise ValueError("Trigger radius must be positive and finite")
            dur = float(ex.get("broadcast_duration_sec", 4.0))
            if not math.isfinite(dur) or dur <= 0:
                raise ValueError("Broadcast duration must be positive and finite")
        self.manifest = manifest
        self.exhibits: list[dict[str, Any]] = sorted(
            list(manifest.get("exhibits", [])), key=lambda e: int(e.get("order", 0))
        )
        self.visited_ids: set[str] = set()
        self.visited_order: list[str] = []
        self.events: list[dict[str, Any]] = []
        self.elapsed_sec: float = 0.0
        self.calendar_expanded: bool = False
        self.active_broadcast: dict[str, Any] | None = None
        self.broadcast_remaining_sec: float = 0.0
        self.current_exhibit_id: str | None = None
        self.broadcast_queue: list[dict[str, Any]] = []

    def toggle_calendar(self) -> bool:
        self.calendar_expanded = not self.calendar_expanded
        return self.calendar_expanded

    def step(self, player_x: float, player_y: float, dt_sec: float) -> dict[str, Any]:
        if not all(math.isfinite(float(v)) for v in (player_x, player_y, dt_sec)):
            raise ValueError("Player coordinates and dt must be finite")
        dt = max(0.0, float(dt_sec))
        self.elapsed_sec += dt
        if self.broadcast_remaining_sec > 0.0:
            self.broadcast_remaining_sec = max(0.0, self.broadcast_remaining_sec - dt)
            if self.broadcast_remaining_sec <= 0.0:
                self.active_broadcast = None

        chime_fired = False
        newly_visited: str | None = None
        active_zone_exhibit: dict[str, Any] | None = None
        best_dist = float("inf")
        self.current_exhibit_id = None

        for ex in self.exhibits:
            tx, ty = float(ex["trigger_xy"][0]), float(ex["trigger_xy"][1])
            rad = float(ex["trigger_radius_cm"])
            dist = math.hypot(float(player_x) - tx, float(player_y) - ty)
            if dist <= rad and dist < best_dist:
                best_dist = dist
                active_zone_exhibit = ex

        if active_zone_exhibit is not None:
            eid = str(active_zone_exhibit["exhibit_id"])
            self.current_exhibit_id = eid
            if eid not in self.visited_ids:
                self.visited_ids.add(eid)
                self.visited_order.append(eid)
                newly_visited = eid
                self.broadcast_queue.append(active_zone_exhibit)
                self.events.append(
                    {
                        "t_sec": round(self.elapsed_sec, 3),
                        "event_type": "exhibit_zone_entered",
                        "exhibit_id": eid,
                        "date_label": str(active_zone_exhibit["date_label"]),
                        "player_xy": [round(float(player_x), 1), round(float(player_y), 1)],
                        "broadcast_ja": str(active_zone_exhibit["broadcast_ja"]),
                        "broadcast_zh": str(active_zone_exhibit["broadcast_zh"]),
                        "chime_triggered": False,
                    }
                )

        if self.active_broadcast is None and self.broadcast_queue:
            ex = self.broadcast_queue.pop(0)
            dur = float(ex.get("broadcast_duration_sec", 4.0))
            self.broadcast_remaining_sec = dur
            self.active_broadcast = {key: str(ex[key]) for key in (
                "exhibit_id", "date_label", "title_ja", "title_zh", "broadcast_ja", "broadcast_zh"
            )}
            chime_fired = True
            self.events.append({"t_sec": round(self.elapsed_sec, 3),
                                "event_type": "pa_broadcast_triggered",
                                "exhibit_id": str(ex["exhibit_id"]),
                                "chime_triggered": True})

        if self.active_broadcast is not None:
            self.active_broadcast = dict(self.active_broadcast)
            self.active_broadcast["remaining_sec"] = round(self.broadcast_remaining_sec, 3)

        visited_dates = [
            str(ex["date_label"]) for ex in self.exhibits if str(ex["exhibit_id"]) in self.visited_ids
        ]
        return {
            "t_sec": round(self.elapsed_sec, 3),
            "visited_count": len(self.visited_ids),
            "total_exhibits": len(self.exhibits),
            "visited_dates": visited_dates,
            "current_exhibit_id": self.current_exhibit_id,
            "newly_visited": newly_visited,
            "chime_fired": chime_fired,
            "active_broadcast": self.active_broadcast,
            "calendar_expanded": self.calendar_expanded,
            "checklist": [
                {
                    "exhibit_id": str(ex["exhibit_id"]),
                    "date_label": str(ex["date_label"]),
                    "title_ja": str(ex["title_ja"]),
                    "title_zh": str(ex["title_zh"]),
                    "visited": str(ex["exhibit_id"]) in self.visited_ids,
                }
                for ex in self.exhibits
            ],
        }

    def format_calendar_hud(self) -> str:
        header = f"📅 {self.manifest.get('calendar_month_label_zh', '展示日程')} ({len(self.visited_ids)}/{len(self.exhibits)})"
        lines = [header]
        for ex in self.exhibits:
            mark = "[✓]" if str(ex["exhibit_id"]) in self.visited_ids else "[ ]"
            lines.append(f"  {mark} {ex['date_label']} {ex['title_ja']}")
        return "\n".join(lines)


def _draw_chalk_texture(img: Any) -> None:
    draw = ImageDraw.Draw(img)
    w, h = img.size
    # Subtle slate chalk dust lines for authentic Japanese classroom blackboard feel
    for i in range(18, h, 36):
        draw.line([(20, i), (w - 20, i)], fill=(34, 62, 48), width=1)
    draw.rectangle([(10, 10), (w - 11, h - 11)], outline=(146, 104, 64), width=8)


def render_signboards_for_manifest(manifest: dict[str, Any], out_dir: Path) -> dict[str, str]:
    """Render all 4 diegetic exhibition textures dynamically from any manifest JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    exhibits = sorted(list(manifest.get("exhibits", [])), key=lambda e: int(e.get("order", 0)))

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(20, bold=False)
    f_item = _load_font(23, bold=True)
    f_small = _load_font(18, bold=False)

    # 1. Classroom Blackboard (1024x512)
    bb_path = out_dir / "board_classroom_blackboard.png"
    bb = Image.new("RGB", (1024, 512), (24, 52, 38))
    _draw_chalk_texture(bb)
    d = ImageDraw.Draw(bb)
    d.text((38, 28), str(manifest["blackboard_header_ja"]), font=f_title, fill=(246, 244, 232))
    d.text((40, 74), str(manifest["blackboard_header_zh"]), font=f_sub, fill=(182, 224, 198))
    d.line([(38, 112), (986, 112)], fill=(195, 212, 196), width=2)

    y = 128
    chalk_colors = [(255, 224, 145), (168, 225, 250), (255, 190, 168), (195, 240, 195)]
    for idx, ex in enumerate(exhibits[:4]):
        col = chalk_colors[idx % len(chalk_colors)]
        d.text((44, y), f"{ex['order']}. [{ex['date_label']}] {ex['title_ja']}", font=f_item, fill=col)
        d.text((82, y + 32), f"{ex['route_arrow_zh']}", font=f_small, fill=(224, 232, 226))
        y += 72

    d.rounded_rectangle([(38, 428), (986, 480)], radius=8, fill=(18, 40, 29), outline=(218, 200, 140), width=2)
    d.text((56, 441), str(manifest["blackboard_controls_line"]), font=f_sub, fill=(255, 236, 170))
    bb.save(bb_path, format="PNG")

    # 2. Classroom Wall Calendar (768x1024)
    cal_path = out_dir / "board_classroom_calendar.png"
    cal = Image.new("RGB", (768, 1024), (248, 244, 235))
    dc = ImageDraw.Draw(cal)
    dc.rectangle([(0, 0), (768, 138)], fill=(192, 66, 56))
    dc.text((34, 24), str(manifest["calendar_month_label_ja"]), font=_load_font(34, bold=True), fill=(255, 252, 245))
    dc.text((36, 78), str(manifest["calendar_month_label_zh"]), font=_load_font(22, bold=False), fill=(255, 228, 222))

    # Draw 5x7 calendar grid (Oct 2026 starts Thu)
    day_by_num = {int(ex["date_day"]): ex for ex in exhibits}
    gx0, gy0 = 32, 158
    cw, ch = 100, 74
    weekdays = ("日", "月", "火", "水", "木", "金", "土")
    for wd_i, wd in enumerate(weekdays):
        col = (190, 56, 56) if wd_i == 0 else (48, 86, 150) if wd_i == 6 else (60, 62, 68)
        dc.text((gx0 + wd_i * cw + 36, gy0), wd, font=_load_font(22, bold=True), fill=col)

    grid_top = gy0 + 38
    start_offset = 4  # Oct 1, 2026 = Thursday
    for day in range(1, 32):
        cell_idx = start_offset + (day - 1)
        row, col_i = divmod(cell_idx, 7)
        x0 = gx0 + col_i * cw
        y0 = grid_top + row * ch
        dc.rectangle([(x0, y0), (x0 + cw - 4, y0 + ch - 4)], fill=(255, 253, 249), outline=(210, 204, 192), width=2)
        dc.text((x0 + 10, y0 + 8), str(day), font=_load_font(20, bold=(day in day_by_num)), fill=(42, 44, 48))
        if day in day_by_num:
            dc.ellipse([(x0 + 6, y0 + 4), (x0 + 52, y0 + 44)], outline=(212, 42, 38), width=4)
            dc.text((x0 + 10, y0 + 44), f"展示#{day_by_num[day]['order']}", font=_load_font(15, bold=True), fill=(200, 42, 38))

    # Schedule legend at bottom of calendar
    ly = 626
    dc.line([(32, ly - 10), (736, ly - 10)], fill=(180, 174, 162), width=2)
    for ex in exhibits[:4]:
        dc.rounded_rectangle([(32, ly), (736, ly + 84)], radius=10, fill=(255, 250, 240), outline=(206, 98, 76), width=2)
        # Drawn mini calendar icon (no emoji glyph dependency)
        dc.rounded_rectangle([(48, ly + 13), (72, ly + 37)], radius=3, fill=(255, 255, 255), outline=(192, 66, 56), width=2)
        dc.rectangle([(48, ly + 13), (72, ly + 21)], fill=(192, 66, 56))
        dc.text((84, ly + 10), f"{ex['date_label']}  {ex['title_ja']}", font=_load_font(24, bold=True), fill=(42, 38, 36))
        dc.text((84, ly + 46), f"{ex['title_zh']}", font=_load_font(19, bold=False), fill=(108, 76, 62))
        ly += 96
    cal.save(cal_path, format="PNG")

    # 3. Campus Wooden Signpost (1024x640, weathered cedar boards)
    sign_path = out_dir / "board_campus_wooden_signpost.png"
    sg = Image.new("RGB", (1024, 640), (142, 96, 56))
    ds = ImageDraw.Draw(sg)
    for plank_i in range(4):
        py0 = plank_i * 160
        shade = 138 + (plank_i % 2) * 14
        ds.rectangle([(0, py0), (1024, py0 + 156)], fill=(shade, int(shade * 0.68), int(shade * 0.39)))
        ds.line([(0, py0 + 156), (1024, py0 + 156)], fill=(78, 48, 24), width=5)
    # Dark plaque overlay for crisp sunlight readability
    ds.rounded_rectangle([(28, 26), (996, 614)], radius=14, fill=(58, 38, 22), outline=(228, 192, 138), width=5)
    for bx, by in ((50, 48), (974, 48), (50, 592), (974, 592)):
        ds.ellipse([(bx - 9, by - 9), (bx + 9, by + 9)], fill=(182, 174, 160), outline=(40, 32, 26), width=2)

    ds.text((64, 48), str(manifest["signpost_title_ja"]), font=_load_font(33, bold=True), fill=(255, 232, 176))
    ds.text((64, 92), str(manifest["signpost_title_zh"]), font=_load_font(21, bold=False), fill=(230, 214, 186))
    ds.line([(64, 132), (960, 132)], fill=(198, 158, 108), width=2)

    sy = 152
    for idx, ex in enumerate(exhibits[:4]):
        bg = (74, 49, 30) if idx % 2 == 0 else (66, 44, 27)
        ds.rounded_rectangle([(58, sy), (966, sy + 96)], radius=10, fill=bg, outline=(190, 146, 94), width=2)
        ds.text((78, sy + 12), f"{ex['route_arrow_ja']}", font=_load_font(27, bold=True), fill=(252, 244, 224))
        ds.text((78, sy + 52), f"[{ex['date_label']}] {ex['route_arrow_zh']}", font=_load_font(20, bold=False), fill=(246, 206, 132))
        sy += 110
    sg.save(sign_path, format="PNG")

    # 4. Campus Gate Notice Board (1024x512)
    gate_path = out_dir / "board_campus_gate_notice.png"
    gt = Image.new("RGB", (1024, 512), (48, 42, 38))
    dg = ImageDraw.Draw(gt)
    dg.rounded_rectangle([(18, 18), (1006, 494)], radius=16, fill=(42, 52, 66), outline=(235, 186, 108), width=6)
    dg.text((54, 46), str(manifest["gate_notice_title_ja"]), font=_load_font(34, bold=True), fill=(255, 222, 148))
    dg.text((54, 96), str(manifest["gate_notice_title_zh"]), font=_load_font(23, bold=False), fill=(198, 222, 246))
    dg.line([(54, 142), (970, 142)], fill=(142, 168, 198), width=2)
    dg.text((54, 174), str(manifest["gate_notice_body_ja"]), font=_load_font(25, bold=True), fill=(246, 248, 252))
    dg.text((54, 232), str(manifest["gate_notice_body_zh"]), font=_load_font(22, bold=False), fill=(208, 224, 240))
    last_ex = exhibits[-1]
    dg.rounded_rectangle([(54, 326), (970, 444)], radius=10, fill=(30, 38, 50), outline=(120, 206, 238), width=2)
    dg.rounded_rectangle([(74, 351), (98, 375)], radius=3, fill=(242, 248, 255), outline=(120, 206, 238), width=2)
    dg.rectangle([(74, 351), (98, 359)], fill=(208, 72, 62))
    dg.text((112, 348), f"{last_ex['date_label']}  {last_ex['title_ja']}", font=_load_font(26, bold=True), fill=(145, 226, 252))
    dg.text((112, 392), f"{last_ex['broadcast_zh']}", font=_load_font(20, bold=False), fill=(224, 234, 246))
    gt.save(gate_path, format="PNG")

    return {
        "blackboard": str(bb_path),
        "calendar": str(cal_path),
        "signpost": str(sign_path),
        "gate_notice": str(gate_path),
    }


def synthesize_school_chime_wav(out_wav: Path, *, sample_rate: int = 44100) -> dict[str, Any]:
    """Synthesize royalty-free warm Japanese school Westminster chime (F4 -> A4 -> G4 -> C4)."""
    notes = (
        (349.23, 0.56),  # F4
        (440.00, 0.56),  # A4
        (392.00, 0.56),  # G4
        (261.63, 1.05),  # C4
    )
    samples: list[int] = []
    for freq, dur in notes:
        n_samp = int(sample_rate * dur)
        for i in range(n_samp):
            t = i / sample_rate
            attack = min(1.0, t / 0.015)
            decay = math.exp(-3.1 * t)
            wave_val = (
                0.68 * math.sin(2.0 * math.pi * freq * t)
                + 0.22 * math.sin(2.0 * math.pi * (freq * 2.0) * t) * math.exp(-2.0 * t)
                + 0.10 * math.sin(2.0 * math.pi * (freq * 3.0) * t) * math.exp(-4.0 * t)
            )
            val = max(-1.0, min(1.0, attack * decay * wave_val * 0.55))
            samples.append(int(val * 32767))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))

    return {
        "wav_path": str(out_wav),
        "sample_rate": sample_rate,
        "frame_count": len(samples),
        "duration_sec": round(len(samples) / sample_rate, 3),
    }


def render_container_vs_content_proof(
    real_boards: dict[str, str],
    mock_boards: dict[str, str],
    out_png: Path,
) -> None:
    """Visual proof sheet comparing Real Manifest vs Mock Swap Manifest rendered by identical code."""
    w, h = 1600, 860
    canvas = Image.new("RGB", (w, h), (18, 22, 30))
    draw = ImageDraw.Draw(canvas)
    f_t = _load_font(26, bold=True)
    f_s = _load_font(16, bold=False)
    f_h = _load_font(20, bold=True)

    draw.text((36, 22), "Portfolio 容器逻辑与展品数据彻底解耦验证 (相同渲染器 + 换掉JSON内容)", font=f_t, fill=(242, 246, 252))
    draw.text(
        (36, 58),
        "左侧读取真实《平行人生》清单 | 右侧读取无关 Mock 测试作品清单 — 展厅容器代码零修改自动重绘黑板/木牌/日历",
        font=f_s,
        fill=(158, 174, 198),
    )

    def _paste_card(img_path: str, box: tuple[int, int, int, int]) -> None:
        im = Image.open(img_path).convert("RGB")
        bw = box[2] - box[0]
        bh = box[3] - box[1]
        im = im.resize((bw, bh), Image.Resampling.LANCZOS)
        canvas.paste(im, (box[0], box[1]))

    # Left: Real
    draw.rounded_rectangle([(32, 98), (784, 834)], radius=12, fill=(26, 33, 44), outline=(56, 189, 248), width=2)
    draw.text((52, 114), "实装清单 A：portfolio_exhibit_manifest.json（平行人生）", font=f_h, fill=(125, 211, 252))
    _paste_card(real_boards["blackboard"], (52, 152, 764, 508))
    _paste_card(real_boards["signpost"], (52, 524, 504, 808))
    _paste_card(real_boards["calendar"], (520, 524, 734, 808))

    # Right: Mock Swap
    draw.rounded_rectangle([(816, 98), (1568, 834)], radius=12, fill=(26, 33, 44), outline=(232, 168, 56), width=2)
    draw.text((836, 114), "替换测试 B：portfolio_mock_swap_manifest.json（任意作品数据）", font=f_h, fill=(252, 206, 118))
    _paste_card(mock_boards["blackboard"], (836, 152, 1548, 508))
    _paste_card(mock_boards["signpost"], (836, 524, 1288, 808))
    _paste_card(mock_boards["calendar"], (1304, 524, 1518, 808))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, format="PNG")


def build_all_diegetic_portfolio_assets(workspace_root: Path | None = None) -> dict[str, Any]:
    ws = workspace_root or TOOLS_DIR.parent
    out_dir = ws / "outputs" / "diegetic-portfolio-v1"
    out_dir.mkdir(parents=True, exist_ok=True)

    real_manifest = build_real_portfolio_manifest()
    mock_manifest = build_mock_swap_manifest()

    real_json_path = out_dir / "portfolio_exhibit_manifest.json"
    mock_json_path = out_dir / "portfolio_mock_swap_manifest.json"
    real_json_path.write_text(json.dumps(real_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    mock_json_path.write_text(json.dumps(mock_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    real_boards = render_signboards_for_manifest(real_manifest, out_dir / "real")
    mock_boards = render_signboards_for_manifest(mock_manifest, out_dir / "mock_swap")

    chime_info = synthesize_school_chime_wav(out_dir / "school_broadcast_chime.wav")
    proof_png = out_dir / "portfolio_container_vs_content_proof.png"
    render_container_vs_content_proof(real_boards, mock_boards, proof_png)

    return {
        "out_dir": str(out_dir),
        "real_manifest": str(real_json_path),
        "mock_manifest": str(mock_json_path),
        "real_boards": real_boards,
        "mock_boards": mock_boards,
        "chime_wav": chime_info,
        "proof_png": str(proof_png),
    }


if __name__ == "__main__":
    print(json.dumps(build_all_diegetic_portfolio_assets(), ensure_ascii=False, indent=2))
