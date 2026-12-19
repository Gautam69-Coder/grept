#!/usr/bin/env bash
set -euo pipefail

VERSION="1.0.0"
WORK_DIR="${WORK_DIR:-/work}"
TOPDIR="$(mktemp -d)"
trap 'rm -rf "$TOPDIR"' EXIT

mkdir -p "$TOPDIR"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}

STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$TOPDIR" "$STAGE_DIR"' EXIT

mkdir -p "$STAGE_DIR/grept-${VERSION}/cli"
cp "$WORK_DIR/cli/grept.py" "$STAGE_DIR/grept-${VERSION}/cli/grept.py"
cp "$WORK_DIR/README.md" "$STAGE_DIR/grept-${VERSION}/README.md"

sed -i 's/\r$//' "$STAGE_DIR/grept-${VERSION}/cli/grept.py"

tar -C "$STAGE_DIR" -czf "$TOPDIR/SOURCES/grept-${VERSION}.tar.gz" "grept-${VERSION}"
cp "$WORK_DIR/packaging/rpm/grept.spec" "$TOPDIR/SPECS/grept.spec"
sed -i 's/\r$//' "$TOPDIR/SPECS/grept.spec"

rpmbuild --define "_topdir $TOPDIR" -bb "$TOPDIR/SPECS/grept.spec"

mkdir -p "$WORK_DIR/rpm"
cp "$TOPDIR/RPMS/noarch/grept-${VERSION}-1.noarch.rpm" "$WORK_DIR/rpm/grept.rpm"
echo "Built $WORK_DIR/rpm/grept.rpm successfully."
