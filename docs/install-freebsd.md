# FreeBSD Installation Guide

This guide explains how to install Era on FreeBSD as a system-wide tool, following Unix filesystem conventions.

## Standard FreeBSD Installation Layout

Era follows the FreeBSD/Unix filesystem hierarchy:

- **Binary**: `/usr/local/bin/erac`
- **Runtime Library**: `/usr/local/lib/era/` (backstage.c, backstage.h, gc.c, gc.h)
- **Python Package**: `/usr/local/lib/python3.x/site-packages/erac/`
- **Documentation**: `/usr/local/share/doc/era/`
- **Man Pages**: `/usr/local/man/man1/erac.1`

## Quick Install

```bash
# Install prerequisites
pkg install python3 gcc

# Clone or download Era
cd /usr/local/src
git clone https://github.com/your-username/erac.git
cd erac

# Run installation script
sudo ./scripts/install-freebsd.sh
```

## Manual Installation

### 1. Install Dependencies

```bash
pkg install python39 gcc
```

### 2. Install Python Package

```bash
cd /path/to/erac
pip3.9 install --target /usr/local/lib/python3.9/site-packages .
```

### 3. Install Runtime Library

```bash
# Create runtime directory
sudo mkdir -p /usr/local/lib/era

# Copy runtime files
sudo cp erac/runtime/backstage.c /usr/local/lib/era/
sudo cp erac/runtime/backstage.h /usr/local/lib/era/
sudo cp erac/runtime/gc.c /usr/local/lib/era/
sudo cp erac/runtime/gc.h /usr/local/lib/era/

# Compile runtime library (optional, for faster compilation)
cd /usr/local/lib/era
gcc -c -fPIC -O2 backstage.c gc.c
```

### 4. Install the compiler

Install the `erac` package (it ships the same runtime files inside the package, which is where the compiler looks for them):

```bash
sudo python3 -m pip install .
erac --version
```

The script `scripts/install-freebsd.sh` automates all of the above.

### 5. Install Documentation

```bash
sudo mkdir -p /usr/local/share/doc/era
sudo cp README.md /usr/local/share/doc/era/
sudo cp docs/*.md /usr/local/share/doc/era/
```

### 6. Install Man Page

```bash
sudo mkdir -p /usr/local/man/man1
sudo cp docs/erac.1 /usr/local/man/man1/
sudo mandoc /usr/local/man/man1/erac.1
```

## Verification

```bash
# Check installation
which erac
# Should output: /usr/local/bin/erac

# Test compiler
erac --help

# Compile a test program
echo 'use Backstage.
@declarations {
    - track void(main) -> int.
}
era Test {
    track void(main) -> int {
        [Backstage sing: "Hello from FreeBSD!"].
        return 0.
    }
}' > /tmp/test.era

erac /tmp/test.era -o /tmp/test
/tmp/test
```

## Uninstallation

```bash
# Remove binary
sudo rm /usr/local/bin/erac

# Remove runtime library
sudo rm -rf /usr/local/lib/era

# Remove Python package
sudo rm -rf /usr/local/lib/python3.9/site-packages/erac

# Remove documentation
sudo rm -rf /usr/local/share/doc/era

# Remove man page
sudo rm /usr/local/man/man1/erac.1
```

## Notes

- **Why /usr/local/bin instead of /usr/bin?**
  - `/usr/bin` is for the base FreeBSD system
  - `/usr/local/bin` is for third-party packages (managed by pkg)
  - This follows FreeBSD conventions

- **Python Path**:
  - FreeBSD uses `/usr/local/bin/python3.x` for Python
  - Ensure the shebang in `/usr/local/bin/erac` points to the correct Python version

- **GCC**:
  - FreeBSD includes Clang by default, but GCC may be needed for some C code
  - Install with: `pkg install gcc`

## System Integration

After installation, Era integrates with FreeBSD like other system tools:

- Available in PATH automatically
- Can be used anywhere in the filesystem
- Follows FreeBSD package conventions
- Compatible with pkg management system
