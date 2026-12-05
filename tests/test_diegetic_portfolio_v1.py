"""Unit tests for the Data-Driven Diegetic 3D Portfolio Container & Guide System."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
import wave

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from portfolio_exhibit_system import (  # noqa: E402
    DiegeticPortfolioGuideController,
    build_mock_swap_manifest,
    build_real_portfolio_manifest,
    render_signboards_for_manifest,
    synthesize_school_chime_wav,
)


class DiegeticPortfolioV1Tests(unittest.TestCase):
    def test_container_content_decoupling_renders_distinct_boards(self) -> None:
        real_manifest = build_real_portfolio_manifest()
        mock_manifest = build_mock_swap_manifest()
        self.assertFalse(real_manifest["private_media_used"])
        self.assertEqual(len(real_manifest["exhibits"]), 4)
        self.assertEqual(len(mock_manifest["exhibits"]), 4)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_imgs = render_signboards_for_manifest(real_manifest, root / "real")
            mock_imgs = render_signboards_for_manifest(mock_manifest, root / "mock")
            for key in ("blackboard", "calendar", "signpost", "gate_notice"):
                rp = Path(real_imgs[key])
                mp = Path(mock_imgs[key])
                self.assertTrue(rp.is_file() and mp.is_file())
                self.assertNotEqual(rp.read_bytes(), mp.read_bytes(), f"{key} should reflect swapped JSON manifest")

    def test_zone_broadcast_once_calendar_progress_and_toggle(self) -> None:
        manifest = build_real_portfolio_manifest()
        ctrl = DiegeticPortfolioGuideController(manifest)
        self.assertFalse(ctrl.calendar_expanded)
        self.assertTrue(ctrl.toggle_calendar())

        # Start inside classroom exhibit 1
        s1 = ctrl.step(-195.0, 110.0, 0.04)
        self.assertEqual(s1["visited_count"], 1)
        self.assertTrue(s1["chime_fired"])
        self.assertEqual(s1["newly_visited"], "exhibit_01_classroom_llm")
        self.assertIsNotNone(s1["active_broadcast"])

        # Stepping again in same zone must NOT repeat broadcast spam
        s1_again = ctrl.step(-190.0, 105.0, 0.5)
        self.assertEqual(s1_again["visited_count"], 1)
        self.assertFalse(s1_again["chime_fired"])

        # Walk through door, teaching building signpost, and campus gate
        s2 = ctrl.step(350.0, 0.0, 0.5)
        self.assertEqual(s2["visited_count"], 2)
        self.assertEqual(s2["newly_visited"], "exhibit_02_door_physics")

        s3 = ctrl.step(980.0, 0.0, 0.5)
        self.assertEqual(s3["visited_count"], 3)
        self.assertEqual(s3["newly_visited"], "exhibit_03_teaching_uv")

        s4 = ctrl.step(1460.0, 0.0, 0.5)
        self.assertEqual(s4["visited_count"], 4)
        self.assertEqual(s4["newly_visited"], "exhibit_04_campus_gate_timeline")
        self.assertEqual(s4["visited_dates"], ["10/15", "10/16", "10/17", "10/18"])

        hud = ctrl.format_calendar_hud()
        self.assertIn("(4/4)", hud)
        self.assertIn("[✓] 10/17", hud)

    def test_school_chime_wav_synthesis_valid_pcm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "chime.wav"
            info = synthesize_school_chime_wav(wav_path)
            self.assertEqual(info["sample_rate"], 44100)
            self.assertGreater(info["duration_sec"], 2.0)
            with wave.open(str(wav_path), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                frames = wf.readframes(wf.getnframes())
                self.assertTrue(any(b != 0 for b in frames[:4096]))

    def test_leave_zone_clears_current_and_broadcasts_queue(self) -> None:
        manifest = build_real_portfolio_manifest()
        ctrl = DiegeticPortfolioGuideController(manifest)
        first, second = manifest["exhibits"][:2]
        ctrl.step(*first["trigger_xy"], 0.01)
        state = ctrl.step(*second["trigger_xy"], 0.01)
        self.assertEqual(state["active_broadcast"]["exhibit_id"], first["exhibit_id"])
        self.assertFalse(state["chime_fired"])
        state = ctrl.step(9999, 9999, 20)
        self.assertIsNone(state["current_exhibit_id"])
        self.assertEqual(state["active_broadcast"]["exhibit_id"], second["exhibit_id"])
        self.assertTrue(state["chime_fired"])

    def test_invalid_input_does_not_mutate_progress(self) -> None:
        manifest = build_real_portfolio_manifest()
        ctrl = DiegeticPortfolioGuideController(manifest)
        with self.assertRaises(ValueError):
            ctrl.step(float("nan"), 0, 1)
        self.assertEqual(ctrl.visited_ids, set())
        manifest["exhibits"][1]["exhibit_id"] = manifest["exhibits"][0]["exhibit_id"]
        with self.assertRaises(ValueError):
            DiegeticPortfolioGuideController(manifest)


if __name__ == "__main__":
    unittest.main()
