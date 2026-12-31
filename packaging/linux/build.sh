#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
version=$(awk '/^Version:/{print $2}' packaging/deb/DEBIAN/control)
name="ZedyKeys-$version-Linux-x86_64"
mkdir -p release
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export QT_QPA_PLATFORM=offscreen OMP_NUM_THREADS=1
make deb
cp "dist/ZedyKeys-$version.deb" "release/ZedyKeys-$version-Linux-amd64.deb"
dpkg-deb -x "dist/ZedyKeys-$version.deb" "$work/deb"
[[ $(/usr/bin/python3 -B "$work/deb/usr/share/zedykeys/main.py" --version) == "ZedyKeys $version" ]]
/usr/bin/python3 -B "$work/deb/usr/share/zedykeys/main.py" --self-test
python -m PyInstaller --clean --noconfirm --onedir --name ZedyKeys \
  --add-data 'src/zedykeys/rtc.js:src/zedykeys' \
  --add-data 'src/zedykeys/*.txt:src/zedykeys' \
  --add-data 'src/zedykeys/patterns.json:src/zedykeys' \
  --add-data 'src/pixmaps:src/pixmaps' \
  --add-data 'packaging/windows/sound:packaging/windows/sound' \
  --add-data 'packaging/windows/fonts:packaging/windows/fonts' \
  --add-data '/usr/share/doc/libsdl2-2.0-0/copyright:licenses/SDL2' \
  --add-binary '/usr/lib/x86_64-linux-gnu/libSDL2-2.0.so.0:.' \
  --add-binary 'src/zedykeys/libzedy_audio.so:src/zedykeys' src/zedykeys/main.py
[[ $(dist/ZedyKeys/ZedyKeys --version) == "ZedyKeys $version" ]]
cp docs/licensing.md dist/ZedyKeys/THIRD-PARTY-NOTICES.md
cp LICENSE dist/ZedyKeys/
python packaging/collect_notices.py dist/ZedyKeys/licenses
dist/ZedyKeys/ZedyKeys --self-test

desktop=packaging/deb/usr/share/applications/zedykeys.desktop
icon=src/pixmaps/zedykeys.svg
root="$work/rpmroot"
mkdir -p "$root"/{opt,usr/bin,usr/share/applications,usr/share/pixmaps}
cp -a dist/ZedyKeys "$root/opt/"
ln -s /opt/ZedyKeys/ZedyKeys "$root/usr/bin/zedykeys"
cp "$desktop" "$root/usr/share/applications/"
cp "$icon" "$root/usr/share/pixmaps/"
sed "s/@VERSION@/$version/g" packaging/linux/rpm.spec.in > "$work/package.spec"
rpmbuild -bb --define "_topdir $work/rpmbuild" --define "payload $root" "$work/package.spec"
cp "$work"/rpmbuild/RPMS/x86_64/*.rpm "release/$name.rpm"
rpm -K "release/$name.rpm"
mkdir "$work/check"
rpm2cpio "release/$name.rpm" | (cd "$work/check" && cpio -idm --quiet)
"$work/check/opt/ZedyKeys/ZedyKeys" --self-test

app="$work/AppDir"
mkdir -p "$app/usr/bin"
cp -a dist/ZedyKeys/. "$app/usr/bin/"
ln -s ZedyKeys "$app/usr/bin/zedykeys"
cp "$icon" "$desktop" "$app/"
ln -s zedykeys.svg "$app/.DirIcon"
cat > "$app/AppRun" <<'RUN'
#!/bin/sh
exec "$(dirname "$0")/usr/bin/ZedyKeys" "$@"
RUN
chmod 755 "$app/AppRun"

repo=AppImage/type2-runtime
digest=$(gh api "repos/$repo/releases/tags/continuous" --jq '.assets[] | select(.name=="runtime-x86_64") | .digest')
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
gh release download continuous --repo "$repo" -p runtime-x86_64 -D "$work"
echo "${digest#sha256:}  $work/runtime-x86_64" | sha256sum --check
mksquashfs "$app" "$work/app.sfs" -noappend -all-root -comp gzip -no-progress
image="$PWD/release/$name.AppImage"
cat "$work/runtime-x86_64" "$work/app.sfs" > "$image"
chmod +x "$image"
(cd "$work" && "$image" --appimage-extract >/dev/null && ./squashfs-root/AppRun --self-test)
