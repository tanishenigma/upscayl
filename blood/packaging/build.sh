#!/usr/bin/env bash
# Build packaging/dist: the AppDir tree, a tarball, a .deb, and an AppImage if
# appimagetool is already installed. Downloads and installs nothing.
# Env: OPT=<level> (default 1: Clang 23.1.5 miscompiles at -O2/-O3); BINARY=<path> skips compiling; SOURCE_DATE_EPOCH is honoured by tar.
set -euo pipefail
pkg="$(cd "$(dirname "$0")" && pwd)"
blood_dir="$(dirname "$pkg")"
repo="$(dirname "$blood_dir")"
dist="$pkg/dist"
version="$(sed -n 's/^ *version: "\(.*\)"/\1/p' "$blood_dir/app/package.blood")"
arch="$(uname -m)"
[ "$arch" = x86_64 ] || { echo "only x86_64: upscayl-bin is x86_64" >&2; exit 1; }
name="upscayl-blood-$version-linux-$arch"
app="$dist/$name"
lib="$app/usr/lib/upscayl-blood"
share="$app/usr/share"
id=org.upscayl.UpscaylBlood

. "$blood_dir/env.sh"
export BLOOD_CC="$pkg/cc"
# blood refuses a cache inside the checkout.
export XDG_CACHE_HOME="${BUILD_CACHE:-$HOME/.cache/upscayl-blood-build}"

rm -rf -- "$app"
mkdir -p "$lib/lib" "$lib/resources/linux/bin" "$app/usr/bin" "$share/applications" \
    "$share/metainfo" "$share/licenses/upscayl-blood" "$share/upscayl-blood/fonts" "$XDG_CACHE_HOME"

if [ -n "${BINARY:-}" ]; then
    cp -- "$BINARY" "$lib/upscayl-blood"
else
    (cd "$blood_dir" && blood build app/main.blood --release --opt "${OPT:-1}" -o "$lib/upscayl-blood")
fi
chmod 755 "$lib/upscayl-blood"

install -m644 "$WGPU_PREFIX/lib/libwgpu_native.so" "$lib/lib/"
install -m755 "$repo/resources/linux/bin/upscayl-bin" "$lib/resources/linux/bin/"
cp -r "$repo/resources/models" "$lib/resources/models"
# Translations and model preview pictures, read from UPSCAYL_ROOT at run time.
mkdir -p "$lib/renderer/public"
cp -r "$repo/renderer/locales" "$lib/renderer/locales"
cp -r "$repo/renderer/public/model-comparison" "$lib/renderer/public/model-comparison"
install -m644 "$blood_dir/app/icons/LICENSE.lucide" "$share/licenses/upscayl-blood/"
install -m755 "$pkg/AppRun" "$app/AppRun"
install -m755 "$pkg/AppRun" "$app/usr/bin/upscayl-blood"

# The UI currently resolves fonts through fontconfig; Poppins is carried along.
install -m644 "$repo"/renderer/fonts/poppins/*.ttf "$share/upscayl-blood/fonts/"

for size in 16 32 48 64 128 256 512; do
    d="$share/icons/hicolor/${size}x$size/apps"
    mkdir -p "$d"
    if [ -f "$repo/resources/icons/${size}x$size.png" ]; then
        install -m644 "$repo/resources/icons/${size}x$size.png" "$d/$id.png"
    elif command -v magick >/dev/null; then
        magick "$repo/resources/icons/512x512.png" -resize "${size}x$size" "$d/$id.png"
    else
        rmdir "$d"
    fi
done
cp "$share/icons/hicolor/256x256/apps/$id.png" "$app/$id.png" 2>/dev/null ||
    cp "$repo/resources/icons/512x512.png" "$app/$id.png"
ln -s "$id.png" "$app/.DirIcon"

install -m644 "$pkg/$id.desktop" "$share/applications/"
install -m644 "$pkg/$id.desktop" "$app/"
install -m644 "$pkg/$id.metainfo.xml" "$share/metainfo/"
install -m644 "$repo/LICENSE" "$repo/Real-ESRGAN_LICENSE.txt" "$share/licenses/upscayl-blood/"
install -m644 "$blood_dir"/vendor/{LICENSE,THIRD-PARTY-NOTICES.md,UNICODE-LICENSE.txt} "$share/licenses/upscayl-blood/"
install -m755 "$pkg/install.sh" "$app/install.sh"

command -v desktop-file-validate >/dev/null && desktop-file-validate "$app/$id.desktop"

tar -C "$dist" --owner=0 --group=0 --sort=name -cf - "$name" | zstd -q -f -o "$dist/$name.tar.zst"

# .deb with ar + tar, so dpkg-deb is not needed.
deb="$dist/deb-root"
rm -rf -- "$deb"
mkdir -p "$deb/control" "$deb/data"
cp -a "$app/usr" "$deb/data/usr"
sed -e "s/@VERSION@/$version/" -e "s/@SIZE@/$(du -sk "$deb/data" | cut -f1)/" "$pkg/deb/control.in" > "$deb/control/control"
tar -C "$deb/control" --owner=0 --group=0 -czf "$deb/control.tar.gz" ./control
tar -C "$deb/data" --owner=0 --group=0 --sort=name -cJf "$deb/data.tar.xz" ./usr
echo 2.0 > "$deb/debian-binary"
rm -f -- "$dist/upscayl-blood_${version}_amd64.deb"
(cd "$deb" && ar rc "$dist/upscayl-blood_${version}_amd64.deb" debian-binary control.tar.gz data.tar.xz)
rm -rf -- "$deb"

if command -v appimagetool >/dev/null; then
    ARCH="$arch" appimagetool "$app" "$dist/$name.AppImage"
else
    echo "appimagetool not found: AppDir is ready at $app"
fi
ls -lh "$dist"
