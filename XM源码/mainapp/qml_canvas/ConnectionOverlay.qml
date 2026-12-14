import QtQuick 2.15

Canvas {
    id: overlay
    anchors.fill: parent
    antialiasing: true
    renderTarget: Canvas.Image
    renderStrategy: Canvas.Immediate
    property bool endpointsOnly: false
    property var sourceOverlay: null
    property var bridge: null
    property var tools: null
    property real zoom: 1
    property real panX: 0
    property real panY: 0
    property bool dark: false
    property bool directions: tools ? tools.directionActive : false
    property var rawEdges: []
    property var paths: endpointsOnly && sourceOverlay ? sourceOverlay.paths : []
    property int frameInterval: paths.length > 400 ? 66 : (paths.length > 150 ? 50 : 33)
    visible: paths.length > 0 && (endpointsOnly || directions)

    function requestRefresh() { if (!endpointsOnly) refreshTimer.restart() }
    function rebuildCached() {
        if (endpointsOnly) { requestPaint(); return }
        var out = [], z = Math.max(zoom, 0.01)
        for (var i = 0; i < rawEdges.length; i++) {
            var e = rawEdges[i]
            if (!e.visible || (!directions && !e.traceFocus)) continue
            var xs = [e.startX, e.c1x, e.c2x, e.endX], ys = [e.startY, e.c1y, e.c2y, e.endY]
            if (Math.max.apply(null, xs) * z + panX < -120 || Math.min.apply(null, xs) * z + panX > width + 120
                    || Math.max.apply(null, ys) * z + panY < -80 || Math.min.apply(null, ys) * z + panY > height + 80) continue
            var points = [], length = 0, previous = null
            var steps = e.straight ? 3 : 64
            for (var j = 0; j <= steps; j++) {
                var t = j / steps, u = 1 - t
                var p = e.straight ? { x: xs[j], y: ys[j] }
                        : { x: u*u*u*xs[0] + 3*u*u*t*xs[1] + 3*u*t*t*xs[2] + t*t*t*xs[3],
                            y: u*u*u*ys[0] + 3*u*u*t*ys[1] + 3*u*t*t*ys[2] + t*t*t*ys[3] }
                if (previous) length += Math.sqrt(Math.pow(p.x - previous.x, 2) + Math.pow(p.y - previous.y, 2))
                p.distance = length
                points.push(p); previous = p
            }
            if (length > 0) out.push({ edge: e, points: points, length: length })
        }
        paths = out
        requestPaint()
    }
    function pointAt(path, distance) {
        var ps = path.points, lo = 1, hi = ps.length - 1
        while (lo < hi) { var mid = (lo + hi) >> 1; if (ps[mid].distance < distance) lo = mid + 1; else hi = mid }
        var a = ps[lo - 1], b = ps[lo], span = b.distance - a.distance
        var t = span > 0 ? Math.max(0, Math.min(1, (distance - a.distance) / span)) : 0
        return { x: (a.x + (b.x - a.x) * t) * zoom + panX,
                 y: (a.y + (b.y - a.y) * t) * zoom + panY, angle: Math.atan2(b.y - a.y, b.x - a.x) }
    }
    function arrow(ctx, point, color) {
        ctx.save(); ctx.translate(point.x, point.y); ctx.rotate(point.angle)
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-9, -4.5); ctx.lineTo(-9, 4.5); ctx.closePath()
        ctx.strokeStyle = dark ? "#14171c" : "#ffffff"; ctx.lineWidth = 3; ctx.stroke()
        ctx.fillStyle = color; ctx.fill(); ctx.restore()
    }
    function endpoint(ctx, point, color) {
        var radius = Math.max(6, 5 * zoom) + 2
        ctx.beginPath(); ctx.arc(point.x, point.y, radius, 0, 2 * Math.PI)
        ctx.strokeStyle = dark ? "#171b22" : "#ffffff"; ctx.lineWidth = 5; ctx.stroke()
        ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke()
    }
    function badge(ctx, point, text, color, output, occupied) {
        var key = text + ":" + Math.round(point.x) + ":" + Math.round(point.y)
        if (occupied[key]) return
        occupied[key] = true
        ctx.font = "12px 'Microsoft YaHei'"
        var w = ctx.measureText(text).width + 12, h = 22
        var x = Math.max(3, Math.min(width - w - 3, point.x + (output ? 13 : -w - 13)))
        var y = Math.max(3, Math.min(height - h - 3, point.y - 27))
        for (var tries = 0; tries < 8; tries++) {
            var collision = false
            for (var k = 0; k < occupied.rects.length; k++) {
                var r = occupied.rects[k]
                if (x < r.x + r.w && x + w > r.x && y < r.y + h && y + h > r.y) { collision = true; break }
            }
            if (!collision) break
            y = Math.min(height - h - 3, y + h + 3)
        }
        occupied.rects.push({x: x, y: y, w: w})
        ctx.strokeStyle = color; ctx.lineWidth = 1
        ctx.beginPath(); ctx.moveTo(point.x, point.y); ctx.lineTo(output ? x : x + w, y + h / 2); ctx.stroke()
        ctx.fillStyle = dark ? "#20262f" : "#ffffff"; ctx.fillRect(x, y, w, h)
        ctx.strokeRect(x, y, w, h)
        ctx.fillStyle = dark ? "#f3f6fa" : "#18212e"; ctx.fillText(text, x + 6, y + 15)
    }
    Timer {
        id: refreshTimer
        interval: 0
        onTriggered: {
            overlay.rawEdges = overlay.bridge ? overlay.bridge.allEdges("all") : []
            overlay.rebuildCached()
        }
    }
    Timer {
        objectName: "directionAnimationTimer"
        interval: overlay.frameInterval
        repeat: true
        running: !overlay.endpointsOnly
        // QQuickWidget reliably consumes timer paints when running stays constant.
        onTriggered: { if (overlay.directions && overlay.visible) overlay.requestPaint() }
    }
    Connections {
        target: overlay.tools
        function onStateChanged() { overlay.requestRefresh() }
    }
    Connections {
        target: overlay.bridge
        function onEdgePaintDataChanged() { overlay.requestRefresh() }
        function onEdgeModelChanged() { overlay.requestRefresh() }
        function onThemeChanged() { overlay.requestRefresh(); overlay.requestPaint() }
        function onTransformChanged() { overlay.rebuildCached() }
        function onDragStateChanged() { overlay.requestRefresh() }
    }
    onPathsChanged: requestPaint()
    onZoomChanged: rebuildCached()
    onPanXChanged: rebuildCached()
    onPanYChanged: rebuildCached()
    onWidthChanged: rebuildCached()
    onHeightChanged: rebuildCached()
    onDirectionsChanged: requestRefresh()
    Component.onCompleted: requestRefresh()
    onPaint: {
        var ctx = getContext("2d"); ctx.reset(); ctx.clearRect(0, 0, width, height)
        var z = Math.max(zoom, 0.01), now = Date.now() / 1000, occupied = { rects: [] }
        for (var i = 0; i < paths.length; i++) {
            var path = paths[i], e = path.edge
            if (endpointsOnly) {
                var start = pointAt(path, 0), end = pointAt(path, path.length)
                endpoint(ctx, start, e.sourceColor); endpoint(ctx, end, e.targetColor)
                arrow(ctx, pointAt(path, Math.max(0, path.length - (Math.max(6, 5*z) + 5) / z)), e.color)
                if (e.sourceHidden || z < 0.65) badge(ctx, start, e.sourceLabel, e.sourceColor, true, occupied)
                if (e.targetHidden || z < 0.65) badge(ctx, end, e.targetLabel, e.targetColor, false, occupied)
            } else if (directions) {
                var spacing = 90 / z, phase = (now * 70 / z) % spacing
                for (var d = 18 / z + phase; d < path.length - 24 / z; d += spacing)
                    arrow(ctx, pointAt(path, d), e.color)
            }
        }
    }
}
