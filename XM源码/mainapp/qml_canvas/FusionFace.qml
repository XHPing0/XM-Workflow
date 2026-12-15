import QtQuick 2.15

Item {
    id: face
    required property Item host
    readonly property var dataModel: host.fusionFace
    readonly property var pending: canvasBridge.pendingEdge
    readonly property bool linking: Boolean((pending && pending.startX !== undefined)
                 || (typeof afConnectionTools !== "undefined" && afConnectionTools.directionActive))
    readonly property bool showPorts: host.hovered || host.activePortIndex >= 0 || linking
    readonly property bool busy: dataModel.outcome === "running"
    readonly property color stateColor: busy ? "#4185ff" : dataModel.outcome === "ok" ? "#1ba26e"
            : dataModel.outcome === "failed" ? "#dc4b63" : host.selected || host.mergeTarget
            ? "#7283ff" : host.hovered ? "#b0bbeb" : "#eff1f8"
    property real lift: host.dragging ? 4 : host.hovered && !linking ? 1.8 : 0
    readonly property real side: 108
    readonly property real rail: height - 36
    opacity: dataModel.disabled ? .47 : 1
    Behavior on lift { NumberAnimation { duration: 125; easing.type: Easing.OutCubic } }

    Repeater {
        model: face.rail > face.side ? 2 : 0
        Rectangle {
            x: (face.width - face.side) / 2 + index * face.side - 1
            y: 12
            width: 2
            height: face.rail - 24
            color: "#ccd4e7"
            visible: index === 0 ? host.inputs.length > 5 : host.outputs.length > 5
        }
    }
    Item {
        id: tile
        anchors.horizontalCenter: parent.horizontalCenter
        y: (face.rail - height) / 2 - face.lift
        width: face.side
        height: width
        Repeater {
            model: 4
            Rectangle {
                visible: !host.lowDetail
                x: -index * 1.55
                y: 5 + face.lift - index
                width: tile.width - 2*x
                height: width
                radius: 26 - x
                color: host.selected ? "#085368ff" : "#051e3156"
                antialiasing: true
            }
        }
        Rectangle {
            anchors.fill: parent
            radius: 26
            antialiasing: true
            gradient: Gradient {
                GradientStop { position: 0; color: "#ffffff" }
                GradientStop { position: .92; color: "#fcfdff" }
                GradientStop { position: 1; color: "#edf0f7" }
            }
            border.color: face.stateColor
            border.width: host.selected || host.mergeTarget || face.dataModel.outcome ? 3 : host.hovered ? 2 : 1
            Behavior on border.color { ColorAnimation { duration: 115 } }
        }
        Rectangle {
            anchors.fill: parent; anchors.margins: -4
            radius: 30
            color: "transparent"
            border.color: face.busy ? "#4e88ff" : "#7083ff"
            border.width: 4
            property real pulse: .14
            opacity: face.busy ? pulse : host.selected || host.mergeTarget ? .15 : 0
            SequentialAnimation on pulse {
                running: face.busy
                loops: Animation.Infinite
                NumberAnimation { from: .14; to: .52; duration: 560 }
                NumberAnimation { to: .14; duration: 560 }
            }
        }
        Image {
            objectName: "glyph:" + host.itemId
            anchors.centerIn: parent
            width: 58; height: width
            source: host.iconSource
            sourceSize: Qt.size(144, 144)
            mipmap: true
            smooth: true
        }
        Rectangle {
            visible: Boolean(face.dataModel.breakpoint)
            x: parent.width - 19; y: -4; width: 17; height: 17
            radius: 9; color: "#ed405a"; border.color: "white"; border.width: 2
        }
        Rectangle {
            visible: host.annotation.length > 0
            x: 2; y: -2; width: 14; height: 14; radius: 7
            color: "#edac48"; border.color: "white"; border.width: 2
        }
    }

    Text {
        id: caption
        x: 1; y: tile.y + tile.height + 9
        width: parent.width - 2
        text: face.dataModel.title || host.title
        horizontalAlignment: Text.AlignHCenter
        textFormat: Text.PlainText
        color: "#1e2537"
        font.family: "Microsoft YaHei UI"
        font.pixelSize: 19 * host.uiFontScale
        font.weight: Font.DemiBold
        elide: Text.ElideRight
        visible: host.zoom >= .26 || host.hovered || host.selected
    }
    // One lazy hover card. Keep the port margins clear when creating connections.
    Loader {
        active: hoverDelay.ready
        x: (face.width - width)/2
        y: -height - 12
        z: 4
        sourceComponent: Rectangle {
            width: Math.min(338, summary.implicitWidth + 28)
            height: summary.height + 18
            color: "#ffffff"; radius: 11; border.color: "#d6ddec"
            Text {
                id: summary
                x: 14; y: 9
                width: Math.min(310, implicitWidth)
                font.family: "Microsoft YaHei UI"; font.pixelSize: 16
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                maximumLineCount: 6
                elide: Text.ElideRight
                color: "#263149"
                text: [caption.text, face.dataModel.detail, host.annotation].filter(function(t) { return !!t }).join("\n")
            }
        }
    }
    Timer {
        id: hoverDelay
        property bool ready: false
        interval: 500
        running: host.hovered && !host.dragging && !face.linking && !ready
        onTriggered: ready = true
        property bool overCard: host.hovered && !host.dragging && !face.linking
        onOverCardChanged: if (!overCard) ready = false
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
            visible: active || face.showPorts || portHover.containsMouse || host.traced(info)
                     || (host.connected(info) && !info.folded) || (Boolean(info.primary) && info.raw !== "出口" && !branch)
            Rectangle {
                anchors.centerIn: parent
                width: pin.active || portHover.containsMouse ? 18 : 13
                height: width; radius: width / 2
                color: pin.active || host.connected(pin.info) ? host.portColor(pin.info) : "#ffffff"
                border.color: pin.active || host.connected(pin.info) ? "#ffffff" : host.portColor(pin.info)
                border.width: 2
                antialiasing: true
                Behavior on width { NumberAnimation { duration: 80 } }
            }
            Rectangle {
                readonly property bool edgeLabel: pin.branch && !face.showPorts
                visible: (edgeLabel && host.zoom >= .48) || portHover.containsMouse
                         || (face.showPorts && !pin.info.primary) || (pin.branch && face.showPorts)
                width: Math.min(180,label.implicitWidth + 10)
                height: edgeLabel ? 24 : 19
                x: pin.input ? -width - 12 : 12
                y: !edgeLabel ? -height/2 : pin.info.raw === "正则" ? -height - 10 : 10
                radius: 5
                color: edgeLabel ? "#f5f6fa" : "#ffffff"
                Text {
                    id: label
                    anchors.centerIn: parent
                    width: Math.min(170,implicitWidth)
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                    text: host.portLabel(pin.info) + (pin.info.sub ? " " + pin.info.sub : "")
                    color: parent.edgeLabel ? "#252f48" : "#384b70"
                    font.family: host.uiFontFamily
                    font.pixelSize: (parent.edgeLabel ? 16 : 14) * host.uiFontScale
                    font.weight: Font.Medium
                }
            }
            MouseArea {
                id: portHover
                objectName: "fusion:" + pin.direction + ":" + host.itemId + ":" + pin.portIndex
                anchors.centerIn: parent
                width: 24; height: 19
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
