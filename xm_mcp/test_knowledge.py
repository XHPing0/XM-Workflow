import json
import unittest
from pathlib import Path

from xm_mcp import knowledge


class KnowledgeTests(unittest.TestCase):
    def test_catalog_lookup(self):
        index = knowledge.catalog()
        self.assertEqual(len(index["cards"]), 18)
        self.assertEqual(len(index["rules"]), 9)
        self.assertEqual(len(index["scenarios"]), 20)
        self.assertEqual(knowledge.catalog("运行监护")["scenarios"][0]["id"],"20")
        self.assertEqual(len(knowledge.scenario("20")["watchdog_events"]),6)
        self.assertEqual(knowledge.catalog("全局触发器")["scenarios"][0]["id"],"19")
        self.assertEqual(knowledge.scenario("19")["trigger_events"][-1]["verify"]["frame_id"],13)
        self.assertIn("OCR", knowledge.catalog("读字")["cards"])
        self.assertIn("图片", knowledge.catalog("yolo")["cards"])
        self.assertIn("延迟", knowledge.catalog("抖动最小值")["cards"])
        self.assertIn("鼠标", knowledge.catalog("单击 双击")["cards"])
        self.assertEqual(knowledge.catalog("未知场景_123")["scenarios"], [])
        self.assertIn("关键词未命中", knowledge.catalog("未知场景_123")["guide"][-1])
        self.assertEqual(knowledge.catalog("反向推动")["rules"][0]["name"], "whitebox")
        self.assertIn("xm_ask_capability", knowledge.rule("白盒")["summary"])
        self.assertIn("program_uses", knowledge.card("系统")["guide"])

    def test_all_cards(self):
        count = 0
        for kind, item in knowledge.catalog()["cards"].items():
            with self.subTest(kind=kind):
                data = knowledge.card(item["label"])
                self.assertEqual(data["type"], kind)
                self.assertIn("common", data["ports"])
                self.assertIn("minimal", data["examples"])
                self.assertIn("conflicts", data)
                encoded = json.dumps(data, ensure_ascii=False)
                self.assertNotIn('"evidence"', encoded)
                self.assertNotIn("XM源码/", encoded)
                self.assertNotIn("snippetCompilation", encoded)
                count += len(data["fields"])
        self.assertEqual(count,283)
        field=knowledge.card("原图精确匹配")["fields"]["原图精确匹配"]
        self.assertEqual(field["type"],"boolean")
        self.assertFalse(field["engineDefault"])
        self.assertIn("client_rect",knowledge.card("图片")["fields"]["图片列表"]["children"])
        self.assertIn("工作流",knowledge.card("鼠标")["fields"]["窗口来源"]["enum"])
        self.assertIn("按点取色",knowledge.card("颜色")["fields"]["范围来源"]["enum"])
        self.assertNotIn("按点取色",knowledge.card("OCR")["fields"]["范围来源"]["enum"])
        self.assertIn("xm_capture",knowledge.card("图片")["fields"]["目标窗口"]["children"])
        self.assertEqual(knowledge.card("等待画面稳定")["ports"]["common"]["outputs"], ["出口","超时","采集失败"])
        self.assertEqual(knowledge.card("组合")["fields"]["operator"]["enum"],
                         ["all", "any", "at_least", "sequence"])

    def test_port_and_field_constraints(self):
        change = knowledge.card("侦测")
        self.assertIn("参数", change["ports"]["common"]["outputs"])
        self.assertIn("出现", change["fields"]["目标状态"]["allowedEnum"])
        self.assertEqual(change["fields"]["最小位移px"]["uiRange"][0], 0)
        self.assertFalse(change["conflicts"])
        group = knowledge.card("多条件")
        self.assertIn("变化", group["fields"]["成员"]["itemEnum"])
        self.assertTrue(group["ports"]["dynamic"])
        self.assertTrue(group["dynamicExamples"])
        self.assertEqual(knowledge.card(" ocr ")["type"], "OCR")

    def test_rules(self):
        for entry in knowledge.catalog()["rules"]:
            with self.subTest(name=entry["name"]):
                rule = knowledge.rule(entry["name"])
                self.assertEqual(rule["title"], entry["title"])
                self.assertTrue(rule["sections"])
                self.assertNotIn('"sources"', json.dumps(rule))
                self.assertEqual(knowledge.rule(entry["label"]), rule)
                self.assertEqual(knowledge.rule(entry["title"]), rule)
        self.assertEqual(knowledge.rule("连线")["allowed_targets"]["启动"], ["入口"])

    def test_all_scenario_graphs_are_preserved(self):
        base = Path(__file__).resolve().parents[1] / "XM卡片知识库" / "examples"
        for entry in knowledge.catalog()["scenarios"]:
            with self.subTest(id=entry["id"]):
                stem = entry["id"] + "-" + entry["name"]
                original = json.loads((base / (stem + ".json")).read_text(encoding="utf-8"))
                for key in (entry["id"], str(int(entry["id"])), entry["name"], stem, entry["intent"]):
                    result = knowledge.scenario(key)
                    self.assertEqual(result["graph"], original["graph"])
                    self.assertEqual(result["resources"], original["resources"])
                    self.assertTrue(result["verificationScope"])
        self.assertIn("占位", knowledge.scenario("03")["resources"][0])

    def test_caller_cannot_contaminate_another_lookup(self):
        knowledge.scenario("1")["graph"]["nodes"].clear()
        self.assertTrue(knowledge.scenario("1")["graph"]["nodes"])
        knowledge.card("OCR")["fields"].clear()
        self.assertTrue(knowledge.card("OCR")["fields"])

    def test_reject_invalid_names_instead_of_reading_paths(self):
        for function in (knowledge.card, knowledge.scenario, knowledge.rule):
            for value in (None, "", "  ", "../manifest.json", "cards/OCR.json", "未知项"):
                with self.subTest(function=function.__name__, value=value):
                    with self.assertRaises(ValueError):
                        function(value)
        with self.assertRaises(ValueError):
            knowledge.catalog(None)
