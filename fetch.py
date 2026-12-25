#!/usr/bin/python3 -I
"""Download one YouTube video into ~/Videos with yt-dlp.

Started by download-video@<video id>.service. Progress goes to
~/.cache/download-video/status.json (read by the app) and to a notification.
"""
import fcntl, json, os, re, shutil, signal, subprocess, sys, threading, time

HOME = os.path.expanduser("~")
CACHE = os.path.join(HOME, ".cache", "download-video")
STATUS = os.path.join(CACHE, "status.json")
VIDEOS = os.path.join(HOME, "Videos")
APP = "Download video"
# H.264 + AAC plays in hardware on every device; anything else is a last resort.
FORMAT = "bv*[vcodec^=avc1]+ba[acodec^=mp4a]/b[vcodec^=avc1]/bv*+ba/b"
# YouTube sometimes cuts a download off with 403. A new run gets fresh links and
# resumes; the last try uses the segmented stream instead.
SEGMENTED = "bv*[vcodec^=avc1][protocol^=m3u8]+ba[acodec^=mp4a]/" + FORMAT
TRIES = (FORMAT, FORMAT, SEGMENTED)


class Bus:
    """Notifications and staying awake. Neither may break a download."""

    def __init__(self):
        self.note = 0
        self.session = self.mce = None
        try:
            import dbus
            self.dbus = dbus
            self.session = dbus.Interface(dbus.SessionBus().get_object(
                "org.freedesktop.Notifications", "/org/freedesktop/Notifications"),
                "org.freedesktop.Notifications")
            self.mce = dbus.Interface(dbus.SystemBus().get_object(
                "com.nokia.mce", "/com/nokia/mce/request"), "com.nokia.mce.request")
        except Exception as e:
            print("dbus:", e, file=sys.stderr)

    def awake(self, on=True):
        # MCE forgets the request when this connection closes or after a minute.
        try:
            if on:
                self.mce.req_cpu_keepalive_start("download-video")
            else:
                self.mce.req_cpu_keepalive_stop("download-video")
        except Exception as e:
            print("keepalive:", e, file=sys.stderr)

    def notify(self, title, text, progress=None):
        try:
            d = self.dbus
            hints = {"x-nemo-owner": APP}
            if progress is None:
                hints["x-nemo-preview-summary"] = title
                hints["x-nemo-preview-body"] = text
            else:
                hints["x-nemo-progress"] = d.Double(progress)
            self.note = self.session.Notify(APP, d.UInt32(self.note), "download-video",
                                            title, text, d.Array([], signature="s"),
                                            d.Dictionary(hints, signature="sv"), d.Int32(-1))
        except Exception as e:
            print("notify:", e, file=sys.stderr)


class Status:
    def __init__(self, vid):
        self.lock = threading.Lock()
        self.data = dict(id=vid, state="running", title="", percent=0, file="", error="")

    def set(self, **kw):
        with self.lock:
            self.data.update(kw, time=int(time.time()))
            tmp = STATUS + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.data, f)
            os.replace(tmp, STATUS)


def reason(lines):
    """The last yt-dlp error, without its prefix."""
    errors = [l for l in lines if l.startswith("ERROR:")]
    text = errors[-1][6:].strip() if errors else "The download stopped unexpectedly."
    text = re.sub(r"^\[[^\]]+\] (\S{11}: )?", "", text)
    return text[:300]


def main():
    vid = sys.argv[1] if len(sys.argv) == 2 else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
        sys.exit("not a video id")
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(VIDEOS, exist_ok=True)
    lock = open(os.path.join(CACHE, "lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("another download is running")

    status, bus, temp = Status(vid), Bus(), os.path.join(CACHE, "parts")
    shutil.rmtree(temp, ignore_errors=True)
    status.set()
    finished = threading.Event()

    def heartbeat():
        n = 0
        while not finished.wait(3):
            status.set()
            n += 1
            if n % 10 == 0:
                bus.awake()

    bus.awake()
    threading.Thread(target=heartbeat, daemon=True).start()

    def command(fmt):
        return ["/usr/bin/yt-dlp", "--ignore-config", "--no-playlist", "--no-mtime", "--newline",
                "--no-colors", "--socket-timeout", "10", "-f", fmt, "-S", "res:1080",
                "--merge-output-format", "mp4", "-P", VIDEOS, "-P", "temp:" + temp,
                "-o", "%(title).100B [%(id)s].%(ext)s", "--progress", "--no-simulate",
                "--print", "before_dl:@T %(title)s",
                "--print", "after_move:@F %(filepath)s",
                "--progress-template",
                "download:@P %(progress.downloaded_bytes)s %(progress.total_bytes)s "
                "%(progress.total_bytes_estimate)s %(info.vcodec)s",
                "https://www.youtube.com/watch?v=" + vid]

    cancelled, running = [], []

    def stop(*_):
        cancelled.append(1)
        for p in running:
            p.terminate()

    signal.signal(signal.SIGTERM, stop)

    shown = -10
    bus.notify("Downloading video", "Starting", 0)
    for fmt in TRIES:
        if cancelled:
            break
        lines = []
        proc = subprocess.Popen(command(fmt), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        running[:] = [proc]
        if cancelled:
            proc.terminate()
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line.startswith("@T "):
                status.set(title=line[3:])
            elif line.startswith("@F "):
                status.set(file=line[3:])
            elif line.startswith("@P "):
                done, total, guess, codec = (line[3:].split(" ", 3) + ["NA"] * 4)[:4]
                try:
                    part = float(done) / float(total if total not in ("NA", "None") else guess)
                except (ValueError, ZeroDivisionError):
                    continue
                # The picture comes first and is by far the larger part, then the sound.
                pct = int(92 * part) if codec != "none" else int(92 + 6 * part)
                if pct > status.data["percent"]:
                    status.set(percent=pct)
                if pct >= shown + 5:
                    shown = pct
                    bus.notify("Downloading video", status.data["title"], pct / 100)
            else:
                print(line, flush=True)
                lines.append(line)
        code = proc.wait()
        if code == 0 or not re.search(r"HTTP Error 403|timed out|Connection reset|fragment", reason(lines)):
            break
        print("trying again", flush=True)
    finished.set()
    shutil.rmtree(temp, ignore_errors=True)
    done = status.data["file"]
    if cancelled:
        status.set(state="cancelled")
        bus.notify("Download cancelled", status.data["title"])
    elif code == 0 and done and os.path.exists(done):
        status.set(state="done", percent=100)
        bus.notify("Saved in Videos", status.data["title"])
    else:
        status.set(state="failed", error=reason(lines))
        bus.notify("Download failed", status.data["error"])
        code = 1
    bus.awake(False)
    sys.exit(1 if status.data["state"] == "failed" else 0)


if __name__ == "__main__":
    main()
