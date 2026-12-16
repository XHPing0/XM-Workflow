"""Run separately: exercise XM's disk scanner, loader and offscreen graph on synthetic data."""
from contextlib import chdir
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "XM卡片知识库/tools")]
import probe


def verify(tmp):
    app, ui, _ = probe.isolate(tmp)
    from PySide6.QtGui import QImage
    from xm_mcp.knowledge import scenario, card, catalog
    from xm_mcp.workflow import Graph, compile_workflow, prepare, publish, library
    from check_snippets import context

    assert library().is_relative_to(tmp)

    class TestLibrary:
        # Use XM's actual methods without starting the window or any drivers.
        _workflow_root_dir = ui.MainWindow._workflow_root_dir
        default_workflow_dir = ui.MainWindow.default_workflow_dir
        _script_dir = ui.MainWindow._script_dir
        _disk_script_names = ui.MainWindow._disk_script_names
        _load_workflow_from_disk_if_needed = ui.MainWindow._load_workflow_from_disk_if_needed
        decode_workflow = staticmethod(ui.MainWindow.decode_workflow)
        _remember_script_signature = ui.MainWindow._remember_script_signature
        _script_file_signature = staticmethod(ui.MainWindow._script_file_signature)
        scripts = {}
        script_on_disk, script_dirty, _script_signatures = set(), set(), {}

    store = TestLibrary()
    for i in range(1, len(catalog()["scenarios"])+1):
        sample = scenario(str(i))
        name, raw = sample["title"], sample["graph"]
        if i == 3:
            # An existing local test fixture replaces the KB's nonexistent template.
            image = QImage(8, 8, QImage.Format_RGB32)
            image.fill(0xff00ff)
            fixture = tmp / "fixture.png"
            assert image.save(str(fixture))
            raw["nodes"][1]["params"]["图片列表"][0]["saved_path"] = str(fixture)
        graph, warnings = prepare(name, Graph.model_validate(raw))
        assert not warnings, warnings
        path = publish(name, graph)
        assert name in store._disk_script_names()
        store._load_workflow_from_disk_if_needed(name)
        assert name in store.scripts, f"工作流已发布但未能从磁盘重载 {name}"
        scene = ui.GraphScene()
        scene.active_workflow_name = name
        scene.deserialize(store.scripts[name])
        scene.retarget_workflow(name)
        saved = scene.serialize(workflow_name=name)
        assert ui.MainWindow._snapshot_matches_af(saved, str(path)), (name, saved, graph)
        assert not compile_workflow(saved, name, "").warnings
        print(f"{i:02d} {name}  {len(scene.nodes)} 节点  {len(scene.edges)} 条连线")
    for kind in catalog()["cards"]:
        bad = card(kind)["examples"]["invalid"]["params"]
        raw, _ = context(kind, bad, True)
        try:
            prepare("反例", Graph.model_validate(raw))
        except ValueError:
            continue
        raise AssertionError(f"未识别反例 {kind}")
    print(len(catalog()["cards"]),"个反例均已拦截")
    assert app.platformName() == "offscreen"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="xm-mcp-check-") as folder, chdir(folder):
        verify(Path(folder).resolve())
