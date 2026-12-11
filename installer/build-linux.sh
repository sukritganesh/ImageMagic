#!/usr/bin/env bash
set -euo pipefail
umask 022
cd "$(dirname "$0")/.."
version=$(cat VERSION)
out="$PWD/dist"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
name="ImageMagic-Linux-$version"
app="$stage/$name"
mkdir -p "$app/linux" "$app/custom_nodes/imagemagic_studio" "$out"
cp launch_studio.py fetch_gated.py models.json "$app/"
cp linux/{desktop,setup_runtime}.py "$app/linux/"
cp custom_nodes/imagemagic_studio/*.py "$app/custom_nodes/imagemagic_studio/"
cp -r custom_nodes/imagemagic_studio/desktop_ui "$app/custom_nodes/imagemagic_studio/"
cp linux/install.py linux/imagemagic.desktop docs/LINUX-SETUP.md "$app/"
# Normalize archive metadata so local and release checksums can be compared.
epoch=$(git log -1 --format=%ct)
tar --sort=name --mtime="@$epoch" --owner=0 --group=0 --numeric-owner -C "$stage" -czf "$out/$name.tar.gz" "$name"
deb="$stage/deb"
mkdir -p "$deb"/{DEBIAN,usr/bin,usr/lib/imagemagic,usr/share/applications,usr/share/icons/hicolor/scalable/apps}
cp -r "$app"/{linux,custom_nodes,models.json,launch_studio.py,fetch_gated.py} "$deb/usr/lib/imagemagic/"
ln -s ../lib/imagemagic/linux/desktop.py "$deb/usr/bin/imagemagic"
cp linux/imagemagic.desktop "$deb/usr/share/applications/io.github.sukritganesh.ImageMagic.desktop"
cp custom_nodes/imagemagic_studio/desktop_ui/favicon.svg "$deb/usr/share/icons/hicolor/scalable/apps/imagemagic.svg"
cat > "$deb/DEBIAN/control" <<EOF
Package: imagemagic-studio
Version: $version
Architecture: amd64
Maintainer: ImageMagic contributors <noreply@github.com>
Depends: python3 (>= 3.11), python3-venv, python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1, git, curl, zenity, gstreamer1.0-libav, gstreamer1.0-plugins-good
Description: ImageMagic local image and video generation studio
 A GTK desktop gallery and editor powered by ComfyUI with FLUX, Wan and LTX.
EOF
SOURCE_DATE_EPOCH="$epoch" dpkg-deb --root-owner-group --build "$deb" "$out/imagemagic-studio_${version}_amd64.deb"
