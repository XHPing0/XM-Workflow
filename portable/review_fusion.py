"""Compare exact full-window RGB values. The viewer blends only in the browser."""
from pathlib import Path
import json
import os
import sys
from urllib.parse import quote

import numpy as np
from PIL import Image


PAGES = (
    ("01-Editor", "编排", "顶栏按补充稿保留第三个入口。缩略图取自 01 的示例素材，识别范围显示实际坐标。"
     "图上三条路径对应四条原生连线，按住 Alt 可检查参数连线。"),
    ("23-Run-navigation", "运行中心", "测试用例固定在 12.400 秒，识别得分 96.8%。"
     "画面取自 15 的游戏区域，带有鼠标指针，缩略轨重复使用同一帧。"
     "识别框、时间轴、事件和控件由程序绘制。没有采集真实游戏。"),
    ("24-Toolbox", "工具箱", "六张插图为独立资源。未绑定窗口，底栏显示实际状态。"
     "搜索、分类和工具入口使用应用自身的控件。"),
)


def compare(atlas, output):
    records = []
    for index, (slug, title, note) in enumerate(PAGES):
        reference, actual = atlas / (slug + ".png"), output / (slug + ".png")
        with Image.open(reference) as a, Image.open(actual) as b:
            if a.size != (1672, 941) or b.size != a.size:
                raise ValueError(f"{slug} 需要同尺寸的 1672 × 941 原图和运行截图")
            different = np.any(np.asarray(a.convert("RGB")) != np.asarray(b.convert("RGB")), axis=2)
            pixels = int(np.count_nonzero(different))
        records.append(dict(reference=quote(Path(os.path.relpath(reference, output)).as_posix()),
                            actual=actual.name, small=f"small-{index}.png", label=title,
                            number=slug[:2], note=note, changed=pixels, equal=pixels == 0))
        print(f"{slug}: {pixels} differing pixels")
    data = json.dumps(records, ensure_ascii=False, indent=2)
    (output / "comparison.json").write_text(data, encoding="utf-8")
    (output / "index.html").write_text(HTML.replace("/*data*/", data), encoding="utf-8")


HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>XM · 首批界面对照</title>
<style>
*{box-sizing:border-box}body{font:15px/1.6 "Microsoft YaHei UI",sans-serif;margin:0;background:#f3f5fa;color:#171c2e}
main{max-width:1750px;padding:22px 3vw 36px;margin:auto}
header,section,nav,.line{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
header,.line{justify-content:space-between}header{margin-bottom:16px}h1{font-size:22px;margin:0}
small,footer,p{color:#59647c}small{font-size:14px}p{margin:8px 0 6px}
nav{gap:3px;background:#e6eaf3;border-radius:13px;padding:4px}
button,a{cursor:pointer;font:inherit;color:inherit;border:0;background:transparent;padding:5px 14px;border-radius:10px;text-decoration:none}
button:hover,a:hover{background:#dbe0f9}button.selected{background:#fff;box-shadow:0 2px 4px #272c4b13;color:#2635ab}
#pages button.selected{background:#4558ee;color:white}#images{margin:14px 0;border-radius:12px;overflow:auto;
box-shadow:0 2px 12px #27346110;border:1px solid #dce0ec;background:white;max-height:75vh}
#stack{position:relative;isolation:isolate}img{display:block;width:100%}#over{position:absolute;inset:0}
input{accent-color:#4558ee}#zoom{margin-left:auto}#metrics{font-variant-numeric:tabular-nums;color:#8a4421}
a{color:#4050ba;padding:2px 8px}footer{font-size:13px}#range{width:154px;vertical-align:middle}
@media(max-width:800px){main{padding:15px}button{padding:5px 9px}}
</style></head><body><main>
<header><h1>XM　界面对照　<small>第一、二阶段 · 本地预览</small></h1><nav id="pages"></nav></header>
<section><nav id="modes"></nav><label id="amount">截图占比 <input type="range" min="0" max="100" value="50" id="range">
<output id="ratio">50%</output></label><button id="zoom">查看原始尺寸</button></section>
<div id="images"><div id="stack"><img id="base" alt="对照底图"><img id="over" alt="运行截图"></div></div>
<div class="line"><strong id="metrics"></strong><div><a id="source" target="_blank">设计原图 ↗</a>
<a id="screen" target="_blank">运行截图 ↗</a><a href="empty.png" target="_blank">初次打开 ↗</a></div></div>
<p id="note"></p><footer>Windows · Qt 离屏软件渲染 · 100% · 比较整个客户区内的 RGB，包括顶栏和示例内容。
任一通道不同即计入。差异图按通道取绝对差，相同处为黑色。小窗口截图只供查看布局。按左右方向键换页。</footer>
</main><script>
const data=/*data*/;
const el=id=>document.getElementById(id);
let page=0, view=0, nativeSize=false;
function group(id,names,click) {
 names.forEach((text,i)=>{const b=document.createElement("button");b.textContent=text;b.onclick=()=>{click(i);render()};el(id).append(b)})
}
group("pages",data.map(r=>r.number+"  "+r.label),i=>page=i);
group("modes",["运行截图","设计原图","叠图","差异图","1280 × 720"],i=>view=i);
function select(id,active){[...el(id).children].forEach((b,i)=>b.className=i===active?"selected":"")}
function render(){
 let r=data[page];select("pages",page);select("modes",view);
 el("base").src=view===4?r.small:view===0?r.actual:r.reference;
 el("over").src=r.actual;el("over").style.display=(view===2||view===3)?"block":"none";
 el("over").style.mixBlendMode=view===3?"difference":"normal";
 el("over").style.opacity=view===2?el("range").value/100:1;
 el("amount").hidden=view!==2;el("ratio").value=el("range").value+"%";
 el("stack").style.width=nativeSize?(view===4?"1280px":"1672px"):"100%";
 el("zoom").textContent=nativeSize?"适应窗口":"查看原始尺寸";
 el("metrics").textContent=view===4?"1280 × 720 · 布局检查":(r.equal?"逐像素一致":"存在差异")+"　"+r.changed.toLocaleString()+" / "+(1672*941).toLocaleString()+" 像素不同";
 el("note").textContent=r.note;el("source").href=r.reference;el("screen").href=r.actual;
}
el("range").oninput=render;el("zoom").onclick=()=>{nativeSize=!nativeSize;render()};
window.onkeydown=e=>{if(e.target.tagName==="INPUT")return;if(e.key==="ArrowRight"||e.key==="ArrowLeft"){
 page=(page+(e.key==="ArrowRight"?1:2))%3;render()}};
render();
</script></body></html>"""


if __name__ == "__main__":
    compare(*(Path(p).resolve() for p in sys.argv[1:]))
