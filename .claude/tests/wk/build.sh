#!/bin/sh
# sh build.sh <the file to make>: builds wkprobe.swift with the swiftc of the Command Line Tools. Nothing is written beside the source.
# An update of the tools can leave a second module map of SwiftBridging behind ("redefinition of module"): if both are there, the old one is hidden from the compiler, not from the disk.
set -e
here=$(cd "$(dirname "$0")" && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
d=$(xcode-select -p)/usr/include/swift
out=$1; set --
if [ -f "$d/module.modulemap" ] && [ -f "$d/bridging.modulemap" ]; then
  : > "$t/empty"
  printf '{"version":0,"case-sensitive":"false","roots":[{"type":"file","name":"%s","external-contents":"%s"}]}' "$d/module.modulemap" "$t/empty" > "$t/o.yaml"
  set -- -vfsoverlay "$t/o.yaml" -Xcc -ivfsoverlay -Xcc "$t/o.yaml"
fi
swiftc -O "$@" -module-cache-path "$t/cache" -o "$out" "$here/wkprobe.swift"
