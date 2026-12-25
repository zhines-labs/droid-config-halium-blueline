Name:       download-video
Summary:    Save a copied YouTube link into Videos
Version:    1.0
Release:    3
License:    MIT
BuildArch:  noarch
Requires:   sailfishsilica-qt5
Requires:   libsailfishapp
Requires:   nemo-qml-plugin-dbus-qt5
Requires:   python3-base
Requires:   python3-dbus
Requires:   ffmpeg-tools

%description
Downloads the YouTube link on the clipboard with yt-dlp and joins picture and
sound into one MP4 file. Needs /usr/bin/yt-dlp, which is installed by hand.

%install
install -Dm755 fetch.py %{buildroot}%{_libexecdir}/download-video/fetch.py
install -Dm644 download-video@.service %{buildroot}%{_userunitdir}/download-video@.service
install -Dm644 download-video.desktop %{buildroot}%{_datadir}/applications/download-video.desktop
mkdir -p %{buildroot}%{_datadir}/download-video
cp -r qml %{buildroot}%{_datadir}/download-video/
for s in 86 108 128 172; do
  install -Dm644 icons/$s.png %{buildroot}%{_datadir}/icons/hicolor/${s}x${s}/apps/download-video.png
done

%files
%defattr(-,root,root,-)
%{_libexecdir}/download-video
%{_userunitdir}/download-video@.service
%{_datadir}/applications/download-video.desktop
%{_datadir}/download-video
%{_datadir}/icons/hicolor/*/apps/download-video.png
