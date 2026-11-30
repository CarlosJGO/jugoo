import importlib.util
from pathlib import Path
import unittest

_SCRIPT = Path(__file__).resolve().parents[2] / "packaging" / "hyprland" / "ventanas.py"
_spec = importlib.util.spec_from_file_location("jugoo_ventanas", _SCRIPT)
ventanas = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ventanas)

MONITOR = {"x": 0, "y": 0, "width": 1920, "height": 1080, "scale": 1.0, "reserved": [0, 40, 0, 0]}
AREA = ventanas.work_area(MONITOR)


class VentanasGeometryTests(unittest.TestCase):
    def test_work_area_respects_reserved_space(self):
        self.assertEqual(AREA, (0, 40, 1920, 1040))

    def test_halves_cover_area_with_gaps(self):
        left = ventanas.zone_rect("left", AREA)
        right = ventanas.zone_rect("right", AREA)
        gap = ventanas.GAP
        self.assertEqual(left[0], gap)
        self.assertEqual(left[1], 40 + gap)
        self.assertEqual(left[0] + left[2] + gap, right[0])
        self.assertEqual(right[0] + right[2], 1920 - gap)

    def test_quarters_tile_without_overlap(self):
        tl = ventanas.zone_rect("top-left", AREA)
        br = ventanas.zone_rect("bottom-right", AREA)
        self.assertLess(tl[0] + tl[2], br[0])
        self.assertLess(tl[1] + tl[3], br[1])
        self.assertEqual(br[1] + br[3], 1080 - ventanas.GAP)

    def test_grid_stretches_short_last_row(self):
        rects = ventanas.grid_rects(3, AREA)
        self.assertEqual(len(rects), 3)
        self.assertEqual(rects[0][2], rects[1][2])
        self.assertGreater(rects[2][2], rects[0][2])

    def test_client_rect_leaves_room_for_title_bar(self):
        self.assertEqual(ventanas.client_rect((10, 20, 300, 400), 28), (10, 48, 300, 372))

    def test_drop_zones(self):
        self.assertEqual(ventanas.drop_zone(0, 540, MONITOR), "left")
        self.assertEqual(ventanas.drop_zone(1919, 540, MONITOR), "right")
        self.assertEqual(ventanas.drop_zone(960, 0, MONITOR), "max")
        self.assertEqual(ventanas.drop_zone(0, 10, MONITOR), "top-left")
        self.assertEqual(ventanas.drop_zone(1919, 1075, MONITOR), "bottom-right")
        self.assertIsNone(ventanas.drop_zone(960, 540, MONITOR))

    def test_window_edge_snaps_to_that_side(self):
        window = {"at": [-4, 200], "size": [700, 500]}
        self.assertEqual(ventanas.drop_zone(180, 400, MONITOR, window, 28), "left")
        window = {"at": [1230, 200], "size": [700, 500]}
        self.assertEqual(ventanas.drop_zone(1700, 400, MONITOR, window, 28), "right")

    def test_maximize_toggle_accepts_a_window_the_compositor_nudged(self):
        self.assertTrue(ventanas.fills_work_area((6, 60, 1908, 983), AREA, 28))
        self.assertFalse(ventanas.fills_work_area((200, 160, 800, 600), AREA, 28))
        self.assertFalse(ventanas.fills_work_area((20, 80, 1880, 500), AREA, 28))

    def test_remember_snap_keeps_the_size_from_before_the_snap(self):
        state = {"snaps": {}, "minimized": []}
        window = {"address": "0x1", "at": [40, 80], "size": [640, 480]}
        ventanas.remember_snap(state, window, (8, 93, 1904, 979), "max")
        window = {"address": "0x1", "at": [6, 70], "size": [1900, 990]}
        ventanas.remember_snap(state, window, (8, 93, 1904, 979), "max")
        self.assertEqual(state["snaps"]["0x1"]["orig"], [40, 80, 640, 480])

    def test_workspace_target(self):
        self.assertEqual(ventanas.workspace_target("3"), "3")
        self.assertEqual(ventanas.workspace_target("juegos"), "name:juegos")
        self.assertIsNone(ventanas.workspace_target("special:minimizados"))

    def test_rotated_monitor_swaps_bounds(self):
        rotated = dict(MONITOR, transform=1)
        self.assertEqual(ventanas.monitor_bounds(rotated), (0, 0, 1080, 1920))


if __name__ == "__main__":
    unittest.main()
