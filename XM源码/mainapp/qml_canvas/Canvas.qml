import QtQuick 2.15
import QtQuick.Shapes 1.15

FocusScope {
    id: canvas
    property bool fusion: false
    property bool fusionDots: true
    focus: true
    clip: true
    property bool dark: !fusion && (canvasBridge.theme === "dark" || canvasBridge.theme === 1)
    property real zoom: Number(canvasBridge.zoom || 1)
    property real panX: Number(canvasBridge.panX || 0)
    property real panY: Number(canvasBridge.panY || 0)
    property real gridStep: Math.max(4, Number(canvasBridge.gridStep || 20))
    property bool selecting: false
    property real selectStartX: 0
    property real selectStartY: 0
    property real selectEndX: 0
    property real selectEndY: 0
    property bool panning: false
    property real panStartX: 0
    property real panStartY: 0
    property real sceneOffset: 100000
    // 全局统一呼吸时钟（卡片悬停 / 选中卡片邻居高亮等节奏共用）。
    // 注意：连线的悬停呼吸效果已清理，不再消费 breathClock。
    // 由下方动画按需驱动：没有任何卡片挂账呼吸时动画停转，渲染循环得以空闲。
    property real breathClock: 0

    function sceneX(viewX) { return (viewX - panX) / zoom }
    function sceneY(viewY) { return (viewY - panY) / zoom }
    function callKey(key, modifiers) { canvasBridge.keyAction(key, modifiers) }

    // 视口裁剪谓词：贝塞尔曲线位于其控制点的凸包内，四点包围盒是保守外接，
    // 与"可视场景矩形 + 边距"求交 → 只可能多画、不可能漏画。
    // 平移/拖拽时画布外的大多数边整条跳过，省掉每条边的路径光栅化。
    function edgeInView(e, vx0, vy0, vx1, vy1) {
        var x0 = e.startX, x1 = e.startX, y0 = e.startY, y1 = e.startY
        if (e.c1x < x0) x0 = e.c1x
        if (e.c1x > x1) x1 = e.c1x
        if (e.c2x < x0) x0 = e.c2x
        if (e.c2x > x1) x1 = e.c2x
        if (e.endX < x0) x0 = e.endX
        if (e.endX > x1) x1 = e.endX
        if (e.c1y < y0) y0 = e.c1y
        if (e.c1y > y1) y1 = e.c1y
        if (e.c2y < y0) y0 = e.c2y
        if (e.c2y > y1) y1 = e.c2y
        if (e.endY < y0) y0 = e.endY
        if (e.endY > y1) y1 = e.endY
        return x1 >= vx0 && x0 <= vx1 && y1 >= vy0 && y0 <= vy1
    }

    // 连线绘制公共函数：静态层（烘焙）/ 动态层（逐帧烘焙）共用。
    // ox/oy：场景原点在画布纹理中的屏幕像素偏移（静态层 = bakedPan + 边距 M，
    // 动态层 = 当前 pan），之后画布像素坐标 = ox + 场景坐标 * z。
    // panX/panY 只用于视口裁剪（两层都用当前 pan 做保守剔除，与纹理内容无关）。
    function paintEdges(target, ctx, es, ox, oy, z, panX, panY) {
        if (!es || es.length === 0) return
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        // 廉价模式：仅名义缩放 <80% 缩略态时生效（阈值由 bridge 按 SCALE_BASE 换算，
        // = 真实 zoom < SCALE_BASE*0.8，与卡片骨架同阈值）；画法与旧版单 Canvas 一致：
        // 屏幕恒 1.5px 细线（1.5/z 场景单位）+ 无中点圆点；曲线仍是贝塞尔、抗锯齿保留。
        var cheap = z < canvasBridge.lowDetailThreshold
        ctx.lineWidth = cheap ? 1.5 / z : canvas.fusion ? 3.1 : 3
        // 可视场景矩形（含边距）：屏幕 (0,0,canvas.width,canvas.height) 反投影到场景坐标。
        // 边距 8 屏幕像素 ≥ 线宽 3 + 中点圆点半径 4.5 + 抗锯齿光晕，
        // 保证边界处的边不会闪断。
        var m = 8 / z
        var vx0 = -panX / z - m
        var vy0 = -panY / z - m
        var vx1 = (canvas.width - panX) / z + m
        var vy1 = (canvas.height - panY) / z + m
        // 按颜色聚合，批量 stroke/fill：同色边并入同一路径的多个子路径一次绘制，
        // 绘制调用从 2N 降到 2×颜色数（子路径之间不产生 join，视觉与逐条一致）。
        var strokes = {}
        var dots = {}
        for (var i = 0; i < es.length; i++) {
            var e = es[i]
            if (!e.visible) continue
            if (!canvas.edgeInView(e, vx0, vy0, vx1, vy1)) continue
            var stroke = e.color + (e.memberLabel ? ":branch" : "")
            var segs = strokes[stroke]
            if (segs === undefined) { segs = []; strokes[stroke] = segs }
            segs.push(e)
            if (!cheap && !canvas.fusion) {
                var ds = dots[e.color]
                if (ds === undefined) { ds = []; dots[e.color] = ds }
                ds.push(e)
            }
        }
        ctx.save()
        ctx.translate(ox, oy)
        ctx.scale(z, z)
        var color, s, j
        for (color in strokes) {
            s = strokes[color]
            ctx.beginPath()
            for (j = 0; j < s.length; j++) {
                e = s[j]
                ctx.moveTo(e.startX, e.startY)
                if (e.straight) {
                    ctx.lineTo(e.c1x, e.c1y)
                    ctx.lineTo(e.c2x, e.c2y)
                    ctx.lineTo(e.endX, e.endY)
                } else {
                    ctx.bezierCurveTo(e.c1x, e.c1y, e.c2x, e.c2y, e.endX, e.endY)
                }
            }
            ctx.strokeStyle = s[0].color
            if (s[0].memberLabel) ctx.setLineDash([6, 5])
            ctx.stroke()
            if (s[0].memberLabel) ctx.setLineDash([])
        }
        if (!cheap && !canvas.fusion) {
            // 中点圆点：仅在静止高缩放态绘制（t=0.5 处的贝塞尔点 =
            // 0.125*P0 + 0.375*P1 + 0.375*P2 + 0.125*P3，
            // 大小 4.5（场景单位）→ 4.5*z 屏幕像素，与端口圆点保持一致）。
            // 批量填充前先 moveTo 到圆弧起点：arc 的规范语义是"若当前点不是圆弧
            // 起点则补一条连线"，moveTo 到起点后不会产生任何连接线。
            for (color in dots) {
                var d = dots[color]
                ctx.beginPath()
                for (j = 0; j < d.length; j++) {
                    e = d[j]
                    var midX = 0.125 * e.startX + 0.375 * e.c1x + 0.375 * e.c2x + 0.125 * e.endX
                    var midY = 0.125 * e.startY + 0.375 * e.c1y + 0.375 * e.c2y + 0.125 * e.endY
                    ctx.moveTo(midX + 4.5, midY)
                    ctx.arc(midX, midY, 4.5, 0, 2 * Math.PI)
                }
                ctx.fillStyle = color
                ctx.fill()
            }
        }
        // Label accessible member and scenario links even when their panel is closed.
        if (canvas.fusion && z >= .43) {
            var occupied = {}
            ctx.font = "16px 'Microsoft YaHei UI'"
            ctx.textAlign = "center"
            for (i = 0; i < es.length; ++i) {
                e = es[i]
                if (!e.visible || !e.memberLabel || !canvas.edgeInView(e, vx0, vy0, vx1, vy1)) continue
                var tx = (e.startX + e.endX + 3 * (e.c1x + e.c2x)) / 8
                var ty = (e.startY + e.endY + 3 * (e.c1y + e.c2y)) / 8
                var bucket = Math.floor(tx / 120) + "," + Math.floor(ty / 24)
                if (occupied[bucket] && !e.emphasis) continue
                occupied[bucket] = true
                var tw = ctx.measureText(e.memberLabel).width
                ctx.fillStyle = "#f5f6fa"
                ctx.fillRect(tx-tw/2-4, ty-29, tw+8, 22)
                ctx.fillStyle = e.color === "#9467dc" ? "#7142cb" : "#465689"
                ctx.fillText(e.memberLabel,tx,ty-12)
            }
        }
        // Draw emphasized connections last so they remain visible at crossings.
        ctx.lineWidth = Math.max(5, 3 / z)
        for (i = 0; i < es.length; i++) {
            e = es[i]
            if (!e.visible || !e.emphasis || !canvas.edgeInView(e, vx0, vy0, vx1, vy1)) continue
            ctx.beginPath()
            ctx.moveTo(e.startX, e.startY)
            if (e.straight) {
                ctx.lineTo(e.c1x, e.c1y); ctx.lineTo(e.c2x, e.c2y); ctx.lineTo(e.endX, e.endY)
            } else ctx.bezierCurveTo(e.c1x, e.c1y, e.c2x, e.c2y, e.endX, e.endY)
            ctx.strokeStyle = e.color
            ctx.stroke()
        }
        ctx.restore()
    }

    NodeCard {
        x: -10000
        y: -10000
        visible: false
        width: 155
        height: 96
        inputs: [{"name": "", "x": 15.5, "y": 48, "color": "#3b82f6", "connected": false}]
        outputs: [{"name": "", "x": 139.5, "y": 48, "color": "#3b82f6", "connected": false}]
        rows: [{"text": "", "key": "", "hasArrows": false}]
        members: [{"text": "", "annotation": "", "memberCardId": ""}]
    }

    // ===== 底层超采样层 =====
    // 只装背景 + 网格 + 连线 + 拖拽预览。连线和网格是纯色 Shape/矩形，
    // 4x 离屏栅格化 + 双线性缩回后边缘平滑度大幅提升。
    // 拖动/平移期间完全关掉 layer：pan 期间 grid.ox/oy 持续变化，每帧都会让 4x
    // 离屏纹理失效重栅格化（约 16x 像素填充），是肉眼可见"残影"的根因。
    // 关闭后网格按 1x 直接绘制，pan 期间牺牲少量抗锯齿换取帧率。
    Item {
        id: ssLayer
        anchors.fill: parent
        clip: true
        readonly property bool layerOff: canvas.fusion || canvasBridge.dragActive || canvasBridge.panActive
        layer.enabled: !layerOff
        layer.smooth: !layerOff
        layer.textureSize: Qt.size(
            Math.max(1, Math.round(width * (layerOff ? 1 : 4))),
            Math.max(1, Math.round(height * (layerOff ? 1 : 4)))
        )

    Rectangle { anchors.fill: parent; color: canvas.fusion ? "#f5f6fa" : canvas.dark ? "#1a1a1e" : "#f4f6f9" }

    Canvas {
        id: dotGrid
        visible: canvas.fusion && canvas.fusionDots && !canvasBridge.gridEnabled
        property real tick: Math.max(2, canvas.gridStep * canvas.zoom)
        // Three subdivisions for every two snap cells at the default scale.
        property real step: (tick * 2 / 3) * Math.max(1, Math.round(24 / tick))
        // Shift the texture when panning. Repaint only when scale or extent changes.
        width: canvas.width + step * 2
        height: canvas.height + step * 2
        x: Math.round(canvas.panX % step - (canvas.panX >= 0 ? step : 0))
        y: Math.round(canvas.panY % step - (canvas.panY >= 0 ? step : 0))
        onStepChanged: if (visible) requestPaint()
        onVisibleChanged: if (visible) requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.fillStyle = "#dce0e9"
            for (var i = step; i < width; i += step)
                for (var j = step; j < height; j += step)
                    ctx.fillRect(Math.round(i) - 1, Math.round(j) - 1, 2, 2)
        }
    }

    Item {
        id: grid
        anchors.fill: parent
        visible: canvasBridge.gridEnabled
        // 世界网格间距（画到屏幕上 = gridStep * zoom），保证网格始终与节点对齐
        property real tick: Math.max(2.0, canvas.gridStep * canvas.zoom)
        // 密度自适应：zoom 过小导致屏幕间距过密时，每隔 k 格画一根线
        // 让画面上的网格始终保持清晰且不糊成一片，缩放时网格不会彻底消失
        property int k: Math.max(1, Math.round(8.0 / tick))
        // 绘制间距取整为整数像素：任何缩放级别下线间距都严格均匀，
        // 不会因小数间距造成相邻间隔 21/22px 交替而显得线条粗细不一
        property real spacing: Math.max(2, Math.round(tick * k))
        // ox/oy 用 用精确减法替代模运算，保证 x = pan + m*tick 严格的整数关系，
        // 避免浮点舍入误差造成线条位置抖动
        property real ox: canvas.panX - Math.floor(canvas.panX / tick) * tick
        property real oy: canvas.panY - Math.floor(canvas.panY / tick) * tick
        // 所有网格线统一颜色，无主/次之分
        property color lineColor: canvas.dark ? "#343438" : "#dfe3e9"
        Repeater {
            model: Math.ceil(canvas.width / grid.spacing) + 2
            // 坐标取整到像素，避免小数位导致线条被抗锯齿摊成 2px 变粗
            Rectangle { x: Math.round(grid.ox + (index - 1) * grid.spacing); y: 0; width: 1; height: canvas.height; color: grid.lineColor }
        }
        Repeater {
            model: Math.ceil(canvas.height / grid.spacing) + 2
            Rectangle { x: 0; y: Math.round(grid.oy + (index - 1) * grid.spacing); width: canvas.width; height: 1; color: grid.lineColor }
        }
    }

    // ===== 连线分层烘焙（ssLayer 之外，见下方 edgeStaticCanvas / edgeDynamicCanvas） =====
    // 旧实现一：edgeWorld + Repeater { EdgePath }，每条边一个 Item + 一个内嵌 Canvas。
    // 500 条边拖 1px 触发 ~500 个 EdgePath 的 8 个 binding 重算 + 500 次 requestPaint。
    // 旧实现二：单 Canvas + 单 onPaint 全量重画，每次 mouse move 500 条边全部重光栅化
    // （性能大头 = 重绘次数 × 边数，而非抗锯齿本身）。
    // 当前实现：静态层 + 动态层双 Canvas 烘焙，见下一节。
    // 注意：连线 Canvas 必须位于 ssLayer 之外，Canvas 在带 layer 的 Item 里时 layer 的
    // 离屏纹理缓存不能正确响应 Canvas 的 requestPaint() 失效，会导致边缘永远显示空白。
    // 两个连线层都由 Canvas 自身 1x 渲染（不开 layer），抗锯齿靠 Canvas 的 antialiasing +
    // lineCap/lineJoin —— 与旧版单 Canvas 观感完全一致。

    }

    // ===== 静态连线层（ssLayer 之外） =====
    // 烘焙"不随拖拽移动的边"，一次烘焙后平移只是纹理移动（零重绘）：
    //   - 尺寸 = 视口 + 2×staticMargin；位置 x/y 绑定 pan - bakedPan - staticMargin
    //   - 烘焙内容 = 场景坐标 + (bakedPan + staticMargin) 偏移，
    //     纹理像素 tx 在屏幕上位于 x + tx = (pan - bakedPan - M) + (bakedPan + M + S*z)
    //     = pan + S*z —— 任意 pan 都正确；只要 |pan - bakedPan| ≤ M 纹理就覆盖整个视口
    //   - 重烘焙时机：|pan - bakedPan| > M（超出边距）、缩放变化、边结构变化、主题切换、
    //     拖拽开始（拆层，排除受影响边）/ 拖拽结束（合并全量）
    // 拖拽中只烘焙"静态"子集（allEdges("static")），被拖边在动态层单独绘制。
    Canvas {
        id: edgeStaticCanvas
        width: canvas.width + 2 * staticMargin
        height: canvas.height + 2 * staticMargin
        x: canvas.panX - bakedPanX - staticMargin
        y: canvas.panY - bakedPanY - staticMargin
        antialiasing: true
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate

        // 平移零重绘的边距：pan 在此范围内漂移不重烘焙，超出才重烘焙并复位 bakedPan。
        // 384 = 视觉零差异的前提下尽量拉长重烘焙间隔: 超宽屏下静态层全量重烘焙
        // (光栅 + ~20MB 纹理上传) 是平移期间的最大单帧尖峰, 边距 128→384 把
        // 重烘焙频次降到 1/3, 纹理多占 ~4MB(13600 宽屏下 ~22MB) 可接受。
        property int staticMargin: 384
        property real bakedPanX: canvas.panX
        property real bakedPanY: canvas.panY
        property real bakedZoom: canvas.zoom
        property var edges: []

        function refresh() {
            bakedPanX = canvas.panX
            bakedPanY = canvas.panY
            // 注意: 必须读 canvasBridge.zoom 而不是 canvas.zoom —— 缩放时
            // bridge 先发 transformChanged 再发 zoomChanged, 此时 canvas.zoom
            // 的绑定尚未失效仍为旧值; 直接读 bridge 才能拿到最新缩放值。
            bakedZoom = canvasBridge.zoom
            try {
                // 拖拽中烘焙"静态"（排除受影响边），平时烘焙全量
                edges = canvasBridge.allEdges(canvasBridge.dragActive ? "static" : "all")
            } catch (e) {
                console.warn("edgeStaticCanvas.allEdges failed:", e)
                edges = []
            }
            requestPaint()
        }

        // 平移/缩放变换入口：zoom 变化或 pan 漂移超过边距才重烘焙，否则纯纹理移动
        function onViewTransformChanged() {
            if (canvasBridge.zoom !== bakedZoom ||
                Math.abs(canvas.panX - bakedPanX) > staticMargin ||
                Math.abs(canvas.panY - bakedPanY) > staticMargin) {
                refresh()
            }
        }

        onPaint: {
            try {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.clearRect(0, 0, edgeStaticCanvas.width, edgeStaticCanvas.height)
                var z = edgeStaticCanvas.bakedZoom
                if (!z || z <= 0) return
                canvas.paintEdges(edgeStaticCanvas, ctx, edgeStaticCanvas.edges,
                                  edgeStaticCanvas.bakedPanX + edgeStaticCanvas.staticMargin,
                                  edgeStaticCanvas.bakedPanY + edgeStaticCanvas.staticMargin,
                                  z, canvas.panX, canvas.panY)
            } catch (err) {
                console.warn("edgeStaticCanvas.onPaint failed:", err)
            }
        }
    }

    // ===== 动态连线层（ssLayer 之外） =====
    // 拖拽期间只烘焙受影响的边（预算集合，allEdges("affected")），每帧 O(受影响边数)，
    // 通常只有几十条；平时 edges 为空不画任何东西。拖拽结束由静态层全量合并烘焙接管。
    //
    // 包围盒自适应尺寸：本层不再占满视口，而是恰好罩住受影响边(含控制点)的
    // 联合包围盒。Canvas 每次重绘都要清屏 + 整张纹理上传, 超宽屏下视口尺寸
    // 清屏/上传 ≈ 17MB/帧, 是拖拽帧率的主要拖累; 包围盒通常只有几百像素见方,
    // 清屏/光栅/上传全部等比缩小(通常 10~50 倍)。画法与满视口版本完全一致:
    // 同一个 paintEdges, 像素坐标 = panX - boxX + 场景x*z, 包围盒外沿视口
    // 边缘裁剪与旧版在视口边缘裁剪等价(包围盒本身已按视口收窄)。
    Canvas {
        id: edgeDynamicCanvas
        antialiasing: true
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate

        property var edges: []
        property real bakedZoom: canvas.zoom
        // 包围盒(视口坐标)。x/y/width/height 每帧随受影响边重算。
        property real boxX: 0
        property real boxY: 0
        property real boxW: 1
        property real boxH: 1
        x: boxX
        y: boxY
        width: Math.max(1, Math.floor(boxW))
        height: Math.max(1, Math.floor(boxH))

        function refresh() {
            bakedZoom = canvasBridge.zoom
            if (!canvasBridge.dragActive) {
                edges = []
                boxW = 1; boxH = 1
                requestPaint()
                return
            }
            try {
                edges = canvasBridge.allEdges("affected")
            } catch (e) {
                console.warn("edgeDynamicCanvas.allEdges failed:", e)
                edges = []
            }
            _fitBox()
            requestPaint()
        }

        // 受影响边(含贝塞尔控制点)在视口坐标下的联合包围盒, 收窄到视口内。
        // pad 覆盖线宽 3/2 + 中点圆点半径 4.5 + 抗锯齿外沿(全部按 z 缩放)。
        function _fitBox() {
            var z = canvas.zoom
            var es = edges
            var x0 = 1e17, y0 = 1e17, x1 = -1e17, y1 = -1e17
            if (es && es.length > 0) {
                var px = canvas.panX, py = canvas.panY
                for (var i = 0; i < es.length; i++) {
                    var e = es[i]
                    if (!e.visible) continue
                    var ax = px + e.startX * z, ay = py + e.startY * z
                    var bx = px + e.c1x * z, by = py + e.c1y * z
                    var cx = px + e.c2x * z, cy = py + e.c2y * z
                    var dx = px + e.endX * z, dy = py + e.endY * z
                    var ex0 = Math.min(ax, bx, cx, dx)
                    var ex1 = Math.max(ax, bx, cx, dx)
                    var ey0 = Math.min(ay, by, cy, dy)
                    var ey1 = Math.max(ay, by, cy, dy)
                    if (ex0 < x0) x0 = ex0
                    if (ex1 > x1) x1 = ex1
                    if (ey0 < y0) y0 = ey0
                    if (ey1 > y1) y1 = ey1
                }
            }
            if (x1 < x0) {
                // 无可见边: 1×1 不可见区
                boxX = 0; boxY = 0; boxW = 1; boxH = 1
                return
            }
            var pad = 6.5 * z + 3
            x0 = Math.max(-1, x0 - pad)
            y0 = Math.max(-1, y0 - pad)
            x1 = Math.min(canvas.width + 1, x1 + pad)
            y1 = Math.min(canvas.height + 1, y1 + pad)
            boxX = x0
            boxY = y0
            boxW = Math.max(1, x1 - x0)
            boxH = Math.max(1, y1 - y0)
        }

        function onViewTransformChanged() {
            // 拖拽期间 pan/zoom 不会变化（同按钮互斥），仅兜底缩放变化
            if (canvasBridge.zoom !== bakedZoom) refresh()
        }

        onPaint: {
            try {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.clearRect(0, 0, edgeDynamicCanvas.width, edgeDynamicCanvas.height)
                var z = canvas.zoom
                if (!z || z <= 0) return
                // 像素坐标 = 视口坐标 - boxX/Y; paintEdges 的 ox/oy 语义是
                // "场景原点在本层纹理中的像素偏移", 因此传 panX - boxX。
                canvas.paintEdges(edgeDynamicCanvas, ctx, edgeDynamicCanvas.edges,
                                  canvas.panX - edgeDynamicCanvas.boxX,
                                  canvas.panY - edgeDynamicCanvas.boxY,
                                  z, canvas.panX, canvas.panY)
            } catch (err) {
                console.warn("edgeDynamicCanvas.onPaint failed:", err)
            }
        }
    }

    // ===== 运行时动效层（ssLayer 之外） =====
    // 脚本"实跑"（热键真正触发执行）期间，把执行 plan 涉及的连线用"流光"动效
    // 画在静态/动态连线层之上：把连线 path 用虚线再画一遍，dashPattern + dashOffset
    // 沿时间推进，形成一串与连线"同色系但浅一档"的虚线点从 source 端匀速流向
    // destination 端（与备份版 EdgeItem.paint 的流光实现一致，参数照搬：
    // 速度 38 单位/秒、虚线 4+9、线宽 3、颜色取连线语义色 lighten 一档）。
    // 与静态层的区别：静态层烘焙一次后平移零重绘，无法逐帧驱动；本层由独立
    // Timer 按 33ms 逐帧 requestPaint，只画 plan 内的少量活跃边，全量边不参与。
    // 数据流：canvasBridge.runtimeStateChanged（运行时状态/plan 集合变化）→
    // refresh() 取一次 canvasBridge.runtimeEdges()，之后每帧纯 QML 时间驱动，
    // Python 零开销。armed 等待热键 / 空闲时 runtimeActive=False，本层不可见、
    // Timer 停转，渲染循环完全空闲。
    Canvas {
        id: edgeRuntimeCanvas
        objectName: "edgeRuntimeCanvas"
        anchors.fill: parent
        antialiasing: true
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
        visible: canvasBridge.runtimeActive

        property var edges: []
        property real bakedZoom: canvas.zoom
        // 流光参数（与备份版 EdgeItem.paint 一致，场景单位，随 zoom 等比缩放）
        property real flowSpeed: 38
        property real dashOn: 4
        property real dashOff: 9

        // 流光帧率自适应：活跃边多时降低重绘频率，缓解"大画布实跑时渲染循环
        // 被 30fps 全 Canvas 重绘占满"导致的交互卡顿。虚线流动在 15~30fps 间
        // 视觉几乎无差（速度 38 单位/秒的相位推进），换来主线程/渲染线程余量。
        property real flowInterval: 33
        function refresh() {
            bakedZoom = canvasBridge.zoom
            try {
                edges = canvasBridge.runtimeEdges()
            } catch (e) {
                console.warn("edgeRuntimeCanvas.runtimeEdges failed:", e)
                edges = []
            }
            var n = (edges && edges.length) || 0
            if (n > 400) flowInterval = 66
            else if (n > 150) flowInterval = 50
            else flowInterval = 33
            requestPaint()
        }

        function onViewTransformChanged() {
            // 缩放变化：z 变了需要重画（数据仍复用，重取一次最稳）；平移只是
            // ox/oy 变化，直接 requestPaint 即可（paint 时读实时 panX/panY）。
            if (canvasBridge.zoom !== bakedZoom) refresh()
            else requestPaint()
        }

        function hexToRgb(hex) {
            var s = String(hex || "").trim()
            if (s.charAt(0) === "#") s = s.substr(1)
            if (s.length === 3)
                s = s.charAt(0) + s.charAt(0) + s.charAt(1) + s.charAt(1) + s.charAt(2) + s.charAt(2)
            var v = parseInt(s, 16)
            if (isNaN(v) || s.length !== 6) return { r: 91, g: 155, b: 213 }
            return { r: (v >> 16) & 255, g: (v >> 8) & 255, b: v & 255 }
        }

        // 流光颜色：与连线自身语义色"同色系但浅一档"（浅色提亮方向），
        // 保持颜色语义又明显区别于静态底色。dark 主题提亮 0.43
        // （≈ QColor.lighter(175)）；light 主题提亮 0.5 —— 浅色背景下提亮幅度
        // 必须够大（比备份的 lighter(150) 更浅一档），否则虚线段与主色/背景
        // 的明度差太小看不清。
        function flowColor(hex) {
            var c = edgeRuntimeCanvas.hexToRgb(hex)
            var t = canvas.dark ? 0.43 : 0.5
            return "rgba(" + Math.round(c.r + (255 - c.r) * t) + ","
                + Math.round(c.g + (255 - c.g) * t) + ","
                + Math.round(c.b + (255 - c.b) * t) + ",0.96)"
        }

        Timer {
            id: runtimeAnimTimer
            interval: edgeRuntimeCanvas.flowInterval
            repeat: true
            // 注意：running 必须用常量 true。QQuickWidget 下若把 running 绑定到
            // 外部属性（如 canvasBridge.runtimeActive），绑定求值的 Timer 触发
            // 的 requestPaint 不会被渲染循环消费（实测 paint 停摆）；常量运行 +
            // onTriggered 内短路判断，空闲时零渲染开销，运行时正常逐帧驱动。
            running: true
            onTriggered: {
                if (canvasBridge.runtimeActive) edgeRuntimeCanvas.requestPaint()
            }
        }

        onPaint: {
            try {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.clearRect(0, 0, edgeRuntimeCanvas.width, edgeRuntimeCanvas.height)
                var es = edgeRuntimeCanvas.edges
                if (!es || es.length === 0) return
                var z = edgeRuntimeCanvas.bakedZoom
                if (!z || z <= 0) return
                var now = Date.now() / 1000.0
                var cycle = edgeRuntimeCanvas.dashOn + edgeRuntimeCanvas.dashOff

                // 可视场景矩形（含边距）：视口外的活跃边整条跳过
                var m = 8 / z
                var vx0 = -canvas.panX / z - m
                var vy0 = -canvas.panY / z - m
                var vx1 = (edgeRuntimeCanvas.width - canvas.panX) / z + m
                var vy1 = (edgeRuntimeCanvas.height - canvas.panY) / z + m

                ctx.save()
                ctx.translate(canvas.panX, canvas.panY)
                ctx.scale(z, z)
                ctx.lineCap = "round"
                ctx.lineJoin = "round"

                var i, e
                for (i = 0; i < es.length; i++) {
                    e = es[i]
                    if (!e.visible) continue
                    if (!canvas.edgeInView(e, vx0, vy0, vx1, vy1)) continue

                    ctx.beginPath()
                    ctx.moveTo(e.startX, e.startY)
                    if (e.straight) {
                        ctx.lineTo(e.c1x, e.c1y)
                        ctx.lineTo(e.c2x, e.c2y)
                        ctx.lineTo(e.endX, e.endY)
                    } else {
                        ctx.bezierCurveTo(e.c1x, e.c1y, e.c2x, e.c2y, e.endX, e.endY)
                    }

                    // 流光虚线：dashOffset 随时间匀速推进（速度 38 单位/秒），
                    // 形成一串浅色虚线点从 source 流向 destination。
                    // 每条边带一个基于 itemId 的稳定相位偏移，避免多条边完全同步。
                    var phase = ((e.itemId & 0xFFFF) * 1.37) % cycle
                    ctx.lineWidth = 3
                    ctx.strokeStyle = edgeRuntimeCanvas.flowColor(e.color || "#5b9bd5")
                    try {
                        ctx.setLineDash([edgeRuntimeCanvas.dashOn, edgeRuntimeCanvas.dashOff])
                        ctx.lineDashOffset = (cycle - ((now * edgeRuntimeCanvas.flowSpeed + phase) % cycle)) % cycle
                    } catch (err) {
                        // lineDash 不可用的极端环境：退化为不流动的整条浅色线，不报错
                        ctx.setLineDash([])
                    }
                    ctx.stroke()
                    ctx.setLineDash([])
                }
                ctx.restore()
            } catch (err) {
                console.warn("edgeRuntimeCanvas.onPaint failed:", err)
            }
        }
    }

    Connections {
        target: canvasBridge
        // 拖拽帧只刷新动态层（受影响边），平时刷新静态层全量烘焙
        function onEdgePaintDataChanged() {
            if (canvasBridge.dragActive) edgeDynamicCanvas.refresh()
            else edgeStaticCanvas.refresh()
        }
        // 边集合结构变化 / 主题：两层都重烘焙（动态层刷新时清空）
        function onEdgeModelChanged() {
            edgeStaticCanvas.refresh()
            edgeDynamicCanvas.refresh()
        }
        function onThemeChanged() {
            edgeStaticCanvas.refresh()
            edgeDynamicCanvas.refresh()
        }
        // 缩放/平移：静态层按需重烘焙（见 onViewTransformChanged），动态层兜底，
        // 运行时动效层平移直接重画、缩放重取数据
        function onTransformChanged() {
            edgeStaticCanvas.onViewTransformChanged()
            edgeDynamicCanvas.onViewTransformChanged()
            edgeRuntimeCanvas.onViewTransformChanged()
        }
        // 缩放兜底：bridge 先发 transformChanged 时 canvas.zoom 绑定尚未失效，
        // 静态层可能漏判缩放而保持旧烘焙（表现为缩放后连线偏移、要拖动才归位）。
        // zoomChanged 一到就强制三个连线层重烘焙/重画，保证缩放后立即归位。
        function onZoomChanged() {
            edgeStaticCanvas.refresh()
            edgeDynamicCanvas.refresh()
            edgeRuntimeCanvas.refresh()
        }
        // 运行时状态变化（实跑开始/结束、plan 集合变化）：动效层重新取数 + 重画，
        // 同时 runtimeActive 属性变化驱动 visible 与 Timer 的启停
        function onRuntimeStateChanged() {
            edgeRuntimeCanvas.refresh()
        }
        // 拖拽开始（拆层：静态排除受影响边 + 动态烘焙受影响边）/
        // 拖拽结束（合并：静态全量 + 动态清空）
        function onDragStateChanged() {
            edgeStaticCanvas.refresh()
            edgeDynamicCanvas.refresh()
        }
        // pan 状态切换不影响边内容（廉价模式只与 zoom 相关），
        // 但保持与旧版一致：状态切换后重烘焙一次。
        function onPanStateChanged() {
            edgeStaticCanvas.refresh()
        }
    }

    Component.onCompleted: {
        edgeStaticCanvas.refresh()
        edgeDynamicCanvas.refresh()
        edgeRuntimeCanvas.refresh()
        canvasBridge.refresh()
    }

    ConnectionOverlay {
        id: directionFlow
        objectName: "directionFlow"
        bridge: canvasBridge
        tools: typeof afConnectionTools !== "undefined" ? afConnectionTools : null
        zoom: canvas.zoom; panX: canvas.panX; panY: canvas.panY; dark: canvas.dark
    }

    // ===== 卡片 / 编组层 =====
    // 故意不挂 layer：卡片里的标题、参数、批注、编组名都是文字，
    // 走超采样层会被双线性缩回糊掉（拖动期间文字反而清晰就是这个原因）。
    // 在这一层里直接 1x 渲染，文字边缘保真。
    Item {
        id: cardLayer
        anchors.fill: parent

        Item {
            id: cardWorld
            x: canvas.panX - canvas.sceneOffset * canvas.zoom
            y: canvas.panY - canvas.sceneOffset * canvas.zoom
            width: canvas.sceneOffset * 2
            height: canvas.sceneOffset * 2
            scale: canvas.zoom
            transformOrigin: Item.TopLeft

            Repeater {
                model: canvasBridge.groupModel
                delegate: GroupFrame {
                    itemId: model.itemId
                    x: model.x + canvas.sceneOffset; y: model.y + canvas.sceneOffset; width: model.width; height: model.collapsed ? 48 : model.height
                    name: model.name; frameColor: model.color; textColor: model.textColor
                    selected: model.selected; collapsed: model.collapsed; dark: canvas.dark; locked: canvasBridge.engineLocked
                    lowDetail: model.lowDetail
                    portAnchors: model.portAnchors
                    dropTarget: model.dropTarget !== undefined ? Boolean(model.dropTarget) : false
                    onSelectRequested: function(modifiers) { canvasBridge.selectAt(itemId, x - canvas.sceneOffset, y - canvas.sceneOffset, modifiers) }
                    onDragStarted: function(sx, sy) { canvasBridge.beginGroupDrag(itemId, sx - canvas.sceneOffset, sy - canvas.sceneOffset) }
                    onDragUpdated: function(sx, sy) { canvasBridge.updateGroupDrag(itemId, sx - canvas.sceneOffset, sy - canvas.sceneOffset) }
                    onDragEnded: canvasBridge.endGroupDrag()
                    onResizeRequested: function(handle, sx, sy) {
                        var handles = ["nw", "n", "ne", "e", "se", "s", "sw", "w"]
                        canvasBridge.resizeGroup(itemId, handles.indexOf(handle), (sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY)
                     }
                     onToggleRequested: canvasBridge.toggleGroup(itemId)
                     onMenuRequested: function(sx, sy) { canvasBridge.showGroupMenu(itemId, (sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY) }
                }
            }

            Repeater {
                model: canvasBridge.nodeModel
                delegate: NodeCard {
                    fusion: canvas.fusion
                    fusionFace: canvas.fusion ? model.fusionFace : ({})
                    itemId: model.itemId
                     x: model.x + canvas.sceneOffset; y: model.y + canvas.sceneOffset; width: model.width; height: model.height
                    title: model.title; cardId: model.cardId; specName: model.specName; iconSource: model.iconSource
                    iconColor: model.iconColor
                    selected: model.selected; lowDetail: model.lowDetail; running: model.running
                    raised: model.raised !== undefined ? Boolean(model.raised) : false
                     inputs: model.inputs; outputs: model.outputs; rows: model.rows; members: model.members; annotation: model.annotation
                    visible: model.visible; dark: canvas.dark; locked: canvasBridge.engineLocked
                    related: model.related
                    mergeTarget: model.mergeTarget
                    dragging: model.dragging
                    snapPort: model.snapPort !== undefined ? Number(model.snapPort) : -1
                    zoom: canvas.zoom
                    breath: canvas.breathClock
                     onSelectRequested: function(modifiers) { canvasBridge.selectAt(itemId, x - canvas.sceneOffset, y - canvas.sceneOffset, modifiers) }
                     onDragStarted: function(sx, sy) { canvasBridge.beginNodeDrag(itemId, sx - canvas.sceneOffset, sy - canvas.sceneOffset) }
                     onDragUpdated: function(sx, sy) { canvasBridge.updateNodeDrag(itemId, sx - canvas.sceneOffset, sy - canvas.sceneOffset) }
                     onDragEnded: canvasBridge.endNodeDrag(itemId)
                     onMenuRequested: function(sx, sy) { canvasBridge.showNodeMenu(itemId, (sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY) }
                     onDoubleClicked: function(sx, sy) { canvasBridge.openNodeEditor(itemId, (sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY) }
                     onMemberDoubleClicked: function(memberIndex, sx, sy) { canvasBridge.openMemberEditor(itemId, memberIndex, (sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY) }
                     onConnectionStarted: function(portName, direction, portIndex, sx, sy) { canvasBridge.beginConnection(itemId, direction, portIndex) }
                     onConnectionUpdated: function(sx, sy) { canvasBridge.updateConnection((sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY) }
                     onConnectionFinished: function(portName, direction, portIndex, sx, sy) {
                         if (canvas.fusion) canvasBridge.updateConnection((sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY)
                         canvasBridge.finishConnection(-1)
                     }
                     onClearPortRequested: function(portName, direction, portIndex) { canvasBridge.clearPortEdges(itemId, direction, portIndex) }
                     onCycleInfoRequested: function(key, step) { canvasBridge.cycleInfo(itemId, key, step) }
                     onMemberMenuRequested: function(memberIndex, sx, sy) { canvasBridge.showMemberMenu(itemId, memberIndex, (sx - canvas.sceneOffset) * canvas.zoom + canvas.panX, (sy - canvas.sceneOffset) * canvas.zoom + canvas.panY) }
                }
            }
        }
    }

    ConnectionOverlay {
        objectName: "directionEndpoints"
        endpointsOnly: true
        sourceOverlay: directionFlow
        bridge: canvasBridge
        tools: typeof afConnectionTools !== "undefined" ? afConnectionTools : null
        zoom: canvas.zoom; panX: canvas.panX; panY: canvas.panY; dark: canvas.dark
    }
    Rectangle {
        anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 12
        visible: connectionDescription.text !== ""
        width: Math.min(parent.width - 24, connectionDescription.implicitWidth + 24)
        height: 34; radius: 4
        color: canvas.dark ? "#20262f" : "#ffffff"
        border.color: canvas.dark ? "#758297" : "#68778b"
        Text {
            id: connectionDescription
            anchors.fill: parent; anchors.margins: 10
            text: typeof afConnectionTools !== "undefined" ? afConnectionTools.description : ""
            color: canvas.dark ? "#f3f6fa" : "#18212e"
            font.family: "Microsoft YaHei"; font.pixelSize: 13
            verticalAlignment: Text.AlignVCenter; elide: Text.ElideMiddle
        }
    }

    // ===== 拖拽中的连线层 =====
    // 放在 cardLayer 之后,所以 pendingEdgeItem(用户从端点拖出的连线)能盖在目标卡片之上,
    // 方便看到线头落到哪个端口上。松手成功建立连接后,EdgeListModel 会接管这条线,
    // pendingEdgeItem.visibleEdge 变 false → 这一层不画,回到常规边线(在卡片之下)。
    // 故意不挂 layer：拖拽预览只有一条线,不值得为它开 4x layer;代价是预览时曲线没那么平滑,
    // 但可接受。
    Item {
        id: pendingLayer
        anchors.fill: parent

        Item {
            id: pendingWorld
            x: canvas.panX - canvas.sceneOffset * canvas.zoom
            y: canvas.panY - canvas.sceneOffset * canvas.zoom
            width: canvas.sceneOffset * 2
            height: canvas.sceneOffset * 2
            scale: canvas.zoom
            transformOrigin: Item.TopLeft

            EdgePath {
                id: pendingEdgeItem
                property var pending: canvasBridge.pendingEdge
                visibleEdge: pending && pending.startX !== undefined
                startX: visibleEdge ? Number(pending.startX) + canvas.sceneOffset : 0
                startY: visibleEdge ? Number(pending.startY) + canvas.sceneOffset : 0
                endX: visibleEdge ? Number(pending.endX) + canvas.sceneOffset : 0
                endY: visibleEdge ? Number(pending.endY) + canvas.sceneOffset : 0
                c1x: visibleEdge ? Number(pending.c1x) + canvas.sceneOffset : 0
                c1y: visibleEdge ? Number(pending.c1y) + canvas.sceneOffset : 0
                c2x: visibleEdge ? Number(pending.c2x) + canvas.sceneOffset : 0
                c2y: visibleEdge ? Number(pending.c2y) + canvas.sceneOffset : 0
                color: visibleEdge ? pending.color : "transparent"
                straight: visibleEdge && Boolean(pending.straight)
                dark: canvas.dark
                zoom: canvas.zoom
                property bool pendingSnapped: visibleEdge && Boolean(pending.snapped)

                // 拖拽预览：线头（鼠标指针处）画成与端点一致的实心圆点，永远贴在光标上
                Item {
                    id: pendingTip
                    visible: pendingEdgeItem.visibleEdge
                    x: pendingEdgeItem.px(pendingEdgeItem.endX) - width / 2
                    y: pendingEdgeItem.py(pendingEdgeItem.endY) - height / 2
                    width: 9
                    height: 9
                    antialiasing: true
                    Rectangle {
                        anchors.centerIn: parent
                        width: 36; height: 36
                        scale: 0.25
                        // 缩略模式（名义 <80%，阈值经 SCALE_BASE 换算）：端点统一为实心矩形，
                        // 与卡片端点风格一致
                        radius: pendingEdgeItem.zoom < canvasBridge.lowDetailThreshold ? 0 : 18
                        antialiasing: true
                        // 拖拽时始终保持实心（与端点一致），颜色与连线一致
                        color: pendingEdgeItem.lineColor
                        border.width: pendingEdgeItem.zoom < canvasBridge.lowDetailThreshold ? 0 : 5.6
                        border.color: pendingEdgeItem.lineColor
                    }
                }
            }
        }
    }

    Rectangle {
        visible: canvas.selecting
        x: Math.min(canvas.selectStartX, canvas.selectEndX)
        y: Math.min(canvas.selectStartY, canvas.selectEndY)
        width: Math.abs(canvas.selectEndX - canvas.selectStartX)
        height: Math.abs(canvas.selectEndY - canvas.selectStartY)
        color: canvas.dark ? "#2Cc08840" : "#306087c3"
        border.width: 1.5
        border.color: canvas.dark ? "#c08840" : "#6087c3"
    }

    MouseArea {
        anchors.fill: parent
        z: -1
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        hoverEnabled: true
        cursorShape: canvas.panning ? Qt.ClosedHandCursor : Qt.ArrowCursor
         onWheel: function(wheel) {
             var steps = wheel.angleDelta.y / 120
             canvasBridge.wheelZoom(steps, wheel.x, wheel.y)
             wheel.accepted = true
         }
        onPressed: function(mouse) {
            canvas.forceActiveFocus()
            if ((mouse.button === Qt.LeftButton && mouse.modifiers & Qt.ShiftModifier) || mouse.button === Qt.RightButton) {
                canvas.selecting = true
                canvas.selectStartX = mouse.x; canvas.selectStartY = mouse.y
                canvas.selectEndX = mouse.x; canvas.selectEndY = mouse.y
            } else if (mouse.button === Qt.LeftButton) {
                canvas.panStartX = mouse.x; canvas.panStartY = mouse.y
                canvas.panning = true
                canvasBridge.beginPan(mouse.x, mouse.y)
            }
        }
        onPositionChanged: function(mouse) {
            if (!mouse.buttons && typeof afConnectionTools !== "undefined") afConnectionTools.hoverAt(canvas.sceneX(mouse.x), canvas.sceneY(mouse.y))
            // 必须校验按键仍处于按下状态：菜单关闭瞬间 Qt 会补发一个基于陈旧
            // 鼠标位置的 MOVE（buttons=0），若直接按 panning/selecting 标志放行，
            // 这个"假移动"会被当成真实拖拽位移，画布随之无故平移/选框跳变。
            if (canvas.selecting && (mouse.buttons & (Qt.LeftButton | Qt.RightButton))) { canvas.selectEndX = mouse.x; canvas.selectEndY = mouse.y }
            else if (canvas.panning && (mouse.buttons & Qt.LeftButton)) canvasBridge.updatePan(mouse.x, mouse.y)
        }
        onReleased: function(mouse) {
            if (canvas.selecting) {
                var moved = Math.abs(canvas.selectEndX - canvas.selectStartX) + Math.abs(canvas.selectEndY - canvas.selectStartY)
                canvas.selecting = false
                 if (moved > 5) canvasBridge.selectInRect(canvas.selectStartX, canvas.selectStartY, canvas.selectEndX, canvas.selectEndY)
                 else if (mouse.button === Qt.RightButton) canvasBridge.showCanvasMenu(mouse.x, mouse.y)
                 else canvasBridge.selectAt("", canvas.sceneX(mouse.x), canvas.sceneY(mouse.y), mouse.modifiers)
             } else if (canvas.panning) {
                 var panMoved = Math.abs(mouse.x - canvas.panStartX) + Math.abs(mouse.y - canvas.panStartY)
                 canvas.panning = false
                 canvasBridge.endPan()
                 if (mouse.button === Qt.LeftButton && panMoved <= 5) canvasBridge.selectAt("", canvas.sceneX(mouse.x), canvas.sceneY(mouse.y), mouse.modifiers)
             }
        }
        onExited: { if (typeof afConnectionTools !== "undefined") afConnectionTools.clearLine() }
        onCanceled: {
            canvas.selecting = false
            // 松开事件被吞（如菜单弹出抢占鼠标）时同步清理 bridge 侧状态，
            // 否则 _pan_active 滞留会让网格层保持 1x 渲染、光标停在抓手状态
            if (canvas.panning) {
                canvas.panning = false
                canvasBridge.endPan()
            }
        }
    }

     Keys.onPressed: function(event) {
         // 全局「快捷键」总开关 (工具栏「快捷键」): 关闭后画布所有快捷键失效。
         // afHotkeysEnabled 由 quick_view.set_hotkeys_enabled_ui 同步下发
         if (typeof afHotkeysEnabled !== "undefined" && afHotkeysEnabled === false) {
             return
         }
         // 按软件设置热键映射分发 (afHotkeyMap 由 quick_view.refresh_hotkeys 下发)
         var hk = (typeof afHotkeyMap !== "undefined") ? afHotkeyMap : null
         var modsMask = 0x1E000000 // Ctrl|Shift|Alt|Meta 四个修饰键位
         var hit = null
         if (hk) {
             var key = event.key
             var mods = event.modifiers & modsMask
             for (var act in hk) {
                 var e = hk[act]
                 if (e && key === e[1] && (mods & modsMask) === (e[0] & modsMask)) {
                     hit = act
                     break
                 }
             }
             // 删除键兼容: 配置为 Delete/Backspace 之一时, 两个删除键都生效
             var delEntry = hk["delete"]
             if (hit === null && delEntry
                 && (delEntry[1] === Qt.Key_Delete || delEntry[1] === Qt.Key_Backspace)
                 && (key === Qt.Key_Delete || key === Qt.Key_Backspace)
                 && (mods & modsMask) === (delEntry[0] & modsMask)) {
                 hit = "delete"
             }
             if (hit === "delete") { canvasBridge.deleteSelection(); event.accepted = true; return }
             else if (hit === "select_all") { canvasBridge.selectAll(); event.accepted = true; return }
             else if (hit === "copy") { canvasBridge.copySelection(); event.accepted = true; return }
             else if (hit === "paste") { canvasBridge.pasteFromClipboard(); event.accepted = true; return }
             else if (hit === "ungroup") { canvasBridge.ungroupSelected(); event.accepted = true; return }
             else if (hit === "group") { canvasBridge.createGroup(0, 0); event.accepted = true; return }
             else if (hit === "rename") { canvasBridge.keyAction("f2"); event.accepted = true; return }
         }
         // 映射未就绪时的出厂兜底 (默认组合; 方向键微调为固定基础操作)
         if (event.key === Qt.Key_Delete || event.key === Qt.Key_Backspace) canvasBridge.deleteSelection()
         else if (event.key === Qt.Key_Z && (event.modifiers & modsMask) === Qt.ControlModifier) canvasBridge.keyAction("undo")
         else if (event.key === Qt.Key_Y && (event.modifiers & modsMask) === Qt.ControlModifier) canvasBridge.keyAction("redo")
         else if (event.key === Qt.Key_A && event.modifiers & Qt.ControlModifier) canvasBridge.selectAll()
         else if (event.key === Qt.Key_C && event.modifiers & Qt.ControlModifier) canvasBridge.copySelection()
         else if (event.key === Qt.Key_V && event.modifiers & Qt.ControlModifier) canvasBridge.pasteFromClipboard()
         else if (event.key === Qt.Key_G && event.modifiers & Qt.ControlModifier && event.modifiers & Qt.ShiftModifier) canvasBridge.ungroupSelected()
         else if (event.key === Qt.Key_G && event.modifiers & Qt.ControlModifier) canvasBridge.createGroup(0, 0)
         else if (event.key === Qt.Key_F2) canvasBridge.keyAction("f2")
         else if (event.key === Qt.Key_Left) canvasBridge.keyAction(event.modifiers & Qt.ShiftModifier ? "left_10" : "left")
         else if (event.key === Qt.Key_Right) canvasBridge.keyAction(event.modifiers & Qt.ShiftModifier ? "right_10" : "right")
         else if (event.key === Qt.Key_Up) canvasBridge.keyAction(event.modifiers & Qt.ShiftModifier ? "up_10" : "up")
         else if (event.key === Qt.Key_Down) canvasBridge.keyAction(event.modifiers & Qt.ShiftModifier ? "down_10" : "down")
         else return
         event.accepted = true
     }

    // 全局呼吸时钟驱动源（700ms 渐强 + 700ms 渐弱，InOutSine）。仅供卡片使用。
    // 按需运行：没有任何卡片悬停/选中邻居（breathNeedCount == 0）时动画停转，
    // 渲染循环得以空闲，拖拽/平移不再和无限动画抢帧。
    SequentialAnimation {
        running: canvasBridge.breathNeedCount > 0
        loops: Animation.Infinite
        NumberAnimation { target: canvas; property: "breathClock"; to: 1; duration: 700; easing.type: Easing.InOutSine }
        NumberAnimation { target: canvas; property: "breathClock"; to: 0; duration: 700; easing.type: Easing.InOutSine }
    }
}
