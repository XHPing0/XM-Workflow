import unittest

from xm_mcp.knowledge import scenario, catalog
from xm_mcp.parameters import check_parameters


def chain(*cards):
    """Data edges in reverse order to exercise dependency ordering."""
    nodes = [{"id": i, "type": name, "params": params} for i, (name, params) in enumerate(cards, 1)]
    edges = [{"from": {"node": i, "port": "参数"}, "to": {"node": i + 1, "port": "参数"}}
             for i in reversed(range(1, len(cards)))]
    return {"nodes": nodes, "edges": edges}


class ParametersTest(unittest.TestCase):
    def test_examples(self):
        for i in range(1, len(catalog()["scenarios"])+1):
            with self.subTest(i=i):
                self.assertEqual(check_parameters(scenario(str(i))["graph"]), ([], []))

    def test_member_source(self):
        graph = scenario("10")["graph"]
        source = graph["nodes"][1]["params"]["成员设置"][0]
        source.update(传输范围中心=False, 传输结果文本=True)
        self.assertIn("中心坐标", check_parameters(graph)[0][0])
        source.update(参数传出=False)
        self.assertIn("#1 参数", check_parameters(graph)[0][0])

    def test_member_time_input(self):
        target = {"延迟模式": "参数延迟", "使用传入参数": True}
        graph = chain(("OCR", {"参数传出": True, "传输结果文本": True}),
                      ("中转", {"数据处理方式": "文本前缀"}),
                      ("中转", {"数据处理方式": "时间转换"}),
                      ("顺序", {"成员": ["系统", "延迟"], "成员设置": [{}, target]}))
        graph["edges"][0]["to"]["port"] = "#2 参数"
        self.assertEqual(check_parameters(graph), ([], []))
        graph["nodes"][2]["params"]["数据处理方式"] = "文本后缀"
        error = check_parameters(graph)[0][0]
        self.assertIn("#2 参数", error)
        self.assertIn("时间转换", error)

    def test_rectangle_count_and_mixed_resize(self):
        image = {"参数传出": True, "传出识别范围": True, "传出结果图片范围": True}
        relay = {"数据处理方式": "坐标偏移"}
        graph = chain(("图片", image), ("中转", relay), ("OCR", {"使用传入参数": True}))
        self.assertIn("2 个", check_parameters(graph)[0][0])
        image.update(传出结果图片范围=False, 传出结果图片中心位置=True)
        self.assertEqual(check_parameters(graph), ([], []))
        relay.update(数据处理方式="范围重塑", 范围重塑方式="宽度增加")
        self.assertIn("宽高", check_parameters(graph)[0][0])

    def test_ocr_replaces_incoming_fields(self):
        graph = chain(("图片", {"参数传出": True, "传出识别范围": True}),
                      ("OCR", {"使用传入参数": True, "参数传出": True, "传输结果文本": True}),
                      ("中转", {"数据处理方式": "算式计算"}),
                      ("键盘", {"使用传入参数": True, "按键类型": "输入文本"}))
        self.assertEqual(check_parameters(graph), ([], []))
        graph["nodes"][1]["params"].update(传输结果文本=False, 传输范围中心=True)
        self.assertIn("算式计算", check_parameters(graph)[0][0])

    def test_missing_relay_input_and_fallback(self):
        graph = chain(("中转", {"数据处理方式": "坐标偏移"}), ("鼠标", {"使用传入参数": True}))
        self.assertIn("缺少上游", check_parameters(graph)[0][0])
        graph = chain(("OCR", {"参数传出": True, "传输结果文本": True}),
                      ("鼠标", {"使用传入参数": True, "移动坐标": "100,200"}))
        errors, warnings = check_parameters(graph)
        self.assertFalse(errors)
        self.assertIn("手填坐标", warnings[0])


if __name__ == "__main__":
    unittest.main()
