#!/usr/bin/env bash
# Fetch the exact Linux release archives used in CI into the ignored build tree.
set -euo pipefail
[[ "$(uname -sm)" == "Linux x86_64" ]] || { echo "Use the native release for your OS." >&2; exit 1; }
mkdir -p dist/tools
install_release() {
    local repo=$1 tag=$2 version=$3 tool=$4 checksum=$5
    local file="$tool-$version-x86_64-unknown-linux-gnu.tar.gz"
    local archive="dist/tools/$file"
    curl --disable --fail --silent --show-error --location --retry 2 --max-time 120 \
        --proto '=https' --proto-redir '=https' \
        "https://github.com/$repo/releases/download/$tag/$file" --output "$archive"
    echo "$checksum  $archive" | sha256sum --check -
    tar --extract --gzip --file "$archive" --directory dist/tools --strip-components=1 \
        --no-same-owner --wildcards "*/$tool"
    "dist/tools/$tool" --version
}
install_release fonttools/fontspector fontspector-v1.9.3 1.9.3 fontspector \
    4e2c04c91ed9961786e038dca51ce793ab730596255807eeb13e8fa55ac3ca52
install_release googlefonts/diffenator3 v1.1.4 1.1.4 diffenator3 \
    9b4ca93f09bfb84ba8794a1db0ec26572f9e745e21566534a8489c005df4e53a
