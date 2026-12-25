# Download video

A small Sailfish OS app that saves a YouTube video from a copied link into `~/Videos`.

I made it because the download button in Microtube did not work on my phone. It works with a link copied from any app.

## Use

1. Copy a YouTube link. In Microtube, open a video, pull down and choose **Copy url**.
2. Open **Download video**. The download starts by itself.
3. You can close the app. The download carries on, and a notification tells you when the video is saved.

The app also has buttons to cancel, try again and play the saved video. It downloads one video at a time.

## Requirements

- Sailfish OS. Tested only on a Pixel 3 with Sailfish OS 5.3.0.27 (aarch64).
- `ffmpeg-tools`, from the Jolla repositories. It is installed as a dependency.
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) at `/usr/bin/yt-dlp`. It is **not** included and is not installed as a dependency.

To install yt-dlp, run this as root on the phone (`devel-su`):

```sh
curl -L -o /usr/bin/yt-dlp https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp
chmod 755 /usr/bin/yt-dlp
```

YouTube changes often. If downloads stop working, update yt-dlp first by running the same commands again.

## Build and install

In a Sailfish OS build environment, from this directory:

```sh
rpmbuild --build-in-place -bb rpm/download-video.spec
```

Copy the RPM to the phone, then install it as root:

```sh
pkcon install-local download-video-1.0-3.noarch.rpm
```

## How it works

| File | Purpose |
|---|---|
| `qml/` | The app: reads the clipboard, starts the download and shows progress |
| `download-video@.service` | systemd user service, one per video ID, so a download outlives the app |
| `fetch.py` | Runs yt-dlp, writes progress and sends notifications |

- It prefers H.264 video with AAC sound, up to 1080p, because phones usually play these in hardware. Other formats are a last resort.
- YouTube sometimes stops a download with "HTTP Error 403". The app then tries up to two more times and resumes where it can.
- Progress is kept in `~/.cache/download-video/status.json`. Partial files are removed when a download ends.

## Limits

- YouTube links only, and no playlists.
- No sign-in, so private or age-restricted videos may not download.
- The app runs without the Sailfish sandbox, because it needs to start a systemd service.

Only download videos you have the right to save.

## License

MIT, as stated in `rpm/download-video.spec`.
