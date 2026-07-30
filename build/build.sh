#!/usr/bin/env bash
#
# Compile shortcut/assistant.cherri into an unsigned Shortcut file.
#
#   ./build/build.sh
#
# Needs Go (for the Cherri compiler) and Python 3 (for validation). Both are
# only needed to *build*; installing the result on the phone needs neither.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

SRC="shortcut/assistant.cherri"
OUT="shortcut/Atlas.shortcut"

# Cherri names its output after `#define name`, and appends _unsigned when
# signing is skipped.
CHERRI_OUT="shortcut/Atlas_unsigned.shortcut"

# ---------------------------------------------------------------------------
# Toolchain
# ---------------------------------------------------------------------------

if ! command -v go >/dev/null 2>&1; then
    echo "error: Go is not installed. Cherri is a Go program." >&2
    echo "       https://go.dev/dl/" >&2
    exit 1
fi

export PATH="$PATH:$(go env GOPATH)/bin"

if ! command -v cherri >/dev/null 2>&1; then
    echo "==> Installing the Cherri compiler"
    go install github.com/electrikmilk/cherri@latest
fi

echo "==> cherri $(cherri --version --no-ansi 2>&1 | head -1)"

# ---------------------------------------------------------------------------
# Compile
# ---------------------------------------------------------------------------

echo "==> Compiling $SRC"

# --skip-sign because signing a Shortcut requires Apple's signing service or a
# Mac. See docs/TROUBLESHOOTING.md for what to do if iOS refuses the unsigned
# file on import.
cherri "$SRC" --skip-sign --no-ansi

if [[ ! -f "$CHERRI_OUT" ]]; then
    echo "error: expected $CHERRI_OUT, but the compiler produced nothing" >&2
    exit 1
fi

mv -f "$CHERRI_OUT" "$OUT"
echo "==> Wrote $OUT ($(wc -c < "$OUT") bytes)"

# ---------------------------------------------------------------------------
# Keep the manual-build template in step with what we just compiled
# ---------------------------------------------------------------------------

echo "==> Regenerating the manual-build request template"
python3 build/gen_template.py

# ---------------------------------------------------------------------------
# Validate
# ---------------------------------------------------------------------------

echo "==> Validating"
python3 build/validate.py

echo
echo "Done. Next: get the file onto your iPhone and import it."
echo "See README.md, or shortcut/BUILD_GUIDE.md if the import is refused."
