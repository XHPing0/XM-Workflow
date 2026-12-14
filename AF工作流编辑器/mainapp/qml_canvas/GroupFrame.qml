import QtQuick 2.15

Item {
    id: frame
    property string itemId: ""
    property string name: ""
    property color frameColor: "#568bd8"
    property color textColor: "white"
    property bool selected: false
    property bool dropTarget: false
    property bool collapsed: false
    property bool dark: false
    property bool locked: false
    // 选中时整个编组抬到普通卡片之上 (但仍在自己成员卡片之下: 成员是 100)。
    // 与「选中卡片就抬起来」同一个道理, 见 NodeCard.qml 的 z。
    z: frame.selected ? 90 : 0
    // 缩略（low_detail）模式：仅保留标题条与细边框，隐藏填充体/组ID/折叠按钮
    property bool lowDetail: false
    property var portAnchors: []
    property string uiFontFamily: "Microsoft YaHei"
    // 界面字体大小系数 (软件设置 小/中/大 -> 0.92/1.0/1.12)
    property real uiFontScale: canvasBridge.uiFontScale
    signal selectRequested(int modifiers)
    signal dragStarted(real sceneX, real sceneY)
    signal dragUpdated(real sceneX, real sceneY)
    signal dragEnded(real sceneX, real sceneY)
    signal resizeRequested(string handle, real sceneX, real sceneY)
    signal toggleRequested()
    signal menuRequested(real sceneX, real sceneY)

    Rectangle {
        anchors.fill: parent
        // 缩略模式去圆角：直角边框与骨架化风格一致
        radius: frame.lowDetail ? 0 : 8
        color: Qt.rgba(frame.frameColor.r, frame.frameColor.g, frame.frameColor.b, frame.lowDetail ? 0.03 : (frame.dark ? 0.15 : 0.12))
        border.width: frame.lowDetail ? 1 : ((frame.selected || frame.dropTarget) ? 2 : 1)
        border.color: frame.frameColor
        antialiasing: true
    }
    // 选中时填充加浓（叠加一层同色蒙版），不呼吸，保持静态
    Rectangle {
        anchors.fill: parent
        radius: frame.lowDetail ? 0 : 8
        visible: frame.selected
        color: Qt.rgba(frame.frameColor.r, frame.frameColor.g, frame.frameColor.b, frame.dark ? 0.3 : 0.26)
        antialiasing: true
    }
    // 拖拽卡片悬停其上时：更强填充 + 加粗边框，呈现"被选中"样子以提示可投放
    Rectangle {
        anchors.fill: parent
        radius: frame.lowDetail ? 0 : 8
        visible: frame.dropTarget
        color: Qt.rgba(frame.frameColor.r, frame.frameColor.g, frame.frameColor.b, frame.dark ? 0.4 : 0.42)
        antialiasing: true
    }
    Rectangle {
        x: 0; y: 0; width: parent.width; height: 30
        radius: frame.lowDetail ? 0 : 8
        topLeftRadius: frame.lowDetail ? 0 : 8
        topRightRadius: frame.lowDetail ? 0 : 8
        bottomLeftRadius: 0
        bottomRightRadius: 0
        color: Qt.rgba(frame.frameColor.r, frame.frameColor.g, frame.frameColor.b, 0.85)
        antialiasing: true
        Text { x: 10; width: parent.width - 78; height: parent.height; text: frame.name; color: frame.textColor; font.family: uiFontFamily; font.pointSize: 11 * frame.uiFontScale; font.weight: Font.Bold; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; visible: !frame.lowDetail }
        Text { anchors.right: toggleButton.left; anchors.rightMargin: 7; height: parent.height; text: frame.itemId; color: frame.textColor; opacity: 0.85; font.family: uiFontFamily; font.pointSize: 8 * frame.uiFontScale; font.bold: true; verticalAlignment: Text.AlignVCenter; visible: !frame.lowDetail }
        Rectangle {
            id: toggleButton
            anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
            width: 20; height: 20; color: "#30ffffff"; border.width: 1; border.color: "#60ffffff"
            visible: !frame.lowDetail
            Text { anchors.centerIn: parent; text: frame.collapsed ? "+" : "−"; color: frame.textColor; font.family: uiFontFamily; font.pixelSize: 15 }
            MouseArea { anchors.fill: parent; onClicked: frame.toggleRequested() }
        }
        MouseArea {
            anchors.fill: parent; anchors.rightMargin: 32
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            cursorShape: (pressedButtons & Qt.LeftButton) ? Qt.ClosedHandCursor : Qt.ArrowCursor
            onPressed: function(mouse) {
                if (mouse.button === Qt.RightButton) frame.menuRequested(frame.x + mouse.x, frame.y + mouse.y)
                else {
                    // 已处于选中集中（多选状态）或按住修饰键时，才重新触发选择判定；
                    // 否则会清空右键框选的多选结果，只剩本编组被选中
                    if (!frame.selected || (mouse.modifiers & (Qt.ControlModifier | Qt.ShiftModifier)))
                        frame.selectRequested(mouse.modifiers)
                    if (!frame.locked) frame.dragStarted(frame.x + mouse.x, frame.y + mouse.y)
                }
            }
            onPositionChanged: function(mouse) { if (!frame.locked && pressed && mouse.buttons & Qt.LeftButton) frame.dragUpdated(frame.x + mouse.x, frame.y + mouse.y) }
            onReleased: function(mouse) { if (!frame.locked && mouse.button === Qt.LeftButton) frame.dragEnded(frame.x + mouse.x, frame.y + mouse.y) }
        }
        Repeater {
            model: frame.portAnchors || []
            delegate: Item {
                width: 9; height: 9
                x: modelData.x - width / 2; y: modelData.y - height / 2
                antialiasing: true
                Rectangle {
                    anchors.centerIn: parent
                    width: 36; height: 36
                    scale: 0.25
                    // 缩略模式：端点统一为实心矩形
                    radius: frame.lowDetail ? 0 : 18
                    antialiasing: true
                    color: modelData.color
                    border.width: frame.lowDetail ? 0 : 5.6
                    border.color: frame.textColor
                }
            }
        }
    }

    Repeater {
        model: ["nw", "n", "ne", "e", "se", "s", "sw", "w"]
        delegate: Rectangle {
            property string handle: modelData
            width: handle === "n" || handle === "s" ? frame.width - 20 : 10
            height: handle === "e" || handle === "w" ? frame.height - 20 : 10
            x: handle.indexOf("w") >= 0 ? -5 : handle.indexOf("e") >= 0 ? frame.width - 5 : 10
            y: handle.indexOf("n") >= 0 ? -5 : handle.indexOf("s") >= 0 ? frame.height - 5 : 10
            color: "transparent"
            // 选中与否都允许拖动边框（仅在非折叠态显示拖动手柄）
            visible: !frame.collapsed
            MouseArea {
                anchors.fill: parent
                cursorShape: parent.handle === "n" || parent.handle === "s" ? Qt.SizeVerCursor : parent.handle === "e" || parent.handle === "w" ? Qt.SizeHorCursor : parent.handle === "nw" || parent.handle === "se" ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor
                onPressed: function(mouse) {
                    if (mouse.button === Qt.LeftButton && !frame.selected) frame.selectRequested(0)
                }
                onPositionChanged: function(mouse) { if (!frame.locked && pressed) frame.resizeRequested(parent.handle, frame.x + parent.x + mouse.x, frame.y + parent.y + mouse.y) }
            }
        }
    }
}
