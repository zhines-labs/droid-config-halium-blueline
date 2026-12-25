.pragma library
// The 11-character id of a YouTube link, or "" when the text is not one.
function videoId(text) {
    var t = String(text || "").trim()
    var m = t.match(/^(?:https?:\/\/)?(?:www\.|m\.|music\.)?(?:youtube\.com\/(?:watch\?(?:[^#\s]*&)?v=|shorts\/|live\/|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])/)
    return m ? m[1] : ""
}
