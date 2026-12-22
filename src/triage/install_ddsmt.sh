#!/usr/bin/env bash
# Install ddSMT 2.0.6 into the current Python environment and apply
# ddsmt-lpr.patch (extra string, sort-inference and bit-vector/array rules).
# Use a dedicated venv: this changes the installed ddsmt package in place.
# Usage: src/triage/install_ddsmt.sh
set -euo pipefail
patch_file="$(cd "$(dirname "$0")" && pwd)/ddsmt-lpr.patch"

python3 -m pip install --quiet ddsmt==2.0.6
site="$(python3 -c 'import ddsmt, os; print(os.path.dirname(os.path.dirname(ddsmt.__file__)))')"

# The patch's paths start with ddsmt/, so apply it from the folder holding the package.
if patch -d "$site" -p0 -R --dry-run -s < "$patch_file" >/dev/null 2>&1; then
    echo "ddsmt-lpr.patch already applied in $site/ddsmt"
else
    patch -d "$site" -p0 -s < "$patch_file"
    echo "ddsmt 2.0.6 installed and patched in $site/ddsmt"
fi
