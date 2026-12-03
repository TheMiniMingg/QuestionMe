#!/usr/bin/env bash
# Install a pinned, checksum-verified gitleaks binary into DEST_DIR.
# Used by .github/workflows/guards.yml. On a Mac, `brew install gitleaks` is
# simpler for day-to-day use.
#
# Usage: tools/install_gitleaks.sh DEST_DIR
set -euo pipefail

VERSION="8.30.1"
dest="${1:?usage: install_gitleaks.sh DEST_DIR}"

os="$(uname -s)"
arch="$(uname -m)"
case "${os}-${arch}" in
  Linux-x86_64)  asset="linux_x64";    sha="551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb" ;;
  Darwin-arm64)  asset="darwin_arm64"; sha="b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5" ;;
  Darwin-x86_64) asset="darwin_x64";   sha="dfe101a4db2255fc85120ac7f3d25e4342c3c20cf749f2c20a18081af1952709" ;;
  *) echo "install_gitleaks.sh: no pinned build for ${os}-${arch}" >&2; exit 1 ;;
esac

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
url="https://github.com/gitleaks/gitleaks/releases/download/v${VERSION}/gitleaks_${VERSION}_${asset}.tar.gz"
curl -sSfL --retry 3 -o "$tmp/gitleaks.tgz" "$url"

if command -v sha256sum >/dev/null 2>&1; then
  actual="$(sha256sum "$tmp/gitleaks.tgz" | cut -d' ' -f1)"
else
  actual="$(shasum -a 256 "$tmp/gitleaks.tgz" | cut -d' ' -f1)"
fi
if [ "$actual" != "$sha" ]; then
  echo "install_gitleaks.sh: checksum mismatch for $url" >&2
  echo "  expected $sha" >&2
  echo "  got      $actual" >&2
  exit 1
fi

mkdir -p "$dest"
tar -xzf "$tmp/gitleaks.tgz" -C "$tmp" gitleaks
install -m 0755 "$tmp/gitleaks" "$dest/gitleaks"
"$dest/gitleaks" version
