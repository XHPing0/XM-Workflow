import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from xm_mcp.checks import check_params

KB = Path(__file__).resolve().parents[1] / "XM卡片知识库"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(kind, params):
    return check_params({"nodes": [{"id": 1, "type": kind, "params": params}], "edges": []})


class ParamTests(unittest.TestCase):
    def test_knowledge_scenarios_and_no_mutation(self):
        examples = sorted((KB / "examples").glob("*.json"))
        self.assertEqual(len(examples), 20)
        for path in examples:
            with self.subTest(example=path.name):
                graph = read(path)["graph"]
                before = deepcopy(graph)
                errors, warnings = check_params(graph)
                self.assertEqual(graph, before)
                self.assertEqual(warnings, [])
                if path.name.startswith("03-"):
                    self.assertEqual(len(errors), 1)
                    self.assertIn("占位", errors[0])
                else:
                    self.assertEqual(errors, [])

    def test_all_card_snippets(self):
        for path in (KB / "cards").glob("*.json"):
            examples = read(path)["examples"]
            for name in ("minimal", "typical"):
                with self.subTest(card=path.stem, case=name):
                    errors, _ = check(path.stem, examples[name])
                    self.assertFalse([msg for msg in errors if "占位" not in msg])
            # OCR's negative snippet only lacks a data edge, checked by XM's compiler.
            if path.stem != "OCR":
                with self.subTest(card=path.stem, case="invalid"):
                    self.assertTrue(check(path.stem, examples["invalid"]["params"])[0])

    def test_fields_and_defaults(self):
        for kind, params in [
            ("启停", {}), ("延迟", {"时长": 0}), ("鼠标", {"X轴偏移最小值": 12}),
            ("键盘", {"按键": "F", "延迟ms": "5", "执行时长": ""}),
            ("键盘", {"按键类型": "输入文本", "文本": " "}),
            ("中转", {"数据处理方式": "范围重塑", "处理值": "-1"}),
            ("OCR", {"识别范围": "-80,10,30,40", "操作模式": "提取文字"}),
        ]:
            with self.subTest(kind=kind, params=params):
                self.assertEqual(check(kind, params), ([], []))

    def test_reject_malformed_fields(self):
        for kind, params, expected in [
            ("未知", {}, "未知卡片"), ("延迟", {"时长": True}, "integer"),
            ("键盘", {"按键": "A", "延迟ms": 300}, "string"),
            ("延迟", {"延迟模式": "倒计时"}, "固定延迟"),
            ("延迟", {"时长": -1}, "时长"), ("延迟", {"秒数": 3}, "未知字段"),
            ("延迟", {"延迟模式": "指定时间", "目标时间": "24:00:00"}, "目标时间"),
            ("延迟", {"延迟模式": "参数延迟"}, "使用传入参数"),
            ("OCR", {"识别范围": "0,5,0,1", "识别文本": "OK"}, "识别范围"),
            ("OCR", {"识别范围": "0,0,3,4"}, "识别文本"),
            ("OCR", {"识别范围": "0,0,3,4", "识别文本": "OK", "传输范围中心": True}, "参数传出"),
            ("变化", {"目标状态": "错误"}, "目标状态"),
            ("变化", {"最小位移px": -1}, "最小位移px"),
            ("变化", {"最小位移px": 201}, "最小位移px"),
            ("变化", {"目标状态": "出现", "识别范围": "0,0,5,5"}, "目标条件"),
            ("变化", {"基础条件": {"YOLO置信度": 99}}, "基础条件.YOLO置信度"),
            ("颜色", {"坐标": "10,20", "颜色": "#AAAAAZ"}, "颜色"),
            ("系统", {}, "操作类型"), ("系统", {"操作类型": "构建计时器"}, "计时时长"),
            ("鼠标", {"绑定目标窗口": True, "目标窗口": {"hwnd": False}}, "hwnd"),
            ("鼠标", {"绑定目标窗口": True, "目标窗口": {"hwnd": 1, "title": "XM_TEST_ONLY"}}, "占位窗口"),
            ("系统", {"操作类型": "结束进程", "结束程序": "XM_TEST_ONLY.exe"}, "占位进程"),
            ("图片", {"图片存储子文件夹": "图片_P001"}, "样例编号"),
            ("启停", {"启停控制": "热键控制", "启停热键": "键盘单键"}, "启停按键"),
        ]:
            with self.subTest(kind=kind, params=params):
                self.assertIn(expected, "\n".join(check(kind, params)[0]))

    def test_containers(self):
        for params, expected in [
            ({"成员": ["顺序"], "成员设置": [{}]}, "不支持此类型"),
            ({"成员": ["键盘"], "成员设置": [{"按键": 8}]}, "成员设置[1]"),
            ({"成员": ["键盘"], "成员设置": [None]}, "参数必须是对象"),
            ({"成员": ["延迟"], "成员设置": [{}], "成员显示": []}, "成员显示"),
            ({"成员": ["延迟"] * 2, "成员设置": [{}, {}], "成员ID": ["m", "m"]}, "成员ID"),
            ({"成员": ["延迟"] * 33, "成员设置": [{}] * 33}, "32"),
        ]:
            with self.subTest(params=params):
                self.assertIn(expected, "\n".join(check("顺序", params)[0]))

    def test_resource_checks(self):
        def image(path):
            return check("图片", {"识别范围": "0,0,10,10", "图片列表": [{"saved_path": path}]})

        self.assertIn("缺少资源", image("")[0][0])
        self.assertIn("文件不存在", image(str(Path(__file__).with_name("不存在的图片.png")))[0][0])
        with patch.object(Path, "lstat", side_effect=AssertionError("不应读取网络或相对路径")):
            for path in (r"\\server\share\x.png", "assets/icon.png"):
                errors, warnings = image(path)
                self.assertFalse(errors)
                self.assertIn("未核实", warnings[0])
        self.assertTrue(check("录制", {"录制数据名": "示例片段"})[0])
        self.assertTrue(check("图片", {"截图模式": "YOLO模型", "YOLO模型": "实际模型"})[1])

    def test_native_color_mode_and_template_position(self):
        image={"识别范围":"10,5,150,100","原图精确匹配":True,
               "图片列表":[{"saved_path":"assets/template.png","client_rect":[14,8,37,22]}]}
        self.assertFalse(check("图片",image)[0])
        self.assertTrue(check("图片",{**image,"原图精确匹配":1})[0])
        self.assertTrue(check("图片",{**image,"识别引擎":"YOLO模型","YOLO模型":"model"})[0])
        image["图片列表"][0]["client_rect"]=[5,5,0,2]
        self.assertIn("client_rect","".join(check("图片",image)[0]))

    def test_loop_parameters(self):
        graph = read(next((KB / "examples").glob("12-*.json")))["graph"]
        loop = next(e["params"]["循环设置"] for e in graph["edges"] if e["params"])
        for key, value in [("方式", []), ("方式", "有时"), ("值", 0), ("终止", {"启用": True})]:
            with self.subTest(key=key, value=value):
                prev = loop[key]
                loop[key] = value
                self.assertIn("循环设置", check_params(graph)[0][0])
                loop[key] = prev
