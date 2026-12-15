import QtQuick 2.15

Item {
    id: card
    property bool fusion: false
    property var fusionFace: ({})
    readonly property bool special: Boolean(fusionFace && fusionFace.kind)
    property string itemId: ""
    property string title: ""
    property string cardId: ""
    property string specName: ""
    property url iconSource: ""
    // 图标主色调（模型侧由图标调色板 fg 提供），缩略模式占位矩形据此着色
    property string iconColor: ""
    property bool selected: false
    // 抬到最上层: 选中的卡片自己, 以及**被选中编组里的成员卡片**
    // (模型侧算好, 见 quick_view.NodeListModel 的 raised role)
    property bool raised: false
    property bool lowDetail: false
    property bool running: false
    property var inputs: []
    property var outputs: []
    property var rows: []
    property string uiFontFamily: "Microsoft YaHei"
    // 界面字体大小系数 (软件设置 小/中/大 -> 0.92/1.0/1.12)
    property real uiFontScale: canvasBridge.uiFontScale
    property var members: []
    property string annotation: ""
    property bool dark: false
    property bool locked: false
    property real zoom: 1
    // 端口圆点与卡片同步缩放（跟随画布 zoom，不做屏幕尺寸补偿）
    property real portScale: 1
    // 卡片描边宽度（选中/合并目标/运行 2px，普通 1px），标题栏据此内缩来露出边框线
    property real borderW: selected || running || mergeTarget ? (fusion ? 2.5 : 4) : 1.5
    property color selectionColor: fusion ? "#5363ff" : dark ? "#ffb450" : "#3b82f6"
    property bool hovered: false
    // 与选中卡片直接相连（最近一级上下游）时由模型标记：整卡呼吸
    property bool related: false
    // 拖拽中可作为"组合/顺序合并目标"的卡片：点亮选中式边框
    property bool mergeTarget: false
    // 正在被拖拽的卡片：z 抬到最高，保证不被悬停/选中的同级卡片盖住
    property bool dragging: false
    // 全局统一呼吸时钟（0..1 正弦脉动），由画布统一驱动，保证节奏一致
    property real breath: 0
    // 连线吸附时被高亮的输入端口下标（-1 表示无）
    property int snapPort: -1
    property bool rowHoverActive: false
    // 正在从本卡片哪个端口拖出连线（用于起点端口变实心）
    property string activePortDir: ""
    property int activePortIndex: -1
    property bool breathe: !special && (card.hovered || card.related)
    property real glowOpacity: card.breathe && !card.selected ? (0.3 + 0.65 * card.breath) : 0
    // 呼吸计数：悬停/选中邻居时向画布挂账（+1），退出时销账（-1）。
    // 计数归零后画布停掉全局呼吸动画，避免无限循环动画让渲染循环永不空闲。
    onBreatheChanged: {
        if (card.breathe) canvasBridge.addBreathNeed()
        else canvasBridge.removeBreathNeed()
    }
    Component.onCompleted: { if (card.breathe) canvasBridge.addBreathNeed() }
    Component.onDestruction: {
        if (card.breathe) canvasBridge.removeBreathNeed()
        if (typeof afConnectionTools !== "undefined") afConnectionTools.clearNode(card.itemId)
    }
    signal selectRequested(int modifiers)
    signal dragStarted(real sceneX, real sceneY)
    signal dragUpdated(real sceneX, real sceneY)
    signal dragEnded(real sceneX, real sceneY)
    signal menuRequested(real sceneX, real sceneY)
    signal doubleClicked(real sceneX, real sceneY)
    signal memberDoubleClicked(int memberIndex, real sceneX, real sceneY)
    signal connectionStarted(string portName, string direction, int portIndex, real sceneX, real sceneY)
    signal connectionUpdated(real sceneX, real sceneY)
    signal connectionFinished(string portName, string direction, int portIndex, real sceneX, real sceneY)
    signal clearPortRequested(string portName, string direction, int portIndex)
    signal cycleInfoRequested(string key, int step)
    signal memberMenuRequested(int memberIndex, real sceneX, real sceneY)

    function valueOf(v, key, fallback) {
        if (v !== null && typeof v === "object" && v[key] !== undefined) return v[key]
        return fallback
    }
    function labelOf(v) { return typeof v === "string" ? v : valueOf(v, "name", "") }
    // 端口**显示名**: 与 labelOf 分开 —— labelOf 是给 Python 的端口真名 (连线/清线
    // 都按索引+真名走), 这里允许显示成别的文案 (例: 图片/OCR 卡勾了「正则点击」后,
    // 「正则」支路显示为「出口」)。
    function portLabel(v) {
        var s = valueOf(v, "label", "")
        return s ? s : card.labelOf(v)
    }
    function rowText(v) { return typeof v === "string" ? v : valueOf(v, "text", valueOf(v, "value", "")) }
    function portColor(v) { return valueOf(v, "color", dark ? "#79aee8" : "#397fc4") }
    function cancelConnectionDrag() {
        if (activePortIndex < 0) return
        activePortIndex = -1
        activePortDir = ""
        if (typeof afConnectionTools !== "undefined") afConnectionTools.cancelConnection()
    }
    function connected(v) { return !!valueOf(v, "connected", false) }
    function traced(v) { return !!valueOf(v, "trace", false) }
    // 把鼠标在任意子项内的坐标换算成卡片世界坐标（经 mapToItem 精确还原，
    // 避免手动累加 x/y 时漏掉居中锚点/分栏位移导致的偏差）
    function worldPos(item, mx, my) {
        var p = item.mapToItem(card, mx, my)
        return { x: card.x + p.x, y: card.y + p.y }
    }
    function memberAnnotation(v) { return valueOf(v, "annotation", "") }
    // 端口悬停时：已连线→显示未连线（空心），未连线→显示已连线（实心）
    function portFill(v, hover) {
        var con = card.connected(v)
        return hover ? (con ? "transparent" : card.portColor(v)) : (con ? card.portColor(v) : "transparent")
    }

    width: 155
    height: Math.max(64, 26 + Math.max(inputs ? inputs.length : 0, outputs ? outputs.length : 0) * 16 + (rows ? rows.length : 0) * 28 + (members ? members.length : 0) * 32 + 20)
    // 层序 (同一图层内的兄弟项比 z): 拖动中 1000 > 抬起的卡片 100 >
    // 抬起的编组外框 90 (见 GroupFrame.qml) > 普通卡片 1 > 普通编组 0
    z: dragging ? 1000 : (selected || hovered || mergeTarget || raised ? 100 : 1)

    Rectangle {
        visible: card.fusion && !card.special && !card.lowDetail
        x: -2; y: 2; width: card.width + 4; height: card.height + 4
        radius: 16; color: "#0c25345f"
    }
    Rectangle {
        id: body
        visible: !card.special
        anchors.fill: parent
        // 缩略模式去圆角：骨架化后直角矩形更干净
        radius: card.fusion ? 14 : card.lowDetail ? 0 : 9
        color: card.fusion ? "#ffffff" : card.dark ? "#3c3c42" : "#ffffff"
        antialiasing: true
    }

    Rectangle {
        // 边框已向外扩展到父 Item 之外，header 紧贴 body 边缘
        visible: !card.special
        x: 1
        y: 1
        width: parent.width - 2
        height: 25
        radius: card.lowDetail ? 0 : 8
        topLeftRadius: card.fusion ? 13 : card.lowDetail ? 0 : Math.max(2, 9 - 2)
        topRightRadius: card.fusion ? 13 : card.lowDetail ? 0 : Math.max(2, 9 - 2)
        bottomLeftRadius: 0
        bottomRightRadius: 0
        antialiasing: true
        color: card.fusion ? "#eff2ff" : card.dark ? "#27272e" : "#E3E7EE"
    }

    // 边框：单独一层，向外扩展 borderW/2（绘制在父 Item 之外），
    // 让边框看起来"长在卡片外侧"而不是吃掉卡片内容；
    // 声明在 header 之后，绘制顺序保证选中边框不被标题条背景遮住
    // 缩略模式：普通卡不画边框，但选中/合并目标仍保留细边框（1px），
    // 保证缩略时也能看清当前选中的卡片
    Rectangle {
        id: borderRing
        visible: !card.special && (card.fusion || !card.lowDetail || card.selected || card.mergeTarget)
        // 缩略模式：外扩 1px 与细线一致，边框紧贴卡片；正常模式按 borderW 外扩
        x: card.lowDetail ? -0.5 : -card.borderW / 2
        y: card.lowDetail ? -0.5 : -card.borderW / 2
        width: parent.width + (card.lowDetail ? 1 : card.borderW)
        height: parent.height + (card.lowDetail ? 1 : card.borderW)
        radius: card.fusion ? 14 : card.lowDetail ? 0 : 9
        color: "transparent"
        border.width: card.lowDetail && !card.fusion ? 1 : card.borderW
        border.color: card.fusion && card.running ? "#19b96b"
                    : (card.selected || card.running || card.mergeTarget) ? card.selectionColor
                    : card.fusion ? "#c9ccd7" : card.dark ? "#78787d" : "#bfc5ce"
        antialiasing: true
    }

    // 呼吸选中边框：悬停卡片任意区域（含信息条/组员），或作为选中卡片的上下游邻居时，
    // 显示与"选中边框"同色的描边并缓慢呼吸（透明度随全局时钟脉动）
    // 缩略模式：无边框设计，呼吸边框一并取消
    Rectangle {
        id: hoverGlow
        visible: !card.lowDetail && !card.selected && card.breathe
        x: -card.borderW / 2 - 1
        y: -card.borderW / 2 - 1
        width: parent.width + card.borderW + 2
        height: parent.height + card.borderW + 2
        radius: 9
        color: "transparent"
        border.width: 3
        border.color: card.selectionColor
        antialiasing: true
        opacity: card.glowOpacity
    }
    // 悬停/相关状态由几何命中直接驱动，信息条/组员等上层交互不会再关掉卡片的呼吸
    HoverHandler {
        id: hoverTrack
        acceptedDevices: PointerDevice.Mouse
        onHoveredChanged: card.hovered = hoverTrack.hovered
    }

    // 图标源纹理尺寸: 取 2 的幂档位(32/64/128/256...), 恒 >= 16*zoom 的显示
    // 尺寸(始终为高质量下采样, 清晰度不低于旧版 1:1)。滚轮每档缩放都会改
    // 变显示尺寸, 若 sourceSize 跟随逐档变化, 300 张卡的图标会逐档全部重新
    // 解码(实测是缩放卡顿的大头); 2 的幂档位下整个缩放区间只重载 ~4 次。
    function iconSourcePx() {
        var px = 16 * card.zoom
        var p = 32
        while (p < px) p *= 2
        return p
    }

    Image {
        x: 8; width: 16; height: 16
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -parent.height / 2 + 14.5
        source: card.iconSource
        sourceSize.width: card.iconSourcePx()
        sourceSize.height: card.iconSourcePx()
        fillMode: Image.PreserveAspectFit
        visible: !card.special && source !== "" && !card.lowDetail
    }
    // 缩略模式：标题栏图标简化为纯色矩形占位（位置/大小与原图标一致），
    // 颜色取图标本身的主色调，取不到时退回浅灰；缩略模式无圆角
    Rectangle {
        x: 8; width: 16; height: 16
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -parent.height / 2 + 14.5
        radius: card.fusion ? 6 : 0
        color: card.iconColor || "#dde2e8"
        visible: !card.special && card.lowDetail && card.iconSource !== ""
    }
    Text {
        x: 30; width: parent.width - (card.lowDetail && card.fusion ? 38 : 70); height: 22
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -parent.height / 2 + 13.5
        text: card.title
        textFormat: Text.PlainText
        color: card.fusion ? "#182036" : dark ? "#dcdcdc" : "#1f2937"
        font.family: uiFontFamily; font.pointSize: (card.fusion && card.lowDetail ? 14 : 10) * card.uiFontScale; font.weight: Font.Bold
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        visible: !card.special && (card.fusion || !card.lowDetail)
    }
    Text {
        anchors.right: parent.right; anchors.rightMargin: 7; height: 17
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -parent.height / 2 + 13.5
        text: card.cardId
        color: dark ? "#aeb6c2" : "#737b86"
        font.family: uiFontFamily; font.pointSize: 7 * card.uiFontScale; font.bold: true
        verticalAlignment: Text.AlignVCenter
        visible: !card.special && !card.lowDetail
    }

    MouseArea {
        x: 0; y: 0; width: parent.width; height: 30; z: 10
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        hoverEnabled: true
        onDoubleClicked: function(mouse) { if (mouse.button === Qt.LeftButton && !card.locked) card.doubleClicked(card.x + mouse.x, card.y + mouse.y) }
        onPressed: function(mouse) {
            if (mouse.button === Qt.RightButton) card.menuRequested(card.x + mouse.x, card.y + mouse.y)
            else {
                // 已处于选中集中（多选状态）或按住修饰键时，才重新触发选择判定；
                // 否则会清空右键框选的多选结果，只剩本卡片被选中
                if (!card.selected || (mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier)))
                    card.selectRequested(mouse.modifiers)
                if (!card.locked) card.dragStarted(card.x + mouse.x, card.y + mouse.y)
            }
        }
        onPositionChanged: function(mouse) { if (!card.locked && pressed && mouse.buttons & Qt.LeftButton) card.dragUpdated(card.x + mouse.x, card.y + mouse.y) }
        onReleased: function(mouse) { if (!card.locked && mouse.button === Qt.LeftButton) card.dragEnded(card.x + mouse.x, card.y + mouse.y) }
    }

    Item {
        id: content
        visible: !card.special
        z: 1
        x: 0; y: 40; width: parent.width; height: parent.height - y
        // 缩略简化：隐藏参数文字后，用灰色骨架条代替参数行（参考备份版的 low-detail 画法）
        property int skeletonCount: Math.min(12, (card.rows ? card.rows.length : 0) + (card.members ? card.members.length : 0))
        // 骨架条常驻预创建, 仅用 visible 切换: 跨过 80% 缩略阈值时若靠 model 0↔N
        // 切换, 300 张卡会同时销毁/新建 ~3600 个 Item(实测一次 265ms 级停顿);
        // 常驻后切换只是可见性翻转, 代价接近零(不可见 Item 不参与渲染同步)。
        Repeater {
            model: card.special ? 0 : content.skeletonCount
            delegate: Rectangle {
                x: 10
                y: Math.max(card.inputs ? card.inputs.length : 0, card.outputs ? card.outputs.length : 0) * 16 + 16 + index * 14
                width: content.width - 22
                height: 10
                visible: card.lowDetail
                // 缩略模式：信息条骨架直角化，与卡片整体无圆角风格一致
                radius: card.fusion ? 5 : 0
                // 信息条骨架：亮色 #dde2e8；暗色用比底色(#3c3c42)明显一档的中灰 #4e4e55，
                // 既不刺眼又能看清骨架位置
                color: card.fusion ? "#e8edf8" : card.dark ? "#4e4e55" : "#dde2e8"
            }
        }
        Repeater {
            model: !card.special && card.inputs ? card.inputs.length : 0
            delegate: Item {
                id: inputRow
                property var portData: card.inputs && index < card.inputs.length ? card.inputs[index] : ({})
                x: 0; y: index * 16; width: content.width / 2; height: 16
                Rectangle {
                    x: 26; y: -1; width: parent.width - 27; height: 18; radius: 3
                    visible: card.traced(inputRow.portData)
                    color: card.dark ? "#354356" : "#e2ecf7"
                    border.color: card.portColor(inputRow.portData)
                }
                Item {
                    id: inputPort
                    property bool portHover: false
                    x: card.valueOf(inputRow.portData, "x", 15.5) - 4.5
                    y: card.valueOf(inputRow.portData, "y", 48 + index * 16) - 40 - index * 16 - 4.5
                    width: 9; height: 9
                    z: 5
                    scale: card.portScale
                    antialiasing: true
                    Rectangle {
                        anchors.centerIn: parent
                        width: 36; height: 36
                        scale: 0.25
                        radius: card.lowDetail && !card.fusion ? 0 : 18
                        antialiasing: true
                        // 缩略模式：端点取消交互效果，统一为实心矩形；
                        // 其余：从本端口拖出或被吸附时端口实心，按连接/悬停状态切换
                        color: card.lowDetail
                               ? card.portColor(inputRow.portData)
                               : ((card.activePortDir === "input" && card.activePortIndex === index)
                                  || card.snapPort === index
                                  ? card.portColor(inputRow.portData)
                                  : card.portFill(inputRow.portData, inputPort.portHover))
                        border.width: card.lowDetail ? 0 : 5.6
                        border.color: card.portColor(inputRow.portData)
                    }
                    MouseArea {
                        id: inputPortArea
                        objectName: "inputPortArea:" + card.itemId + ":" + index
                        anchors.centerIn: parent
                        width: 22; height: 22
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        hoverEnabled: true
                        // 运行/热键待命时彻底禁用端点交互(包含 hover 高亮、拖线、右键清连线)
                        enabled: !card.locked
                        onEntered: { inputPort.portHover = true; if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "input", index, true) }
                        onExited: { inputPort.portHover = false; if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "input", index, false) }
                        onPressed: function(mouse) {
                            if (mouse.button === Qt.RightButton) card.clearPortRequested(card.labelOf(inputRow.portData), "input", index)
                            else {
                                card.activePortDir = "input"; card.activePortIndex = index
                                var wp = card.worldPos(inputPortArea, mouse.x, mouse.y)
                                card.connectionStarted(card.labelOf(inputRow.portData), "input", index, wp.x, wp.y)
                            }
                        }
                        onPositionChanged: function(mouse) { if (pressed && mouse.buttons & Qt.LeftButton) { var wp = card.worldPos(inputPortArea, mouse.x, mouse.y); card.connectionUpdated(wp.x, wp.y) } }
                        onCanceled: card.cancelConnectionDrag()
                        onReleased: function(mouse) { if (mouse.button === Qt.LeftButton) { var wp = card.worldPos(inputPortArea, mouse.x, mouse.y); card.connectionFinished(card.labelOf(inputRow.portData), "input", index, wp.x, wp.y); card.activePortIndex = -1 } }
                    }
                }
                Text {
                    id: inputLabelText
                    x: 29; width: parent.width - 31; height: parent.height
                    text: card.portLabel(inputRow.portData)
                    visible: !card.lowDetail || card.traced(inputRow.portData)
                    color: card.traced(inputRow.portData) ? (card.dark ? "#ffffff" : "#152237") : (card.dark ? "#d8dce2" : "#414750")
                    font.family: card.fusion ? "Microsoft YaHei" : "SimSun"; font.pointSize: (card.fusion ? 9 : 10) * card.uiFontScale
                    font.weight: card.traced(inputRow.portData) ? Font.Black : Font.Bold
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
                // 「循环」端口的小字参数（N次/N秒），跟随端口标签右侧
                Text {
                    visible: !card.lowDetail && card.valueOf(inputRow.portData, "sub", "") !== ""
                    x: 29 + inputLabelText.implicitWidth + 3
                    width: Math.max(0, parent.width - 31 - inputLabelText.implicitWidth - 3)
                    height: parent.height
                    text: card.valueOf(inputRow.portData, "sub", "")
                    color: card.dark ? "#9aa0a8" : "#7c828c"
                    font.family: "SimSun"; font.pointSize: 7 * card.uiFontScale
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
                MouseArea {
                    id: inputLabelArea
                    objectName: "inputLabelArea:" + card.itemId + ":" + index
                    hoverEnabled: true
                    onEntered: { if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "input", index, true) }
                    onExited: { if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "input", index, false) }
                    x: 29; y: 0; width: 31; height: 16; acceptedButtons: Qt.LeftButton | Qt.RightButton
                    // 运行/热键待命时彻底禁用输入端口标签交互(拖线/右键清连线)
                    enabled: !card.locked
                    onPressed: function(mouse) {
                        if (mouse.button === Qt.RightButton) card.clearPortRequested(card.labelOf(inputRow.portData), "input", index)
                        else {
                            card.activePortDir = "input"; card.activePortIndex = index
                            var wp = card.worldPos(inputLabelArea, mouse.x, mouse.y)
                            card.connectionStarted(card.labelOf(inputRow.portData), "input", index, wp.x, wp.y)
                        }
                    }
                    onPositionChanged: function(mouse) { if (pressed && mouse.buttons & Qt.LeftButton) { var wp = card.worldPos(inputLabelArea, mouse.x, mouse.y); card.connectionUpdated(wp.x, wp.y) } }
                    onCanceled: card.cancelConnectionDrag()
                    onReleased: function(mouse) { if (mouse.button === Qt.LeftButton) { var wp = card.worldPos(inputLabelArea, mouse.x, mouse.y); card.connectionFinished(card.labelOf(inputRow.portData), "input", index, wp.x, wp.y); card.activePortIndex = -1 } }
                }
            }
        }
        Repeater {
            model: !card.special && card.outputs ? card.outputs.length : 0
            delegate: Item {
                id: outputRow
                property var portData: card.outputs && index < card.outputs.length ? card.outputs[index] : ({})
                x: content.width / 2; y: index * 16; width: content.width / 2; height: 16
                Rectangle {
                    x: 0; y: -1; width: parent.width - 27; height: 18; radius: 3
                    visible: card.traced(outputRow.portData)
                    color: card.dark ? "#354356" : "#e2ecf7"
                    border.color: card.portColor(outputRow.portData)
                }
                Item {
                    id: outputPort
                    property bool portHover: false
                    x: card.valueOf(outputRow.portData, "x", card.width - 15.5) - 4.5 - content.width / 2
                    y: card.valueOf(outputRow.portData, "y", 48 + index * 16) - 40 - index * 16 - 4.5
                    width: 9; height: 9
                    z: 5
                    scale: card.portScale
                    antialiasing: true
                    Rectangle {
                        anchors.centerIn: parent
                        width: 36; height: 36
                        scale: 0.25
                        radius: card.lowDetail && !card.fusion ? 0 : 18
                        antialiasing: true
                        // 缩略模式：端点取消交互效果，统一为实心矩形；
                        // 其余：从本端口拖出连线时端口直接实心
                        color: card.lowDetail
                               ? card.portColor(outputRow.portData)
                               : ((card.activePortDir === "output" && card.activePortIndex === index)
                                  ? card.portColor(outputRow.portData)
                                  : card.portFill(outputRow.portData, outputPort.portHover))
                        border.width: card.lowDetail ? 0 : 5.6
                        border.color: card.portColor(outputRow.portData)
                    }
                    MouseArea {
                        id: outputPortArea
                        objectName: "outputPortArea:" + card.itemId + ":" + index
                        anchors.centerIn: parent
                        width: 22; height: 22
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        hoverEnabled: true
                        // 运行/热键待命时彻底禁用端点交互(包含 hover 高亮、拖线、右键清连线)
                        enabled: !card.locked
                        onEntered: { outputPort.portHover = true; if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "output", index, true) }
                        onExited: { outputPort.portHover = false; if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "output", index, false) }
                        onPressed: function(mouse) {
                            if (mouse.button === Qt.RightButton) card.clearPortRequested(card.labelOf(outputRow.portData), "output", index)
                            else {
                                card.activePortDir = "output"; card.activePortIndex = index
                                var wp = card.worldPos(outputPortArea, mouse.x, mouse.y)
                                card.connectionStarted(card.labelOf(outputRow.portData), "output", index, wp.x, wp.y)
                            }
                        }
                        onPositionChanged: function(mouse) { if (pressed && mouse.buttons & Qt.LeftButton) { var wp = card.worldPos(outputPortArea, mouse.x, mouse.y); card.connectionUpdated(wp.x, wp.y) } }
                        onCanceled: card.cancelConnectionDrag()
                        onReleased: function(mouse) { if (mouse.button === Qt.LeftButton) { var wp = card.worldPos(outputPortArea, mouse.x, mouse.y); card.connectionFinished(card.labelOf(outputRow.portData), "output", index, wp.x, wp.y); card.activePortIndex = -1 } }
                    }
                }
                Text {
                    x: 2; width: parent.width - 31; height: parent.height
                    text: card.portLabel(outputRow.portData); visible: !card.lowDetail || card.traced(outputRow.portData)
                    color: card.traced(outputRow.portData) ? (card.dark ? "#ffffff" : "#152237") : (card.dark ? "#d8dce2" : "#414750")
                    font.family: card.fusion ? "Microsoft YaHei" : "SimSun"; font.pointSize: (card.fusion ? 9 : 10) * card.uiFontScale
                    font.weight: card.traced(outputRow.portData) ? Font.Black : Font.Bold
                    horizontalAlignment: Text.AlignRight; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
                }
                MouseArea {
                    id: outputLabelArea
                    objectName: "outputLabelArea:" + card.itemId + ":" + index
                    hoverEnabled: true
                    onEntered: { if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "output", index, true) }
                    onExited: { if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(card.itemId, "output", index, false) }
                    anchors.right: parent.right; y: 0; width: 31; height: 16; acceptedButtons: Qt.LeftButton | Qt.RightButton
                    // 运行/热键待命时彻底禁用输出端口标签交互(拖线/右键清连线)
                    enabled: !card.locked
                    onPressed: function(mouse) {
                        if (mouse.button === Qt.RightButton) card.clearPortRequested(card.labelOf(outputRow.portData), "output", index)
                        else {
                            card.activePortDir = "output"; card.activePortIndex = index
                            var wp = card.worldPos(outputLabelArea, mouse.x, mouse.y)
                            card.connectionStarted(card.labelOf(outputRow.portData), "output", index, wp.x, wp.y)
                        }
                    }
                    onPositionChanged: function(mouse) { if (pressed && mouse.buttons & Qt.LeftButton) { var wp = card.worldPos(outputLabelArea, mouse.x, mouse.y); card.connectionUpdated(wp.x, wp.y) } }
                    onCanceled: card.cancelConnectionDrag()
                    onReleased: function(mouse) { if (mouse.button === Qt.LeftButton) { var wp = card.worldPos(outputLabelArea, mouse.x, mouse.y); card.connectionFinished(card.labelOf(outputRow.portData), "output", index, wp.x, wp.y); card.activePortIndex = -1 } }
                }
            }
        }
        Column {
            x: 10
            y: Math.max(card.inputs ? card.inputs.length : 0, card.outputs ? card.outputs.length : 0) * 16 + 16
            width: parent.width - 20
            spacing: 6
            visible: !card.lowDetail
            Repeater {
                model: card.special ? [] : card.rows || []
                 delegate: Rectangle {
                     id: infoRow
                     property bool hasArrows: Boolean(card.valueOf(modelData, "hasArrows", false))
                     property string paramKey: String(card.valueOf(modelData, "key", ""))
                     property bool rowHover: false
                     width: parent.width; height: 28
                     radius: card.fusion ? 7 : 4
                     color: card.fusion ? "#f6f8fc" : card.dark ? "#242427" : "#fafafa"
                     border.width: 1
                     border.color: card.dark ? "#78787d" : "#e5e9ef"
                     antialiasing: true
                     // 主题色蒙版：信息条悬停时浮现
                     Rectangle {
                         anchors.fill: parent
                         radius: card.fusion ? 7 : 4
                         visible: infoRow.rowHover
                         color: card.selectionColor
                         opacity: 0.14
                         antialiasing: true
                     }
                      Text { x: 4; y: -1; width: 16; height: parent.height; text: parent.hasArrows ? "‹" : ""; color: card.dark ? "#aab3bf" : "#68717d"; font.family: uiFontFamily; font.pointSize: 13; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                      Text { x: 22; width: parent.width - 44; height: parent.height; text: card.rowText(modelData); textFormat: Text.PlainText; color: card.dark ? "#e0e4e9" : "#3b4149"; font.family: uiFontFamily; font.pointSize: 10 * card.uiFontScale; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
                      Text { anchors.right: parent.right; anchors.rightMargin: 4; y: -1; width: 16; height: parent.height; text: parent.hasArrows ? "›" : ""; color: card.dark ? "#aab3bf" : "#68717d"; font.family: uiFontFamily; font.pointSize: 13; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                     MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton; hoverEnabled: true; enabled: !card.locked; onEntered: { infoRow.rowHover = true; card.rowHoverActive = true } onExited: { infoRow.rowHover = false; card.rowHoverActive = false } }
                     MouseArea { x: 0; y: 0; width: 22; height: parent.height; enabled: parent.hasArrows && !card.locked; onClicked: card.cycleInfoRequested(parent.paramKey, -1) }
                     MouseArea { anchors.right: parent.right; y: 0; width: 22; height: parent.height; enabled: parent.hasArrows && !card.locked; onClicked: card.cycleInfoRequested(parent.paramKey, 1) }
                }
            }
            Repeater {
                model: card.special ? [] : card.members || []
                delegate: Rectangle {
                    id: memberRow
                    property bool rowHover: false
                    width: parent.width; height: 26
                    radius: card.fusion ? 7 : 4
                    color: card.fusion ? "#f6f8fc" : card.dark ? "#242427" : "#fafafa"
                    border.width: 1; border.color: card.dark ? "#4a4a4a" : "#d1d7de"
                    antialiasing: true
                    // 主题色蒙版：组员悬停
                    Rectangle {
                        anchors.fill: parent
                        radius: card.fusion ? 7 : 4
                        visible: memberRow.rowHover
                        color: card.selectionColor
                        opacity: 0.15
                        antialiasing: true
                    }
                    Text { x: 6; width: 22; height: parent.height; text: "#" + (index + 1); color: card.dark ? "#8fa0b4" : "#788493"; font.family: uiFontFamily; font.pointSize: 8 * card.uiFontScale; font.bold: true; verticalAlignment: Text.AlignVCenter }
                    Text { x: 29; width: parent.width - 29 - memberCardIdText.implicitWidth - 8; height: parent.height; text: card.rowText(modelData); textFormat: Text.PlainText; color: card.dark ? "#e1e5ea" : "#3b4149"; font.family: uiFontFamily; font.pointSize: 10 * card.uiFontScale; font.bold: true; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
                    // 成员独立卡片ID：靠右显示，字号/颜色与编号一致
                    Text {
                        id: memberCardIdText
                        anchors.right: parent.right
                        anchors.rightMargin: 5
                        height: parent.height
                        text: (modelData && modelData.memberCardId) ? String(modelData.memberCardId) : ""
                        color: card.dark ? "#8fa0b4" : "#788493"
                        font.family: uiFontFamily
                        font.pointSize: 8 * card.uiFontScale
                        font.bold: true
                        verticalAlignment: Text.AlignVCenter
                        visible: text.length > 0
                    }
                    MouseArea {
                        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; hoverEnabled: true
                        // 运行/热键待命时彻底禁用组员行所有交互(hover/双击打开设置/右键菜单)
                        enabled: !card.locked
                        onEntered: { memberRow.rowHover = true; card.rowHoverActive = true }
                        onExited: { memberRow.rowHover = false; card.rowHoverActive = false }
                        // 双击组员行：打开该成员专属的设置窗口（与组合编辑器"配置"按钮同一入口），
                        // 区别于双击卡片本体打开所属卡片（组合/顺序）的设置窗口
                        onDoubleClicked: function(mouse) { if (mouse.button === Qt.LeftButton && !card.locked) card.memberDoubleClicked(index, card.x + mouse.x, card.y + mouse.y) }
                        onClicked: function(mouse) { if (mouse.button === Qt.RightButton) card.memberMenuRequested(index, card.x + mouse.x, card.y + mouse.y) }
                    }
                    // 组员批注：悬停到组员上时显示该组员的批注
                    Rectangle {
                        id: memberAnno
                        z: 999
                        visible: memberRow.rowHover && card.memberAnnotation(modelData).length > 0
                        // 距信息条右侧加大，与卡片悬浮提示距卡片右侧保持同等视觉间隔
                        //（成员行位于 Column x=10、行宽 = card.width-20，故 +18 让弹层左缘落在 card.width+8，与卡片批注对齐）
                        x: parent.width + 18
                        y: -4
                        // 宽度跟随组员批注实际文本长度（限幅 120~320），短批注不撑宽
                        width: Math.min(320, Math.max(120, memberAnnoMeasure.implicitWidth + 30))
                        height: memberAnnoText.implicitHeight + 20
                        color: "#fff8dc"
                        border.width: 1
                        border.color: "#e8d5a3"
                        radius: 8
                        Text {
                            id: memberAnnoText
                            x: 14; y: 10; width: parent.width - 28
                            text: card.memberAnnotation(modelData)
                            color: "#5D4037"
                            font.family: uiFontFamily; font.pointSize: 10 * card.uiFontScale; font.bold: true
                            wrapMode: Text.Wrap
                        }
                        // 测量用隐藏文本：与组员批注同字体，确定弹层宽度
                        Text {
                            id: memberAnnoMeasure
                            visible: false
                            text: card.memberAnnotation(modelData)
                            font.family: uiFontFamily; font.pointSize: 10 * card.uiFontScale; font.bold: true
                        }
                    }
                }
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        z: 0
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onDoubleClicked: function(mouse) { if (mouse.button === Qt.LeftButton && !card.locked) card.doubleClicked(card.x + mouse.x, card.y + mouse.y) }
        onPressed: function(mouse) {
            if (mouse.button === Qt.RightButton) card.menuRequested(card.x + mouse.x, card.y + mouse.y)
            else {
                // 已处于选中集中（多选状态）或按住修饰键时，才重新触发选择判定；
                // 否则会清空右键框选的多选结果，只剩本卡片被选中
                if (!card.selected || (mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier)))
                    card.selectRequested(mouse.modifiers)
                if (!card.locked) card.dragStarted(card.x + mouse.x, card.y + mouse.y)
            }
        }
        onPositionChanged: function(mouse) { if (!card.locked && pressed && mouse.buttons & Qt.LeftButton) card.dragUpdated(card.x + mouse.x, card.y + mouse.y) }
        onReleased: function(mouse) { if (!card.locked && mouse.button === Qt.LeftButton) card.dragEnded(card.x + mouse.x, card.y + mouse.y) }
    }

    Loader {
        anchors.fill: parent
        active: card.special
        z: 11
        sourceComponent: FusionFace { host: card }
    }

    Rectangle {
        id: annotationBox
        visible: !card.special && card.hovered && !card.rowHoverActive && card.annotation.length > 0
        x: card.width + 8
        y: 8
        // 宽度跟随文本实际内容：取测量文本的自然宽（限幅 120~380），而非固定 1.8 倍卡宽
        width: Math.min(380, Math.max(120, annoMeasure.implicitWidth + 30))
        height: annotationText.implicitHeight + 20
        color: "#fff8dc"
        border.width: 1
        border.color: "#e8d5a3"
        radius: 8
        z: 200
        // 测量用隐藏文本：与可见文本同字体，产出单行自然宽度用于确定弹层宽度
        Text {
            id: annoMeasure
            visible: false
            text: card.annotation
            textFormat: Text.PlainText
            font.family: uiFontFamily; font.pointSize: 10 * card.uiFontScale; font.bold: true
        }
        Text {
            id: annotationText
            x: 14; y: 10; width: parent.width - 28
            text: card.annotation
            textFormat: Text.PlainText
            color: "#5D4037"
            font.family: uiFontFamily; font.pointSize: 10 * card.uiFontScale; font.bold: true
            wrapMode: Text.Wrap
        }
    }
}
