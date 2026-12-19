#!/bin/sh
# Era Compiler Installation Script for FreeBSD
# This script installs Era as a system-wide tool following FreeBSD conventions

set -e

# Configuration
INSTALL_DIR="/usr/local"
PYTHON_VERSION="3.9"
PYTHON_BIN="${INSTALL_DIR}/bin/python${PYTHON_VERSION}"
PYTHON_LIB="${INSTALL_DIR}/lib/python${PYTHON_VERSION}"
SITE_PACKAGES="${PYTHON_LIB}/site-packages"
RUNTIME_DIR="${INSTALL_DIR}/lib/era"
DOC_DIR="${INSTALL_DIR}/share/doc/era"
MAN_DIR="${INSTALL_DIR}/man/man1"
BIN_DIR="${INSTALL_DIR}/bin"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "Era Compiler Installation for FreeBSD"
echo "===================================="
echo ""

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo -e "${RED}Error: This script must be run as root (use sudo)${NC}"
    exit 1
fi

# Check for Python
if ! command -v ${PYTHON_BIN} >/dev/null 2>&1; then
    echo -e "${YELLOW}Python ${PYTHON_VERSION} not found. Installing...${NC}"
    pkg install -y python${PYTHON_VERSION}
fi

# Check for GCC
if ! command -v gcc >/dev/null 2>&1; then
    echo -e "${YELLOW}GCC not found. Installing...${NC}"
    pkg install -y gcc
fi

echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Create directories
echo "Creating directories..."
mkdir -p "${RUNTIME_DIR}"
mkdir -p "${DOC_DIR}"
mkdir -p "${MAN_DIR}"
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# Install Python package
echo "Installing Python package..."
pip${PYTHON_VERSION} install --target "${SITE_PACKAGES}" "${SCRIPT_DIR}"
echo -e "${GREEN}✓ Python package installed${NC}"
echo ""

# Install runtime library
echo "Installing runtime library..."
cp "${SCRIPT_DIR}/erac/runtime/backstage.c" "${RUNTIME_DIR}/"
cp "${SCRIPT_DIR}/erac/runtime/backstage.h" "${RUNTIME_DIR}/"
cp "${SCRIPT_DIR}/erac/runtime/gc.c" "${RUNTIME_DIR}/"
cp "${SCRIPT_DIR}/erac/runtime/gc.h" "${RUNTIME_DIR}/"
echo -e "${GREEN}✓ Runtime library installed${NC}"
echo ""

# Compile runtime library (optional, for faster compilation)
echo "Compiling runtime library..."
cd "${RUNTIME_DIR}"
gcc -c -fPIC -O2 backstage.c gc.c 2>/dev/null || echo "Warning: Runtime compilation skipped"
echo -e "${GREEN}✓ Runtime library compiled${NC}"
echo ""

# Install binary
echo "Installing erac binary..."
cat > "${BIN_DIR}/erac" << 'EOF'
#!/usr/local/bin/python3.9
import sys
sys.path.insert(0, '/usr/local/lib/python3.9/site-packages')

if __name__ == "__main__":
    from erac.cli import main
    sys.exit(main())
EOF

chmod +x "${BIN_DIR}/erac"
echo -e "${GREEN}✓ Binary installed to ${BIN_DIR}/erac${NC}"
echo ""

# Install documentation
echo "Installing documentation..."
cp "${SCRIPT_DIR}/README.md" "${DOC_DIR}/"
if [ -d "${SCRIPT_DIR}/docs" ]; then
    cp "${SCRIPT_DIR}/docs"/*.md "${DOC_DIR}/" 2>/dev/null || true
fi
echo -e "${GREEN}✓ Documentation installed${NC}"
echo ""

# Create man page
echo "Creating man page..."
cat > "${MAN_DIR}/erac.1" << 'EOF'
.Dd April 2026
.Dt ERAC 1
.Os
.Sh NAME
.Nm erac
.Nd Era programming language compiler
.Sh SYNOPSIS
.Nm
.Op Fl -h
.Op Fl -o Ar output
.Op Fl -transpile-only
.Op Fl -cc Ar compiler
.Ar file.era
.Sh DESCRIPTION
The
.Nm
compiler transpiles Era programming language source code to C code,
which is then compiled to an executable.
.Pp
Era is a Swift/Taylor Swift-inspired programming language with static
typing, garbage collection, and a clean syntax.
.Sh OPTIONS
.Bl -tag -width indent
.It Fl -h , -help
Show help message and exit.
.It Fl -o Ar output
Specify output filename.
.It Fl -transpile-only
Only transpile to C without compiling.
.It Fl -cc Ar compiler
Use specified C compiler (default: gcc).
.El
.Sh EXAMPLES
Compile and run an Era program:
.Dl $ erac hello.era -o hello
.Dl $ ./hello
Transpile only:
.Dl $ erac program.era --transpile-only
.Sh FILES
.Bl -tag -width indent
.It Pa /usr/local/lib/era/
Runtime library files.
.It Pa /usr/local/share/doc/era/
Documentation.
.El
.Sh SEE ALSO
The Era programming language documentation at
.Pa /usr/local/share/doc/era/
.Sh AUTHORS
Era was created by Zohaib.
EOF

mandoc -T man "${MAN_DIR}/erac.1" > /dev/null 2>&1 || echo "Warning: man page may need mandoc"
echo -e "${GREEN}✓ Man page installed${NC}"
echo ""

# Verification
echo "Verifying installation..."
if command -v erac >/dev/null 2>&1; then
    echo -e "${GREEN}✓ erac is available in PATH${NC}"
else
    echo -e "${RED}✗ erac not found in PATH${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Era installation complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "Installation locations:"
echo "  Binary:      ${BIN_DIR}/erac"
echo "  Runtime:     ${RUNTIME_DIR}"
echo "  Python pkg:  ${SITE_PACKAGES}"
echo "  Docs:        ${DOC_DIR}"
echo "  Man page:    ${MAN_DIR}/erac.1"
echo ""
echo "Try running:"
echo "  erac --help"
echo "  man erac"
echo ""
