#!/bin/sh
# Builds QuestionMe.app (and, with --dmg, QuestionMe.dmg) on a Mac with Xcode or the Swift
# command line tools. CI runs it (.github/workflows/mac-app.yml); you can too:
#
#   macos/scripts/build-app.sh --out build            # app for this commit
#   macos/scripts/build-app.sh --out build --dmg      # and the disk image
#
# Options:
#   --version X       the app's version (default: pyproject.toml's)
#   --install-ref R   what the app installs: a release tag or a commit (default: this commit)
#   --out DIR         where QuestionMe.app goes (default: build)
#   --dmg             also make DIR/QuestionMe.dmg
#
# Signing: ad hoc by default (anyone can build it; macOS asks once before opening it).
# Set MACOS_SIGN_IDENTITY to a "Developer ID Application: ..." identity in your keychain to
# sign for real; notarizing is a separate step (docs/mac-app.md).
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
repo=$(cd "$here/.." && pwd)
version=""
install_ref=""
out="build"
dmg=""
while [ $# -gt 0 ]; do
  case "$1" in
    --version) version="$2"; shift 2 ;;
    --install-ref) install_ref="$2"; shift 2 ;;
    --out) out="$2"; shift 2 ;;
    --dmg) dmg=1; shift ;;
    *) echo "build-app: unknown option $1" >&2; exit 2 ;;
  esac
done

engine=$(sed -n 's/^version = "\(.*\)"$/\1/p' "$repo/pyproject.toml" | head -n 1)
[ -n "$engine" ] || { echo "build-app: no version in pyproject.toml" >&2; exit 1; }
version="${version:-$engine}"
version="${version#v}"
install_ref="${install_ref:-$(git -C "$repo" rev-parse HEAD)}"
case "$install_ref" in
  *[!A-Za-z0-9._/-]*) echo "build-app: unexpected characters in --install-ref" >&2; exit 2 ;;
esac
# CFBundleVersion: the release number too (CI clones one commit, so a commit count
# would always be 1).
build_number="$version"

mkdir -p "$out"
out=$(cd "$out" && pwd)
app="$out/QuestionMe.app"

echo "build-app: building QuestionMe $version (installs $install_ref)"
(cd "$here" && swift build -c release --arch arm64 --arch x86_64)
bin_dir=$(cd "$here" && swift build -c release --arch arm64 --arch x86_64 --show-bin-path)

rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp "$bin_dir/QuestionMe" "$app/Contents/MacOS/QuestionMe"
sed -e "s|@VERSION@|$version|" -e "s|@BUILD@|$build_number|" \
    -e "s|@ENGINE_VERSION@|$engine|" -e "s|@INSTALL_REF@|$install_ref|" \
    "$here/Resources/Info.plist.in" > "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist" >/dev/null
cp "$repo/install.sh" "$app/Contents/Resources/install.sh"

# The icon: every size macOS asks for, from the one 1024 px picture.
iconset="$out/AppIcon.iconset"
rm -rf "$iconset"
mkdir -p "$iconset"
for size in 16 32 128 256 512; do
  sips -z "$size" "$size" "$here/Resources/AppIcon.png" --out "$iconset/icon_${size}x${size}.png" >/dev/null
  double=$((size * 2))
  sips -z "$double" "$double" "$here/Resources/AppIcon.png" --out "$iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$iconset" -o "$app/Contents/Resources/AppIcon.icns"
rm -rf "$iconset"

identity="${MACOS_SIGN_IDENTITY:--}"
if [ "$identity" = "-" ]; then
  codesign --force --sign - "$app"
else
  codesign --force --sign "$identity" --options runtime --timestamp "$app"
fi
codesign --verify --strict --verbose=2 "$app"
echo "build-app: $app"

if [ -n "$dmg" ]; then
  stage="$out/dmg"
  rm -rf "$stage" "$out/QuestionMe.dmg"
  mkdir -p "$stage"
  cp -R "$app" "$stage/"
  ln -s /Applications "$stage/Applications"
  # The size is given, and the image is mounted once before it counts: left to guess the
  # size from the folder, hdiutil on macOS 26 made an image that would not open ("attach
  # failed - corrupt image") for some app sizes. HFS+ first (as every release so far),
  # APFS if HFS+ still fails.
  size_mb=$(( $(du -sk "$stage" | cut -f1) / 1024 + 32 ))
  check="$out/dmg-check"
  made=""
  for fs in HFS+ APFS; do
    rm -f "$out/QuestionMe.dmg"
    rm -rf "$check"
    mkdir -p "$check"
    if hdiutil create -volname "QuestionMe" -srcfolder "$stage" -fs "$fs" -format UDZO \
        -size "${size_mb}m" -ov "$out/QuestionMe.dmg" >/dev/null \
      && hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$check" \
        "$out/QuestionMe.dmg" >/dev/null; then
      hdiutil detach "$check" >/dev/null || hdiutil detach -force "$check" >/dev/null
      made="$fs"
      break
    fi
    echo "build-app: the $fs disk image did not open; trying again" >&2
  done
  rm -rf "$stage" "$check"
  [ -n "$made" ] || { echo "build-app: could not make a disk image that opens" >&2; exit 1; }
  echo "build-app: disk image ($made, ${size_mb} MB before compression)"
  if [ "$identity" != "-" ]; then
    codesign --force --sign "$identity" --timestamp "$out/QuestionMe.dmg"
  fi
  echo "build-app: $out/QuestionMe.dmg"
fi
