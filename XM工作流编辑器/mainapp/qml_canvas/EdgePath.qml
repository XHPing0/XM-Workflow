import QtQuick 2.15

Item {
    id: edge
    property string itemId: ""
    property real startX: 0
    property real startY: 0
    property real endX: 0
    property real endY: 0
    property real c1x: startX
    property real c1y: startY
    property real c2x: endX
    property real c2y: endY
    property color color: "#5b9bd5"
    property bool visibleEdge: true
    property bool straight: false
    property bool dark: false
    // 父画布 zoom：让 Canvas 绘制缓冲按 zoom 放大，保证缩放时线条不糊。
    property real zoom: 1.0
    visible: visibleEdge
    property real lineWidth: 3
    property color lineColor: color
    property real _minX: Math.min(startX, endX, c1x, c2x)
    property real _minY: Math.min(startY, endY, c1y, c2y)
    property real _maxX: Math.max(startX, endX, c1x, c2x)
    property real _maxY: Math.max(startY, endY, c1y, c2y)
    // Item 自身保持在场景坐标系的尺寸（与端口/卡片对齐），
    // 真正的"zoom 放大"放到 Canvas 内部去做（buffer 尺寸 + 画笔放大），
    // 让 QPainter 在像素层面就达到屏幕分辨率，曲线不会被父 scale 二次放大糊掉。
    x: _minX - 16
    y: _minY - 16
    width: _maxX - _minX + 32
    height: _maxY - _minY + 32

    function px(v) { return v - edge.x }
    function py(v) { return v - edge.y }

    Canvas {
        id: canvas
        x: 0
        y: 0
        // buffer 按 zoom 放大：场景宽 × zoom 的像素就是它在屏幕上要占的像素数，
        // 这样 QPainter 直接在该像素分辨率上画，1 buffer 像素 ≈ 1 屏幕像素，
        // 不需要被父 scale 拉伸 → 缩放下也不会糊。
        width: Math.max(1, Math.ceil(edge.width * edge.zoom))
        height: Math.max(1, Math.ceil(edge.height * edge.zoom))
        // 反向缩放：把"按 zoom 放大的 buffer"重新压回场景尺寸，
        // 让父 edgeWorld 的 scale=zoom 再把它放到屏幕上时，
        // 视觉效果仍是场景尺寸 × zoom，但 buffer 已是屏幕分辨率。
        transform: Scale {
            xScale: edge.zoom > 0 ? 1 / edge.zoom : 1
            yScale: edge.zoom > 0 ? 1 / edge.zoom : 1
        }

        Connections {
            target: edge
            function onStartXChanged() { canvas.requestPaint() }
            function onStartYChanged() { canvas.requestPaint() }
            function onEndXChanged() { canvas.requestPaint() }
            function onEndYChanged() { canvas.requestPaint() }
            function onC1xChanged() { canvas.requestPaint() }
            function onC1yChanged() { canvas.requestPaint() }
            function onC2xChanged() { canvas.requestPaint() }
            function onC2yChanged() { canvas.requestPaint() }
            function onLineColorChanged() { canvas.requestPaint() }
            function onVisibleEdgeChanged() { canvas.requestPaint() }
            function onStraightChanged() { canvas.requestPaint() }
            function onLineWidthChanged() { canvas.requestPaint() }
            function onZoomChanged() { canvas.requestPaint() }
        }

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            if (!edge.visibleEdge) return

            // 在已按 zoom 放大的 buffer 上画曲线：所有坐标 × zoom 即可。
            var z = edge.zoom
            var sx = edge.px(edge.startX) * z
            var sy = edge.py(edge.startY) * z
            var ex = edge.px(edge.endX) * z
            var ey = edge.py(edge.endY) * z
            var c1x = edge.px(edge.c1x) * z
            var c1y = edge.py(edge.c1y) * z
            var c2x = edge.px(edge.c2x) * z
            var c2y = edge.py(edge.c2y) * z

            ctx.lineCap = "round"
            ctx.lineJoin = "round"

            // 单层实线：之前三层同色叠加改成一次性 stroke，
            // 去掉外层/中间层/内层三次 beginPath + stroke，性能与可读性都更干净。
            ctx.beginPath()
            ctx.moveTo(sx, sy)
            if (edge.straight) {
                ctx.lineTo(c1x, c1y)
                ctx.lineTo(c2x, c2y)
                ctx.lineTo(ex, ey)
            } else {
                ctx.bezierCurveTo(c1x, c1y, c2x, c2y, ex, ey)
            }
            ctx.lineWidth = Math.max(0.5, edge.lineWidth * z)
            ctx.strokeStyle = edge.lineColor
            ctx.stroke()

            // 中点圆点：t=0.5 处的贝塞尔点 = 0.125*P0 + 0.375*P1 + 0.375*P2 + 0.125*P3。
            // 直线模式下 c1/c2 是水平转轴控制点,这个公式仍然给出曲线"几何中点"的合理近似。
            // 大小与端口圆点一致(世界坐标 4.5 → buffer 像素 4.5*z),同色不透明,
            // 让连线无论弯折角度如何变化都明确从圆心穿过,中点正好落在曲线上。
            var midX = 0.125 * sx + 0.375 * c1x + 0.375 * c2x + 0.125 * ex
            var midY = 0.125 * sy + 0.375 * c1y + 0.375 * c2y + 0.125 * ey
            ctx.beginPath()
            ctx.arc(midX, midY, 4.5 * z, 0, 2 * Math.PI)
            ctx.fillStyle = edge.lineColor
            ctx.fill()
        }
    }
}