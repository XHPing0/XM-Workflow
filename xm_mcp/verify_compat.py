"""Compare actual stdio tool schemas with the pinned local Git baseline. No external operations."""
import asyncio
from copy import deepcopy
import json
from io import BytesIO
from pathlib import Path
import os
import subprocess
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from xm_mcp.test_stdio import session,example
from xm_mcp.toolset import VERSION,TOOL_NAMES

BASELINE = "b472bfdf4126296b2ac4175a2b4aa947ba28d289"
PRE_PIXELS = "d3f7698fc8da64343b37e3667f77672394d21634"
PRE_INLINE = "c0cf5ec9fb09242157cf38a1fb72cb460eb75f15"
PRE_FUSION = "b323eb9b8012f71e874e347f77ba81e78bf582f1"
PRE_INTEGRATION = "ed6aa45a2ce40d01c87d462553b9513341abc1ed"


def connect(tree,library):
    code = ("import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]);"
            "from xm_mcp import workflow,server;"
            "workflow.library=lambda:Path(sys.argv[2]);server.server.run()")
    return session(["-c",code,str(tree),str(library)])


async def call(client,tool,**args):
    result = await client.call_tool(tool,args)
    if result.isError:
        raise RuntimeError(tool+" "+str(result.content)[:750])
    return result.structuredContent


async def schemas(client):
    return {t.name:t.inputSchema for t in (await client.list_tools()).tools}


def verify_fields(old,new):
    assert old.keys()<=new.keys(),old.keys()-new.keys()
    count = 0
    for tool,schema in old.items():
        after = new[tool]
        common = schema.get("$defs",{}).keys()&after.get("$defs",{}).keys()
        for name in ("",*sorted(common)):
            a,b = (schema["$defs"][name],after["$defs"][name]) if name else (schema,after)
            missing = a.get("properties",{}).keys()-b.get("properties",{}).keys()
            required = set(b.get("required",()))-set(a.get("required",()))
            assert not (required or missing),(tool,name,required,missing)
            count += 1
    return count


def unpack(snapshot, revision):
    data = subprocess.check_output(["git","archive","--format=zip",revision,"xm_mcp","XM源码","XM卡片知识库"],cwd=ROOT)
    with ZipFile(BytesIO(data)) as archive:
        for member in archive.infolist():
            if not (snapshot/member.filename).resolve().is_relative_to(snapshot):
                raise ValueError("Unexpected archive path")
        archive.extractall(snapshot)


async def check_live_versions(recent, runtime, expected):
    """Old client runs a harmless delay. The new client observes the very same session."""
    from xm_mcp.test_live import window

    if not Path(runtime).is_file():
        raise FileNotFoundError(runtime)
    with patch.dict(os.environ, {"XM_TEST_RUNTIME": runtime, "XM_TEST_SOURCE":"0"}), window() as (folder, root):
        async with connect(recent, root) as previous, connect(ROOT, root) as current:
            for client in (previous, current):
                status = await call(client, "xm_editor_status")
                assert status["version"] == expected and not status["active"], status["version"]
                assert not status["external_actions"] and not status["vision"]["enabled"]
            request = example()
            name = request["name"]
            created = await call(previous, "xm_create_workflow", **request)
            source = Path(created["file"])
            assert source.resolve().is_relative_to(root)
            original = source.read_bytes()
            await call(previous, "xm_open_workflow", name=name)
            result = await call(previous, "xm_run_workflow", name=name, revision=created["revision"],
                                breakpoints=[2], wait_ms=1000)
            sid = result["session_id"]
            assert sid and result["debug"]["waiting"] == ["2"]
            active = await call(current, "xm_run_status", name=name)
            assert active["session_id"] == sid and active["active"]
            if expected != "2.14.0":
                view = await call(current, "xm_run_overview", session_id=sid)
                assert view["revision"] == created["revision"] and view["debug"]["waiting"] == ["2"]
            else:
                denied = await current.call_tool("xm_run_overview", {"session_id":sid})
                assert denied.isError and denied.structuredContent["code"] == "UNSUPPORTED_VERSION"
                assert not denied.structuredContent["retryable"] and "便携版" in denied.structuredContent["next_action"]
            # A query from a different client cannot release the breakpoint.
            frozen = await call(previous, "xm_run_status", name=name)
            assert frozen["debug"]["waiting"] == ["2"]
            stopped = await call(previous, "xm_stop_workflow", name=name, session_id=sid)
            assert stopped["stop_requested"]
            for _ in range(80):
                state = await call(current, "xm_run_status", name=name)
                if not state["active"]:
                    break
                await asyncio.sleep(.025)
            assert state["state"] == "STOPPED" and state["session_id"] == sid
            assert source.read_bytes() == original and not (folder/"unexpected_input").exists()
            print("editor", expected, "old and current MCP create/open/pause/read/stop OK",
                  "overview" if expected != "2.14.0" else "version mismatch reported", flush=True)


async def verify(folder):
    snapshot = folder/"旧版源码"
    library = folder/"临时工作流"
    library.mkdir()
    unpack(snapshot, BASELINE)
    recent = folder/"整合前"
    unpack(recent, PRE_INTEGRATION)
    prior=folder/"融合前"
    unpack(prior,PRE_FUSION)
    fused=folder/"属性改版前"
    unpack(fused,PRE_INLINE)
    inline=folder/"视觉工作台前"
    unpack(inline,PRE_PIXELS)
    async with connect(inline,library) as last:
        pre_pixels=await schemas(last)
    async with connect(fused,library) as last:
        pre_inline=await schemas(last)
    async with connect(prior,library) as last:
        pre_fusion=await schemas(last)
        assert len(pre_fusion)==62
    async with connect(recent, library) as last:
        pre_integration = await schemas(last)
        assert len(pre_integration) == 61
    request = example()
    name = request["name"]
    async with connect(snapshot,library) as old:
        previous = await schemas(old)
        original = await call(old,"xm_create_workflow",**request)
        original_path = Path(original["file"])
        assert original_path.resolve().is_relative_to(library)
        raw = original_path.read_bytes()
        before = await call(old,"xm_read_workflow",name=name)
        print("baseline",BASELINE,len(previous),len(raw),flush=True)
    variants = {}
    for mode in ("出现","目标出现","方向侦测"):
        title = "旧侦测"+mode
        graph = deepcopy(before["graph"])
        graph.update(nodes=graph["nodes"][:2],edges=graph["edges"][:1],
                     extension={"preserve":True})
        for node in graph["nodes"]:
            node["workflow"] = title
        params = {"侦测模式":"变化侦测","侦测类型":"颜色","识别范围":"90,60","目标条件":{"色值":"#FF0000"},
                  "目标状态":mode,"确认帧数":1,"超时模式":"限时","超时秒数":1}
        if mode=="方向侦测":
            params.pop("目标状态")
            params.update(侦测模式=mode,识别范围="10,20,200,100",判定方向="向右",最小位移px=0)
        graph["nodes"][1].update(type="变化",annotation="旧批注",params=params)
        variants[title] = graph
    # Retain the old template parameter edge, member IDs and legacy recording action port.
    picture, group = "旧图片传参", "旧组合和录制"
    for prefix,title in (("03",picture),("10",group)):
        path = next((snapshot/"XM卡片知识库"/"examples").glob(prefix+"-*.json"))
        graph = json.loads(path.read_text(encoding="utf-8"))["graph"]
        graph["extension"] = {"preserve":True,"old":prefix}
        graph["nodes"][1]["annotation"] = "旧批注"
        if title==picture:
            graph["nodes"][1]["params"]["图片列表"][0]["saved_path"] = str(library/title/"确认.png")
        else:
            graph["nodes"].append(dict(id=4,type="录制",card_id="C004",x=1140,y=0,
                                       params={"录制数据名":"旧片段"},annotation="旧录制"))
            graph["edges"].append({"from":dict(node=3,port="出口"),"to":dict(node=4,port="入口"),"params":{}})
        for node in graph["nodes"]:
            node["workflow"] = title
        variants[title] = graph
    # The old GUI could write both spellings, even when old MCP would reject one of them.
    encoder = """import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from xm_mcp.workflow import MainWindow
from mainapp.zujian.draft_jslz import encode_jslz
from PySide6.QtGui import QImage
for name,graph in json.load(sys.stdin).items():
    output=Path(sys.argv[2])/name
    output.mkdir()
    if graph["nodes"][1]["type"]=="图片":
        image=QImage(18,14,QImage.Format_RGB32)
        image.fill(0xff2345be)
        assert image.save(str(output/"确认.png"))
    if graph["nodes"][-1]["type"]=="录制":
        folder=output/"录制存储"
        folder.mkdir()
        (folder/"旧片段.jslz").write_bytes(encode_jslz({"title":"旧片段"},{"scope":"离线测试"},[]))
    (output/(name+'.af')).write_bytes(MainWindow.encode_workflow(graph,encrypt=True))
"""
    subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",encoder,str(snapshot),str(library)],
                   input=json.dumps(variants).encode("ascii"),check=True,timeout=45)
    async with connect(ROOT,library) as current:
        updated = await schemas(current)
        assert len(previous)==43 and set(updated)==TOOL_NAMES
        # v3.3 adds one optional flag. Removing it must reproduce v3.2.1 exactly.
        legacy=deepcopy(updated)
        start=legacy["xm_recording_start"]
        assert "lossless" not in start["required"]
        flag=start["properties"].pop("lossless")
        assert flag["type"]=="boolean" and flag["default"] is False
        assert legacy==pre_pixels,"unexpected change to v3.2.1 inputs"
        print("v3.2.1 ->",VERSION,"all 62 input schemas compatible, optional lossless=False",flush=True)
        # v3.2 adds only an optional capture_default inside settings, never a required input.
        additions=0
        for tool in legacy.values():
            for key,spec in tool.get("$defs",{}).items():
                if key in ("Settings","RuntimeSettings") and "capture_default" in spec["properties"]:
                    assert "capture_default" not in spec.get("required",())
                    spec["properties"].pop("capture_default")
                    additions+=1
        assert additions and legacy==pre_fusion==pre_inline,"unexpected change to existing MCP inputs"
        print("v3.0/v3.1 ->",VERSION,"all 62 input schemas compatible, optional capture_default",additions,flush=True)
        schemas_checked = verify_fields(previous,updated)
        old_count = verify_fields(pre_integration, updated)
        assert all(legacy[name] == schema for name, schema in pre_integration.items())
        print("current", VERSION, len(updated), "schemas compared", schemas_checked,
              "v2.14 compatible", len(pre_integration), "definitions", old_count, flush=True)
        loaded = await call(current,"xm_read_workflow",name=name)
        assert loaded["graph"]==before["graph"] and loaded["revision"]==before["revision"]
        assert (await call(current,"xm_debug_workflow",name=name,revision=loaded["revision"]))["passed"]
        patch = {"update_nodes":[{"id":2,"params":{"时长":246}}]}
        draft = await call(current,"xm_update_workflow",name=name,revision=loaded["revision"],patch=patch)
        assert not draft["saved"] and draft["graph"]["nodes"][1]["params"]["时长"]==246
        assert original_path.read_bytes()==raw
        copy = original_path.parent.with_name(name+"副本")
        copy.mkdir()
        # The editor uses the file's stem as its workflow name.
        clone = copy/(copy.name+original_path.suffix)
        clone.write_bytes(raw)
        duplicate = await call(current,"xm_read_workflow",name=copy.name)
        saved = await call(current,"xm_update_workflow",name=copy.name,revision=duplicate["revision"],
                           patch=patch,apply=True)
        reread = await call(current,"xm_read_workflow",name=copy.name)
        assert saved["verified"] and reread["revision"]==saved["revision"]
        assert reread["graph"]["nodes"][1]["params"]["时长"]==246
        assert original_path.read_bytes()==raw
        resources = [library/picture/"确认.png",library/group/"录制存储"/"旧片段.jslz"]
        originals = {path:path.read_bytes() for path in resources}
        from mainapp.zujian.draft_jslz import decode_jslz
        from mainapp.script_engine.services.recording import _resolve_jslz_path
        for title,graph in variants.items():
            src = library/title/(title+".af")
            old_bytes = src.read_bytes()
            report = await call(current,"xm_read_workflow",name=title)
            assert report["analysis"]["valid"],report["analysis"]
            if title==picture:
                samples = {"2":[dict(matched=True,point=[214,132])]}
                expected = ["鼠标"]
            elif title==group:
                samples = {"2#1":[dict(text="就绪")],"2#2":[dict(matched=True)]}
                expected = ["鼠标","录制"]
            else:
                samples = {"2":[dict(point=[100,80],frame_id=1),dict(point=[112,80],frame_id=2)]
                           if title.endswith("方向侦测") else [dict(matched=True)]}
                expected = []
            test = await call(current,"xm_debug_workflow",name=title,revision=report["revision"],
                              mode="simulate",samples=samples)
            assert test["passed"] and test["simulated"] and not test["executed"],test
            result = test["attempts"][-1]["report"]
            assert result["actions"]==expected and not result["external_actions_executed"],result["actions"]
            saved = library/(title+"副本")
            shutil.copytree(src.parent,saved)
            (saved/src.name).rename(saved/(saved.name+".af"))
            copied = await call(current,"xm_read_workflow",name=saved.name)
            await call(current,"xm_update_workflow",name=saved.name,revision=copied["revision"],apply=True,
                       patch={"update_nodes":[dict(id=2,display_name="调试副本")]})
            updated = (await call(current,"xm_read_workflow",name=saved.name))["graph"]
            assert updated["nodes"][1]["params"]==graph["nodes"][1]["params"]
            assert updated["nodes"][1]["annotation"]=="旧批注" and updated["extension"]==graph["extension"]
            assert updated["edges"]==report["graph"]["edges"]
            if title==group:
                params = updated["nodes"][-1]["params"]
                assert params==graph["nodes"][-1]["params"]
                path = Path(_resolve_jslz_path(str(saved),saved.name,params,params["录制数据名"]))
                assert path==saved/"录制存储"/"旧片段.jslz" and path.read_bytes()==originals[resources[1]]
                assert decode_jslz(path.read_bytes())==dict(meta={"title":"旧片段"},config={"scope":"离线测试"},events=[])
            if title==picture:
                assert (saved/"确认.png").read_bytes()==originals[resources[0]]
            assert old_bytes==src.read_bytes()
        assert all(path.read_bytes()==data for path,data in originals.items())
        print(len(variants)+1,"old .af files read, simulate, preview, save copies and reload OK. Originals and assets unchanged.")
    for variable, expected in (("XM_TEST_RUNTIME", VERSION), ("XM_PREVIOUS_RUNTIME", "2.14.0"),
                               ("XM_PRE_FUSION_RUNTIME","3.0.0"),("XM_PRE_INLINE_RUNTIME","3.1.0"),
                               ("XM_PRE_PIXELS_RUNTIME","3.2.1")):
        if os.environ.get(variable):
            await check_live_versions(recent, os.environ[variable], expected)
            if expected != "2.14.0":
                await check_live_versions(prior,os.environ[variable],expected)
                await check_live_versions(fused,os.environ[variable],expected)
                await check_live_versions(inline,os.environ[variable],expected)


if __name__=="__main__":
    with TemporaryDirectory(prefix="xm-compat-") as scratch:
        asyncio.run(verify(Path(scratch).resolve()))
