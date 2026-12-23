#!/usr/bin/env bash
set -euo pipefail

version="8.30.1"
archive="gitleaks_${version}_linux_x64.tar.gz"
expected_sha256="551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"
download_dir="${RUNNER_TEMP:-/tmp}/devsecops-tools"
install_dir="${RUNNER_TEMP:-/tmp}/devsecops-tools/bin"

mkdir -p "$download_dir" "$install_dir"
curl --fail --location --silent --show-error \
  "https://github.com/gitleaks/gitleaks/releases/download/v${version}/${archive}" \
  --output "$download_dir/$archive"
echo "$expected_sha256  $download_dir/$archive" | sha256sum --check --status
tar -xzf "$download_dir/$archive" -C "$download_dir" gitleaks
install -m 0755 "$download_dir/gitleaks" "$install_dir/gitleaks"
echo "$install_dir" >> "$GITHUB_PATH"
