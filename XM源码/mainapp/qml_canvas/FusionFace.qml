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
            : dataModel.outcome === "failed" ? "#dc4b63" : host.selected || face.panelOpen || host.mergeTarget
            ? "#7283ff" : host.hovered ? "#b0bbeb" : "#eff1f8"
    property real lift: host.dragging ? 4 : host.hovered && !linking ? 1.8 : 0
    readonly property real side: 108
    readonly property real rail: height - 36
    opacity: dataModel.disabled ? .47 : 1
    Behavior on lift { NumberAnimation { duration: 125; easing.type: Easing.OutCubic } }

    readonly property bool complexCard: (dataModel.panelCount || 0) > 0
    readonly property bool panelOpen: complexCard && canvasBridge.portPanels.indexOf(Number(host.itemId)) >= 0
    // At overview scales the button appears on hover. Keep it alive while the
    // pointer crosses the gap between the card and the button above it.
    Item {
        anchors.horizontalCenter: parent.horizontalCenter
        y: -51; width: 132; height: 52; z: 7
        HoverHandler {
            id: panelHover
            enabled: face.complexCard && host.zoom < .28
            acceptedDevices: PointerDevice.Mouse
        }
    }
    Loader {
        active: face.complexCard && (host.zoom >= .28 || host.hovered || panelHover.hovered || face.panelOpen || face.linking)
        x: (parent.width - width) / 2
        y: -51
        z: 6
        sourceComponent: Rectangle {
            width: 132; height: 38; radius: height/2
            color: face.panelOpen ? "#f4f1ff" : "#ffffff"
            border.color: face.panelOpen || hit.containsMouse ? "#966cfa" : "#d4d7eb"
            border.width: 1.5
            antialiasing: true
            Text {
                anchors.centerIn: parent
                anchors.horizontalCenterOffset: 2
                text: face.dataModel.branchCount ? "分支 " + face.dataModel.branchCount : "端口 " + face.dataModel.panelCount
                font.family: host.uiFontFamily; font.pixelSize: 17; font.weight: Font.DemiBold
                color: face.panelOpen || hit.containsMouse ? "#7145df" : "#4f5174"
            }
            Item {
                x: 24; y: 17
                Rectangle { x: -8; y: 0; width: 16; height: 1.8; radius: 1; color: "#8765ed" }
                Repeater {
                    model: 3
                    Item {
                        x: index===0 ? -7 : index===1 ? 0 : 7
                        Rectangle { x: -0.9; y: index===1 ? -4 : 1; width: 1.8; height: 5; color: "#8765ed" }
                        Rectangle { x: -3.5; y: index===1 ? -10 : 5; width: 7; height: 7; radius: 3.5; border.color: "#8765ed"; border.width: 1.8 }
                    }
                }
            }
            Item {
                x: 110; y: 18
                rotation: face.panelOpen ? 180 : 0
                Behavior on rotation { NumberAnimation { duration: 130 } }
                Rectangle { x: -6; y: 0; width: 8; height: 2; rotation: -42; color: "#7869c2" }
                Rectangle { x: 0; y: 0; width: 8; height: 2; rotation: 42; color: "#7869c2" }
            }
            MouseArea {
                id: hit
                objectName: "portPanel:" + host.itemId
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    if (!face.panelOpen && !host.selected) host.selectRequested(0)
                    canvasBridge.togglePorts(Number(host.itemId))
                }
            }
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
            border.width: host.selected || face.panelOpen || host.mergeTarget || face.dataModel.outcome ? 3 : host.hovered ? 2 : 1
            Behavior on border.color { ColorAnimation { duration: 115 } }
        }
        Rectangle {
            anchors.fill: parent; anchors.margins: -4
            radius: 30
            color: "transparent"
            border.color: face.busy ? "#4e88ff" : "#7083ff"
            border.width: 4
            property real pulse: .14
            opacity: face.busy ? pulse : host.selected || face.panelOpen || host.mergeTarget ? .15 : 0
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
        y: -height - (face.complexCard ? 62 : 12)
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
        running: overCard && !ready
        onTriggered: ready = true
        property bool overCard: host.hovered && !host.dragging && !face.linking && !face.panelOpen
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
            visible: !info.panel && (active || face.showPorts || portHover.containsMouse || host.traced(info)
                     || (host.connected(info) && !info.folded) || (Boolean(info.primary) && (face.complexCard || (info.raw !== "出口" && !branch))))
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
