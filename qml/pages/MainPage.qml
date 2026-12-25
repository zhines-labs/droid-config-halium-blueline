import QtQuick 2.6
import Sailfish.Silica 1.0

Page {
    id: page

    readonly property var status: app.status
    readonly property bool isNew: app.copiedId !== "" && app.copiedId !== status.id

    allowedOrientations: Orientation.All

    SilicaFlickable {
        anchors.fill: parent
        contentHeight: column.height + Theme.paddingLarge

        Column {
            id: column
            width: parent.width
            spacing: Theme.paddingLarge

            PageHeader { title: qsTr("Download video") }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                visible: text !== ""
                font.pixelSize: Theme.fontSizeLarge
                color: Theme.highlightColor
                textFormat: Text.PlainText
                text: app.starting ? qsTr("Starting") : (status.title || "")
            }

            ProgressBar {
                width: parent.width
                visible: app.busy
                indeterminate: app.starting || !status.percent
                maximumValue: 100
                value: app.starting ? 0 : (status.percent || 0)
                valueText: indeterminate ? "" : value + " %"
                label: status.percent >= 98 ? qsTr("Joining picture and sound") : qsTr("Downloading")
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                textFormat: Text.PlainText
                color: Theme.secondaryHighlightColor
                text: {
                    if (app.startError !== "") return app.startError
                    if (app.busy) return qsTr("You can close this app. The download carries on, and a notification tells you when it is saved.")
                    if (status.state === "done") return qsTr("Saved in Videos.")
                    if (status.state === "failed") return qsTr("Download failed: %1").arg(status.error)
                    if (status.state === "cancelled") return qsTr("Cancelled.")
                    if (status.state === "running") return qsTr("The last download was interrupted.")
                    return ""
                }
                visible: text !== ""
            }

            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: app.busy && !app.starting
                text: qsTr("Cancel")
                onClicked: app.cancel()
            }

            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: !app.busy && status.state === "done"
                text: qsTr("Play")
                onClicked: Qt.openUrlExternally("file://" + encodeURI(status.file).replace(/#/g, "%23").replace(/\?/g, "%3F"))
            }

            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: !app.busy && (page.isNew || (!!status.id && status.state !== "done"))
                text: page.isNew ? qsTr("Download copied link") : qsTr("Try again")
                onClicked: app.start(page.isNew ? app.copiedId : status.id)
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
                visible: !app.busy
                text: qsTr("In Microtube, open a video, pull down and choose Copy url. Then open this app and the download starts.")
            }
        }
        VerticalScrollDecorator { }
    }
}
