from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from xm_mcp.knowledge import scenario, catalog
from xm_mcp.workflow import Graph, MainWindow, prepare, publish, validate_name


class WorkflowTests(unittest.TestCase):
    def test_all_examples(self):
        for i in range(1, len(catalog()["scenarios"])+1):
            with self.subTest(i=i):
                raw = scenario(str(i))["graph"]
                if i == 3:
                    with self.assertRaisesRegex(ValueError, "占位"):
                        prepare("测试", Graph.model_validate(raw))
                    continue
                graph, warnings = prepare("测试", Graph.model_validate(raw))
                self.assertFalse(warnings)
                self.assertTrue(all(n["workflow"] == "测试" for n in graph["nodes"]))
                self.assertTrue(all(isinstance(n["x"], float) for n in graph["nodes"]))
                self.assertEqual(len(graph["edges"]), len(raw["edges"]))
                self.assertEqual(len(graph["nodes"]), len(raw["nodes"]))
                self.assertEqual(len({n["card_id"] for n in graph["nodes"]}), len(raw["nodes"]))

    def test_names(self):
        for name in ("", "NUL", "CON.txt", "COM2", "C:\\tmp", "A/B", "x:ads", "..", "a\n",
                     "a. ", "x.af", "_TEMP", "YOLO训练", "寻路预设"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_name(name)

    def test_native_publication(self):
        with tempfile.TemporaryDirectory() as d, patch("xm_mcp.workflow.library", return_value=Path(d)):
            name = "重复与回读"
            graph, _ = prepare(name, Graph.model_validate(scenario("12")["graph"]))
            file = publish(name, graph)
            self.assertEqual(file, Path(d, name, name + ".af"))
            self.assertTrue(MainWindow._snapshot_matches_af(graph, str(file)))
            old = file.read_bytes()
            with self.assertRaises(ValueError):
                publish(name, graph)
            self.assertEqual(file.read_bytes(), old)
            Path(d, "已存在").mkdir()
            with self.assertRaises(ValueError):
                publish("已存在", graph)
            with patch.object(MainWindow, "_snapshot_matches_af", return_value=False):
                with self.assertRaisesRegex(ValueError, "回读不一致"):
                    publish("取消", graph)
            self.assertFalse(Path(d, "取消").exists())

    def test_structural_rejections(self):
        for variant in ("冒名参数", "空端口", "不存在", "重复ID", "重复线", "无界", "循环次数", "未连接", "坐标"):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                raw = scenario("06")["graph"]
                nodes, edges = raw["nodes"], raw["edges"]
                if variant == "冒名参数":
                    nodes[1]["params"]["识别对像"] = "abc"
                if variant == "空端口":
                    edges[2]["from"]["port"] = "不存在"
                if variant == "不存在":
                    edges[0]["to"]["node"] = 777
                if variant == "重复ID":
                    nodes[1]["id"] = 1
                if variant == "重复线":
                    edges.append(edges[2])
                if variant == "无界":
                    edges[1]["to"]["port"] = "入口"
                    edges[1].pop("params")
                if variant == "循环次数":
                    edges[1].pop("params")
                if variant == "未连接":
                    edges.pop()
                if variant == "坐标":
                    del nodes[0]["x"]
                prepare("检查", Graph.model_validate(raw))

    def test_reject_missing_loop_target(self):
        raw = scenario("12")["graph"]
        edge = next(e for e in raw["edges"] if e["to"]["port"] == "循环")
        edge["params"]["循环设置"]["终止"]["节点"] = "999"
        with self.assertRaisesRegex(ValueError, "终止节点"):
            prepare("循环", Graph.model_validate(raw))

    def test_auto_layout(self):
        raw = scenario("05")["graph"]
        for n in raw["nodes"]:
            del n["x"], n["y"]
        data, _ = prepare("分支布局", Graph.model_validate(raw))
        start, detector, yes, no = data["nodes"]
        self.assertLess(start["x"], detector["x"])
        self.assertLess(detector["x"], yes["x"])
        self.assertEqual(yes["x"], no["x"])
        self.assertNotEqual(yes["y"], no["y"])
        from xm_mcp.workflow import _layout
        for n in data["nodes"]:
            n.update(x=None,y=None)
        yes["params"]["成员"]=["OCR"]*32
        _layout(data["nodes"],data["edges"])
        self.assertEqual(abs(yes["y"]-no["y"]),250)
