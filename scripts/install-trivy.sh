#!/usr/bin/env bash
set -euo pipefail

version="0.77.0"
archive="trivy_${version}_Linux-64bit.tar.gz"
download_dir="${RUNNER_TEMP:-/tmp}/devsecops-tools"
install_dir="${RUNNER_TEMP:-/tmp}/devsecops-tools/bin"
release_url="https://github.com/aquasecurity/trivy/releases/download/v${version}"

mkdir -p "$download_dir" "$install_dir"
curl --fail --location --silent --show-error \
  "$release_url/trivy_${version}_checksums.txt" \
  --output "$download_dir/trivy_checksums.txt"
curl --fail --location --silent --show-error \
  "$release_url/$archive" \
  --output "$download_dir/$archive"
grep "  $archive$" "$download_dir/trivy_checksums.txt" \
  | (cd "$download_dir" && sha256sum --check --status)
tar -xzf "$download_dir/$archive" -C "$download_dir" trivy
install -m 0755 "$download_dir/trivy" "$install_dir/trivy"
echo "$install_dir" >> "$GITHUB_PATH"
