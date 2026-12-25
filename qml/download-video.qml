import QtQuick 2.6
import Sailfish.Silica 1.0
import Nemo.DBus 2.0
import "link.js" as Link
import "pages"

ApplicationWindow {
    id: app

    property var status: ({})
    // A download that stopped reporting (restart, crash) is no longer running.
    readonly property bool busy: starting || (status.state === "running" && now - status.time < 30)
    property bool starting
    property real now: Date.now() / 1000
    property string copiedId
    property string startError
    property string triedId

    function readStatus() {
        now = Date.now() / 1000
        var r = new XMLHttpRequest()
        r.onreadystatechange = function() {
            if (r.readyState !== XMLHttpRequest.DONE) return
            try {
                var s = JSON.parse(r.responseText)
                if (starting && s.id === triedId && s.time >= startTimer.since) starting = false
                status = s
            } catch (e) { }
        }
        r.open("GET", "file://" + StandardPaths.home + "/.cache/download-video/status.json")
        r.send()
    }

    function start(id) {
        if (busy || id === "") return
        triedId = id
        startError = ""
        startTimer.since = Math.floor(Date.now() / 1000)
        starting = true
        startTimer.restart()
        systemd.typedCall("StartUnit", [
            { type: "s", value: "download-video@" + id + ".service" },
            { type: "s", value: "replace" }
        ], undefined, function() {
            starting = false
            startError = qsTr("The download service did not start.")
        })
    }

    function cancel() {
        systemd.typedCall("StopUnit", [
            { type: "s", value: "download-video@" + status.id + ".service" },
            { type: "s", value: "replace" }
        ])
    }

    function checkClipboard() {
        copiedId = Link.videoId(Clipboard.text)
        // One tap is enough: start a newly copied link, but never the same one twice.
        if (copiedId !== "" && copiedId !== triedId && copiedId !== status.id) start(copiedId)
    }

    initialPage: Component { MainPage { } }
    cover: Component {
        CoverBackground {
            CoverPlaceholder {
                icon.source: "image://theme/icon-l-transfer"
                text: app.busy ? qsTr("Downloading %1 %").arg(app.starting ? 0 : app.status.percent) : qsTr("Download video")
            }
        }
    }
    allowedOrientations: defaultAllowedOrientations

    onApplicationActiveChanged: if (applicationActive) { readStatus(); clipTimer.restart() }
    Component.onCompleted: readStatus()

    Timer { id: clipTimer; interval: 600; onTriggered: app.checkClipboard() }
    Timer { interval: 1000; repeat: true; running: true; onTriggered: app.readStatus() }
    Timer {
        id: startTimer
        property real since
        interval: 15000
        onTriggered: if (app.starting) {
            app.starting = false
            app.startError = qsTr("The download service did not start.")
        }
    }

    DBusInterface {
        id: systemd
        bus: DBus.SessionBus
        service: "org.freedesktop.systemd1"
        path: "/org/freedesktop/systemd1"
        iface: "org.freedesktop.systemd1.Manager"
    }
}
