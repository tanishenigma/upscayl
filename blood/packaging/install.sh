#!/usr/bin/env bash
# User-level install, no root. Run from the unpacked tarball (or pass its path).
#   ./install.sh [APPDIR]     ./install.sh --uninstall
# PREFIX defaults to ~/.local. Settings in ~/.config/upscayl-blood are never touched.
set -euo pipefail
prefix="${PREFIX:-$HOME/.local}"
id=org.upscayl.UpscaylBlood
lib="$prefix/lib/upscayl-blood"
share="$prefix/share"
[ -n "$prefix" ] || { echo "empty PREFIX" >&2; exit 1; }

remove() {
    rm -rf -- "$lib" "$share/upscayl-blood" "$share/licenses/upscayl-blood"
    rm -f -- "$prefix/bin/upscayl-blood" "$share/applications/$id.desktop" \
        "$share/metainfo/$id.metainfo.xml" "$share"/icons/hicolor/*/apps/"$id.png"
}

if [ "${1:-}" = --uninstall ]; then
    remove
    echo "removed from $prefix"
    exit 0
fi

src="${1:-$(cd "$(dirname "$0")" && pwd)}"
[ -x "$src/usr/lib/upscayl-blood/upscayl-blood" ] || { echo "no app tree at $src (run build.sh, then pass dist/<name>)" >&2; exit 1; }
remove
mkdir -p "$prefix/bin" "$prefix/lib" "$share"
cp -r "$src/usr/lib/upscayl-blood" "$lib"
cp -r "$src/usr/share/." "$share/"
install -m755 "$src/usr/bin/upscayl-blood" "$prefix/bin/"
# Absolute Exec, in case $prefix/bin is not on the desktop session's PATH.
sed -i "s|^Exec=.*|Exec=\"$prefix/bin/upscayl-blood\"|" "$share/applications/$id.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database -q "$share/applications" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$share/icons/hicolor" 2>/dev/null || true
echo "installed to $prefix"
