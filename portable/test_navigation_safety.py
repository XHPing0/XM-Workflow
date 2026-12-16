"""Offline navigation tests use arrays and geometry only, with no device sink."""
import math
import os
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(sys.executable).parent if os.getenv("XM_UI_TEST_INSTALLED") == "1"
                       else root/"XM源码"))
import numpy as np
from mainapp.zujian import pathfinder_core as core, pathfinder_playback as pb
from mainapp.zujian.navigation import following, runner, road_masks, route_planner
from mainapp.script_engine import pathfinding_turn


class Navigation(unittest.TestCase):
    def test_public_api(self):
        self.assertIs(core.road_mask_from_colors, road_masks.road_mask_from_colors)
        self.assertIs(core.plan_route_astar, route_planner.plan_route_astar)
        self.assertIs(pb.PathFollower, following.PathFollower)
        self.assertIs(pb.PlaybackEngine, runner.PlaybackEngine)
        pathfinding_turn.install_engine()
        step = pb.PathFollower.step
        pathfinding_turn.install_engine()
        self.assertIs(step, pb.PathFollower.step)

    def test_route_and_obstacle(self):
        mask = np.full((48, 64), 255, np.uint8)
        start, goal = (6, 5), (52, 37)
        line = core.plan_route_astar(mask, start, goal)
        self.assertTrue(np.allclose([line[0],line[-1]], [start,goal]))
        self.assertAlmostEqual(core.route_length(line), math.dist(start,goal), places=5)
        self.assertAlmostEqual(pb.polyline_length(line), core.route_length(line))
        mask[:,28:32] = 0
        self.assertIsNone(core.plan_route_astar(mask, start, goal))

    def test_settings(self):
        before = pb.DEFAULTS.copy()
        self.assertEqual(len(before), 211)
        config = pb.settings_from_params({"寻路按键配置":{"前":"F"},
                                          "寻路设定":{"nav_outer_px":87,"custom_flag":True}})
        self.assertEqual(config["key_fwd"], "F")
        self.assertEqual(pb.merge_settings(config, {"custom_flag":False})["nav_outer_px"], 87)
        self.assertTrue(config["custom_flag"])
        self.assertEqual(pb.DEFAULTS, before)

    def test_projection(self):
        route = [[0,0],[6,0],[6,8]]
        along, x, y, segment, _ = pb.project_on_polyline(route, 9, 3)
        self.assertEqual((along,x,y,segment), (9,6,3,1))
        self.assertEqual(tuple(pb.point_at_arclen(route, along)[:2]), (6,3))


if __name__ == "__main__":
    unittest.main()
