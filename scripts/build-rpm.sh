#!/usr/bin/env bash
set -euo pipefail

VERSION="1.0.1"
WORK_DIR="${WORK_DIR:-/work}"
TOPDIR="$(mktemp -d)"
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$TOPDIR" "$STAGE_DIR"' EXIT

mkdir -p "$TOPDIR"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}

mkdir -p "$STAGE_DIR/grept-${VERSION}/cli"
cp "$WORK_DIR/cli/grept.py" "$STAGE_DIR/grept-${VERSION}/cli/grept.py"
cp "$WORK_DIR/README.md" "$STAGE_DIR/grept-${VERSION}/README.md"
sed -i 's/\r$//' "$STAGE_DIR/grept-${VERSION}/cli/grept.py"

tar -C "$STAGE_DIR" -czf "$TOPDIR/SOURCES/grept-${VERSION}.tar.gz" "grept-${VERSION}"
cp "$WORK_DIR/packaging/yum/grept.repo" "$TOPDIR/SOURCES/grept.repo"
sed -i 's/\r$//' "$TOPDIR/SOURCES/grept.repo"

cp "$WORK_DIR/packaging/rpm/grept.spec" "$TOPDIR/SPECS/grept.spec"
cp "$WORK_DIR/packaging/rpm/grept-release.spec" "$TOPDIR/SPECS/grept-release.spec"
sed -i 's/\r$//' "$TOPDIR/SPECS/grept.spec" "$TOPDIR/SPECS/grept-release.spec"

rpmbuild --define "_topdir $TOPDIR" -bb "$TOPDIR/SPECS/grept.spec"
rpmbuild --define "_topdir $TOPDIR" -bb "$TOPDIR/SPECS/grept-release.spec"

mkdir -p "$WORK_DIR/rpm" "$WORK_DIR/yum"
rm -f "$WORK_DIR/yum/"*.rpm
rm -rf "$WORK_DIR/yum/repodata"

cp "$TOPDIR/RPMS/noarch/grept-${VERSION}-1.noarch.rpm" "$WORK_DIR/rpm/grept.rpm"
cp "$TOPDIR/RPMS/noarch/grept-${VERSION}-1.noarch.rpm" "$WORK_DIR/yum/grept-${VERSION}-1.noarch.rpm"
cp "$TOPDIR/RPMS/noarch/grept-release-${VERSION}-1.noarch.rpm" "$WORK_DIR/rpm/repo.rpm"

createrepo_c "$WORK_DIR/yum"
echo "Built rpm/grept.rpm, rpm/repo.rpm, and yum/ repository successfully."
