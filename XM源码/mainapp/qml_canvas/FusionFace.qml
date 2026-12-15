import QtQuick 2.15

Item {
    id: face
    required property Item host
    readonly property var dataModel: host.fusionFace
    readonly property bool picture: dataModel.kind === "图片"
    readonly property bool start: dataModel.kind === "启停"
    readonly property bool action: dataModel.kind === "鼠标"
    readonly property bool focused: host.selected || host.mergeTarget || host.running
    readonly property var pending: canvasBridge.pendingEdge
    readonly property bool showPorts: host.hovered || host.activePortIndex >= 0
                                      || (pending && pending.startX !== undefined)
                                      || (typeof afConnectionTools !== "undefined" && afConnectionTools.directionActive)

    Repeater {
        model: host.lowDetail ? 0 : 3
        Rectangle {
            x: -index * 2
            y: 3 - index
            width: face.width - 2 * x
            height: face.height - 2 * x
            radius: 20 + index * 2
            color: "#051b274e"
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: 19
        color: "#ffffff"
        border.color: host.running ? "#19b96b" : face.focused ? "#5161ff" : host.hovered ? "#909bff" : "#c9ccd7"
        border.width: face.focused || host.hovered ? 2.5 : 1.75
        antialiasing: true
    }

    Rectangle {
        id: badge
        x: face.start || face.picture ? 21 : 26
        y: face.picture ? 15 : (face.height - height) / 2
        width: face.start ? 49 : face.picture ? 52 : 65
        height: width
        radius: width * 0.23
        color: face.start ? "#e5f7eb" : face.picture ? "#e0e4ff" : face.action ? "#e3efff" : "#e8e9ef"
        Canvas {
            anchors.centerIn: parent
            width: 96; height: 96
            scale: parent.width * 0.64 / width
            smooth: true
            onPaint: {
                var c = getContext("2d")
                c.reset()
                c.scale(4,4)
                c.lineWidth = face.start || face.picture ? 2 : 1.55
                c.strokeStyle = face.start ? "#14a34a" : face.picture ? "#5161ff" : face.action ? "#1d49ad" : "#323643"
                c.lineJoin = "round"
                c.lineCap = "round"
                c.beginPath()
                if (face.start) {
                    c.moveTo(7,4); c.lineTo(20,12); c.lineTo(7,20); c.closePath()
                } else if (face.picture) {
                    c.roundedRect(2,3,20,18,2,2)
                    c.moveTo(2,17); c.lineTo(8,12); c.lineTo(11,14); c.lineTo(15,10); c.lineTo(22,16)
                    c.moveTo(9,8); c.arc(8,8,1,0,Math.PI*2)
                } else if (face.action) {
                    c.roundedRect(5,2.5,14,19,7,7)
                    c.moveTo(12,2.5); c.lineTo(12,10); c.lineTo(19,10)
                } else {
                    c.roundedRect(5,5,14,14,1.5,1.5)
                }
                c.stroke()
            }
        }
    }
    Text {
        id: title
        x: badge.x + badge.width + (face.picture ? 19 : face.start ? 21 : 23)
        y: face.picture || face.start ? badge.y + (badge.height-height)/2 : 19
        width: Math.min(implicitWidth, face.width - x - (face.picture ? 95 : 18))
        text: face.dataModel.title || ""
        textFormat: Text.PlainText
        color: "#191d29"
        font.family: "Microsoft YaHei UI"
        font.pixelSize: (face.picture ? 26 : 27) * host.uiFontScale
        font.weight: Font.DemiBold
        elide: Text.ElideRight
    }
    Text {
        visible: face.picture
        x: title.x + title.width + 21
        width: Math.max(0, face.width - x - 17)
        textFormat: Text.PlainText
        elide: Text.ElideRight
        y: badge.y + (badge.height - height) / 2
        text: face.dataModel.number || ""
        color: "#777c8c"
        font.family: host.uiFontFamily
        font.pixelSize: 22 * host.uiFontScale
    }
    Rectangle {
        visible: face.picture
        x: 31; y: 80; width: 266; height: 109; radius: 7
        color: "#f1f3f8"
        Image {
            id: preview
            anchors.fill: parent
            source: face.dataModel.templateUrl || ""
            sourceSize: Qt.size(532, 218)
            asynchronous: true
            fillMode: Image.PreserveAspectCrop
            clip: true
            smooth: true
        }
        Rectangle {
            anchors.fill: parent; anchors.margins: -7
            color: "transparent"; border.color: "#ffffff"; border.width: 7; radius: 14
            antialiasing: true
        }
        Text {
            visible: preview.status === Image.Null || preview.status === Image.Error
            anchors.centerIn: parent
            text: "暂无预览"
            color: "#737a8a"
            font.family: host.uiFontFamily; font.pixelSize: 21
        }
    }
    Text {
        visible: !face.start
        x: face.picture ? 31 : title.x
        y: face.picture ? 202 : 60
        width: face.width - x - 18
        text: face.dataModel.detail || ""
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: face.picture ? "#222331" : "#797e8e"
        font.family: host.uiFontFamily; font.pixelSize: 23 * host.uiFontScale
    }

    Rectangle {
        visible: Boolean(face.dataModel.breakpoint)
        x: parent.width - 24; y: -6; width: 19; height: 19
        radius: 10; color: "#ed405a"; border.color: "white"; border.width: 2
    }
    Repeater {
        model: host.inputs.length + host.outputs.length
        delegate: Item {
            id: pin
            readonly property bool input: index < host.inputs.length
            readonly property string direction: input ? "input" : "output"
            readonly property int portIndex: input ? index : index - host.inputs.length
            readonly property var info: (input ? host.inputs[portIndex] : host.outputs[portIndex]) || ({})
            readonly property bool branch: info.raw === "正则" || info.raw === "负则"
            readonly property bool active: (host.activePortDir === direction && host.activePortIndex === portIndex)
                                            || (input && host.snapPort === portIndex)
            x: info.x || 0
            y: info.y || 0
            visible: active || face.showPorts || branch || portHover.containsMouse || host.traced(info)
                     || (host.connected(info) && !info.folded) || (Boolean(info.primary) && info.raw !== "出口")
            Rectangle {
                anchors.centerIn: parent
                width: 19; height: 19; radius: 9.5
                color: pin.active || portHover.containsMouse ? host.portColor(pin.info) : "#ffffff"
                border.color: host.portColor(pin.info)
                border.width: 3.5
                antialiasing: true
            }
            Text {
                visible: pin.branch
                x: -width - 32
                y: -height / 2
                color: "#1a1b24"
                text: host.portLabel(pin.info)
                font.family: host.uiFontFamily; font.pixelSize: 22 * host.uiFontScale
                font.weight: Font.Medium
            }
            Rectangle {
                visible: !pin.branch && (portHover.containsMouse || (!pin.info.primary && face.showPorts))
                width: label.implicitWidth + 12; height: 20
                x: pin.input ? -width - 15 : 15; y: -height / 2
                radius: 5; color: "#ffffff"
                Text {
                    id: label
                    anchors.centerIn: parent
                    text: host.portLabel(pin.info)
                    color: host.portColor(pin.info)
                    font.family: host.uiFontFamily; font.pixelSize: 14
                }
            }
            MouseArea {
                id: portHover
                objectName: "fusion:" + pin.direction + ":" + host.itemId + ":" + pin.portIndex
                anchors.centerIn: parent
                width: 26; height: 20
                hoverEnabled: true
                enabled: !host.locked
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onEntered: if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(host.itemId, pin.direction, pin.portIndex, true)
                onExited: if (typeof afConnectionTools !== "undefined") afConnectionTools.hoverPort(host.itemId, pin.direction, pin.portIndex, false)
                onPressed: function(mouse) {
                    if (mouse.button === Qt.RightButton)
                        host.clearPortRequested(host.labelOf(pin.info), pin.direction, pin.portIndex)
                    else {
                        host.activePortDir = pin.direction
                        host.activePortIndex = pin.portIndex
                        var wp = host.worldPos(portHover, mouse.x, mouse.y)
                        host.connectionStarted(host.labelOf(pin.info), pin.direction, pin.portIndex, wp.x, wp.y)
                    }
                }
                onPositionChanged: function(mouse) {
                    if (pressed && mouse.buttons & Qt.LeftButton) {
                        var wp = host.worldPos(portHover, mouse.x, mouse.y)
                        host.connectionUpdated(wp.x, wp.y)
                    }
                }
                onCanceled: host.cancelConnectionDrag()
                onReleased: function(mouse) {
                    if (mouse.button === Qt.LeftButton) {
                        var wp = host.worldPos(portHover, mouse.x, mouse.y)
                        host.connectionFinished(host.labelOf(pin.info), pin.direction, pin.portIndex, wp.x, wp.y)
                        host.activePortIndex = -1
                        host.activePortDir = ""
                    }
                }
            }
        }
    }
}
