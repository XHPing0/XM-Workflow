"""Compare every atlas reference at its native size. No resampling or pixel tolerance."""
from pathlib import Path
import json
import os
import sys
from urllib.parse import quote

import numpy as np
from PIL import Image


PAGES = (
    ("01-Editor", "主编辑器", "识别卡传递中心坐标时，三条可见路径对应四条原生连线。按住 Alt 可分别检查。"),
    ("02-Nodes", "卡片详情", "独立展开所选卡片和直接相连的上下游。识别分数为测试样例，展开不会改写节点坐标。"),
    ("03-Library", "工作流库", "示例工作流从临时库读取。列表、时间、分组与缩略图取决于实际数据。"),
    ("04-Properties", "卡片属性", "在真实画布旁编辑鼠标卡。取消保留原参数，应用后可撤销和重做。"),
    ("05-Recognition", "识别测试", "示例帧用于离线识别测试。图片、颜色和 OCR 共用预览，框选保留原始比例。"),
    ("06-Window", "窗口绑定", "使用隔离窗口样例检查缩放和客户区框选。绑定窗口不会自动授予 MCP 读取权限。"),
    ("07-Scenes", "多场景识别", "按当前项目展示候选与优先级。重排保留分支标识和连线。"),
    ("08-Subflows", "子工作流", "映射、超时和版本锁使用本地子工作流，重试设置按外部操作限制校验。"),
    ("09-Run-center", "运行中心 · 收起", "与 23 是同一个页面。导航收起后，把空间留给回看画面、时间轴和执行信息。"),
    ("10-Debug", "实时调试", "隔离测试运行到断点。显示引擎给出的暂停状态和可用命令，未发送游戏输入。"),
    ("11-Performance", "运行性能", "以合成事件检查 600 条样本。此处的帧率和节点耗时仅用于验证统计和导出。"),
    ("12-Triggers", "全局触发器", "基于测试工作流的触发规则，保留条件、优先级和恢复配置。"),
    ("13-Watchdog", "运行监护", "显示测试工作流的监护参数，编辑时会核对阈值与恢复目标。"),
    ("14-Incidents", "异常记录", "按会话和事件查阅临时异常与关联画面。无证据或版本不符时会限制跳转。"),
    ("15-Demo", "示范与讲解", "使用本地样例片段、字幕和标记。游标根据真实时间戳定位，示例内容与设计稿有差异。"),
    ("16-History", "历史回放", "读取隔离历史库的片段。查看、导出和授权相互独立，播放器不会向游戏发送输入。"),
    ("17-Actions", "键鼠录制", "演示合并点击和等待的编辑。测试通过原生 JSLZ 文件往返，没有监听或回放真实键鼠。"),
    ("18-Routes", "寻路地图", "背景取自示例图的一段无控件地图。道路、障碍和目标点由地图编辑器实际绘制，保存为 PFZ 与 BMP。"),
    ("19-YOLO", "YOLO 标注", "使用临时样本库验证标注与类别保存。缩略图重复使用样本帧，未启动训练。"),
    ("20-Floating", "悬浮运行管理", "离屏环境把独立悬浮窗的 Qt 截图放在示例画面上。等待热键的任务可以停止等待，避免重复启动。"),
    ("21-Package", "打包为 EXE", "目录结构按实际构建器显示。播放器使用制作分辨率和缩放。编译环境为测试替身，未扣点或构建用户脚本。"),
    ("22-Settings", "MCP 权限", "本机通道空闲时显示已就绪。观察、外部操作与绑定窗口录制各自授权，查看历史需另行授权。"),
    ("23-Run-navigation", "运行中心 · 展开", "与 09 共用会话和时间轴。样例固定在 12.400 秒，缩略轨复用同一帧。暂停回看不暂停执行。"),
    ("24-Toolbox", "工具箱", "六张工具插图采用独立资源。搜索、分类、工具入口和底栏状态由程序提供。"),
)
SUPPLEMENT = {
    "empty":"首次打开","Delay-inspector":"延迟卡属性","Delay-detail":"无连线详情","Card-collection":"18 类卡片",
    "YOLO-Dataset":"YOLO 数据集","YOLO-Training":"YOLO 训练步骤","Recording-settings":"画面录制选项",
    "Settings-general":"常规设置","Settings-appearance":"外观","Settings-shortcuts":"快捷键",
    "Settings-window":"窗口与采集","Settings-recording":"录制与回放","Settings-about":"关于",
}


def compare(atlas, output):
    records = []
    for slug, title, note in PAGES:
        reference, actual = atlas / (slug + ".png"), output / (slug + ".png")
        small = {1:"small-0",23:"small-1",24:"small-2"}.get(int(slug[:2]),slug+"-small")+".png"
        with Image.open(output/small) as compact:
            if compact.size!=(1280,720):
                raise ValueError(f"{slug} 小窗口截图尺寸错误")
        with Image.open(reference) as a, Image.open(actual) as b:
            if a.size != (1672, 941) or b.size != a.size:
                raise ValueError(f"{slug} 需要同尺寸的 1672 × 941 原图和运行截图")
            different = np.any(np.asarray(a.convert("RGB")) != np.asarray(b.convert("RGB")), axis=2)
            pixels = int(np.count_nonzero(different))
        records.append(dict(reference=quote(Path(os.path.relpath(reference, output)).as_posix()),
                            actual=actual.name, small=small, label=title, number=slug[:2],
                            note=note, changed=pixels, equal=pixels == 0))
        print(f"{slug}: {pixels} differing pixels")
    extra=[(name+".png",title) for name,title in SUPPLEMENT.items() if (output/(name+".png")).is_file()]
    extra+=[("forms/"+file.name,"参数 · "+file.stem[5:]) for file in sorted((output/"forms").glob("Card-*.png"))]
    data=json.dumps(records,ensure_ascii=False,indent=2)
    (output/"comparison.json").write_text(data,encoding="utf-8")
    (output/"index.html").write_text(HTML.replace("/*data*/",data).replace("/*more*/",json.dumps(extra,ensure_ascii=False)),
                                     encoding="utf-8")


HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>XM v3.1.0 · 24 屏界面对照</title>
<style>
*{box-sizing:border-box}body{margin:0;font:14px/1.6 "Microsoft YaHei UI","Microsoft YaHei",sans-serif;background:#f6f7fb;color:#191d29}
button,input,select{font:inherit;color:inherit}button,a{cursor:pointer;background:none;color:inherit;text-decoration:none;border:0;border-radius:9px;padding:6px 11px}
button:hover,a:hover{background:#e3e7fb;color:#3345cf}button:focus-visible,a:focus-visible,select:focus-visible{outline:2px solid #5063ff}
aside{position:fixed;inset:0 auto 0 0;width:223px;background:white;border-right:1px solid #e1e5ef;overflow:auto;padding:12px 13px 24px;scrollbar-width:thin}
.logo{font-size:26px;letter-spacing:-2px;font-family:Arial;font-weight:900;margin-left:12px}.version{margin-left:16px;font-size:13px;color:#6c7389;letter-spacing:0}
h2{font-size:12px;color:#69738c;margin:14px 10px 7px;font-weight:500}
#pages button{display:flex;width:100%;padding:6px 10px;align-items:center;text-align:left;gap:10px;font-size:14px}
#pages b{color:#8a93a7;font-size:12px;font-variant-numeric:tabular-nums;font-weight:400}
#pages button.selected{background:#e8ebff;color:#3345e8;font-weight:600}
#pages button.selected b{color:#3950f3}
main{margin-left:223px;padding:19px 26px 32px;max-width:1950px}
header,section,.tools,.line,#modes{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
header,.line{justify-content:space-between}header{margin-bottom:14px}h1{font-size:21px;margin:0;font-weight:650}
#number{font-size:17px;color:#69738d;font-weight:400;margin-right:12px}
small,footer,p{color:#59647c}small{font-size:14px}p{margin:5px 0 12px;font-size:15px}
#modes{gap:2px;background:#e8ebf3;border-radius:12px;padding:3px}#modes button.selected{background:#fff;box-shadow:0 2px 4px #272c4b12;color:#2b3bc2}
#images{margin:14px 0;border-radius:13px;overflow:auto;box-shadow:0 3px 13px #2734610d;border:1px solid #dfe4ed;background:white;max-height:calc(100vh - 220px)}
#stack{position:relative;isolation:isolate}img{display:block;width:100%}#over{position:absolute;inset:0}
#cut{position:absolute;inset:0 auto 0 50%;border-left:2px solid #5869ff;pointer-events:none}
#cut:after{content:"↔";display:block;position:absolute;top:48%;left:-16px;width:30px;height:30px;background:#5262fa;color:#fff;line-height:29px;font-size:19px;text-align:center;border-radius:100%}
input{accent-color:#4558ee}#zoom{margin-left:auto}#metrics{font-variant-numeric:tabular-nums;color:#46516a;font-weight:500}
a{color:#3e4ed3;padding:3px 7px}footer{font-size:13px;line-height:1.8}
#range{width:144px;vertical-align:middle}#more{padding:6px 9px;border:1px solid #d9deea;border-radius:9px;background:#fff;max-width:196px}
#prev,#next{font-size:19px;border:1px solid #dde2eb;background:white;width:36px;height:36px;line-height:22px}
#prev:hover,#next:hover{background:#e3e7fb}
@media(max-width:940px){aside{position:static;width:auto;padding:6px 13px 9px;border-bottom:1px solid #dfe3ec}
.logo,#pages h2{display:none}#pages{display:flex;overflow:auto}#pages button{white-space:nowrap;padding:6px 13px}
main{margin:0;padding:15px}button{padding:5px 9px}#images{max-height:74vh}}
</style></head><body>
<aside><div class="logo">XM<span class="version">v3.1.0　界面对照</span></div><nav id="pages" aria-label="切换界面"></nav></aside>
<main>
<header><h1><span id="number"></span><span id="title"></span></h1>
<div class="tools"><select id="more" aria-label="查看补充截图"><option value="">补充截图</option></select>
<button id="prev" aria-label="上一屏">‹</button><button id="next" aria-label="下一屏">›</button></div></header>
<section><nav id="modes" aria-label="查看方式"></nav>
<label id="amount">截图占比 <input type="range" min="0" max="100" value="50" id="range">
<output id="ratio">50%</output></label><button id="zoom">查看原始尺寸</button></section>
<div id="images"><div id="stack"><img id="base" alt="对照底图" draggable="false"><img id="over" alt="运行截图" draggable="false"><i id="cut" hidden></i></div></div>
<div class="line"><strong id="metrics"></strong><div><a id="source" target="_blank">设计原图 ↗</a>
<a id="screen" target="_blank">运行截图 ↗</a><a href="comparison.json" target="_blank">全部差异计数 ↗</a></div></div>
<p id="note"></p><footer>Windows · Qt 离屏渲染 · 100% 缩放。桌面版顶栏统一使用编排、运行中心与工具箱，保留原始设计图供核对。
样例来自临时工作流和测试画面。逐像素比较 1672 × 941 全屏 RGB，任一通道不同即计入。差异图按通道显示绝对差，相同处为黑色。
小窗口和补充截图只供查看布局。按方向键切换，分屏时可拖动图片上的分隔线。</footer>
</main><script>
const data=/*data*/, extras=/*more*/;
const el=id=>document.getElementById(id);
let page=0, view=0, nativeSize=false;
const sections={0:"编排与识别",8:"运行与调试",14:"录制与工具",22:"全局导航"};
function group(id,names,click) {
 names.forEach((text,i)=>{
  if(id==="pages"&&sections[i]){let h=document.createElement("h2");h.textContent=sections[i];el(id).append(h)}
  const b=document.createElement("button");
  if(id==="pages"){const num=document.createElement("b");num.textContent=data[i].number;b.append(num)}
  b.append(document.createTextNode(text)); b.onclick=()=>click(i);el(id).append(b)
 })
}
group("pages",data.map(r=>r.label),i=>go(i));
group("modes",["运行截图","设计原图","分屏","叠图","差异图","1280 × 720"],i=>{view=i;render()});
extras.forEach(([path,label])=>el("more").add(new Option(label,path)));
el("more").onchange=e=>{if(e.target.value){window.open(e.target.value,"_blank","noopener");e.target.value=""}};
function select(id,active){[...el(id).querySelectorAll("button")].forEach((b,i)=>{
 b.className=i===active?"selected":"";b.setAttribute("aria-pressed",String(i===active))
})}
function blend(){
 let t=el("range").value;
 el("ratio").value=t+"%"; el("over").style.opacity=view===3?t/100:1;
 el("over").style.clipPath=view===2?"inset(0 "+(100-t)+"% 0 0)":"none";el("cut").style.left=t+"%"
}
function render(){
 let r=data[page];select("pages",page);select("modes",view);
 el("title").textContent=r.label;el("number").textContent=r.number+" / 24";
 el("base").src=view===5?r.small:view===0?r.actual:r.reference;
 el("over").src=r.actual;el("over").style.display=view>=2&&view<=4?"block":"none";
 el("over").style.mixBlendMode=view===4?"difference":"normal";
 el("cut").hidden=view!==2;el("stack").style.cursor=view===2?"col-resize":"default";
 el("stack").style.touchAction=view===2?"none":"auto";el("amount").hidden=view!==2&&view!==3;blend();
 el("stack").style.width=nativeSize?(view===5?"1280px":"1672px"):"100%";
 el("zoom").textContent=nativeSize?"适应窗口":"查看原始尺寸";
 el("metrics").textContent=view===5?"1280 × 720 · 布局检查":(r.equal?"逐像素一致":"存在差异")+"　"+r.changed.toLocaleString()+" / "+(1672*941).toLocaleString()+" 像素不同";
 el("note").textContent=r.note;el("source").href=r.reference;el("screen").href=view===5?r.small:r.actual;
}
function go(i){
 page=(i+data.length)%data.length;render();
 const next="#"+data[page].number;
 if(location.hash!==next){
  try{history.replaceState(null,"",next)}catch{location.hash=next}
 }
 const b=el("pages").querySelector(".selected");b.scrollIntoView({block:"nearest",inline:"nearest"})
}
el("range").oninput=blend;el("zoom").onclick=()=>{nativeSize=!nativeSize;render()};
el("prev").onclick=()=>go(page-1);el("next").onclick=()=>go(page+1);
function drag(e){let b=el("stack").getBoundingClientRect();el("range").value=100*(e.clientX-b.x)/b.width;blend()}
el("stack").onpointerdown=e=>{if(view===2){e.currentTarget.setPointerCapture(e.pointerId);drag(e)}};
el("stack").onpointermove=e=>{if(view===2&&e.currentTarget.hasPointerCapture(e.pointerId))drag(e)};
window.onkeydown=e=>{if(["INPUT","SELECT"].includes(e.target.tagName))return;
 if(e.key==="ArrowRight"||e.key==="ArrowLeft"){e.preventDefault();go(page+(e.key==="ArrowRight"?1:-1))}};
function readHash(){let n=Number(location.hash.slice(1));go(Number.isInteger(n)&&n>=1&&n<=data.length?n-1:0)}
window.onhashchange=readHash;readHash();
</script></body></html>"""


if __name__ == "__main__":
    compare(*(Path(p).resolve() for p in sys.argv[1:]))
