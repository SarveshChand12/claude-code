#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

# ---------- Dependency check ----------
check_deps() {
    local missing=()
    for cmd in nasm grub-mkrescue xorriso; do
        command -v "$cmd" &>/dev/null || missing+=("$cmd")
    done

    if command -v i686-elf-gcc &>/dev/null; then
        info "Cross-compiler: i686-elf-gcc"
    elif command -v gcc &>/dev/null; then
        warn "i686-elf-gcc not found, using host gcc -m32"
        warn "Install with: sudo apt install gcc-multilib  (or build from source)"
    else
        missing+=("gcc")
    fi

    if [[ ${#missing[@]} -gt 0 ]]; then
        error "Missing dependencies: ${missing[*]}"
    fi
}

# ---------- Install helper (Debian/Ubuntu) ----------
install_deps() {
    info "Installing build dependencies..."
    sudo apt-get update -q
    sudo apt-get install -y nasm grub-pc-bin grub-common xorriso \
         qemu-system-x86 gcc-multilib
}

# ---------- Main ----------
case "${1:-build}" in
    install-deps)
        install_deps
        ;;
    build)
        check_deps
        info "Building UnixOS..."
        make all
        info "Kernel built successfully at iso/boot/kernel.elf"
        ;;
    iso)
        check_deps
        info "Building ISO..."
        make iso
        info "ISO created: unixos.iso"
        ;;
    run)
        check_deps
        info "Building and running in QEMU..."
        make iso
        qemu-system-i386 -cdrom unixos.iso -m 256M -serial stdio
        ;;
    virtualbox)
        check_deps
        make iso
        info "ISO ready: $(pwd)/unixos.iso"
        info ""
        info "To run in VirtualBox:"
        info "  1. Create a new VM: Type=Other, Version=Other/Unknown (32-bit)"
        info "  2. Set memory to 256 MB (or more)"
        info "  3. Skip hard disk creation"
        info "  4. Settings -> Storage -> Controller: IDE -> Add optical drive"
        info "  5. Select 'unixos.iso' as the disk image"
        info "  6. Start the VM"
        ;;
    clean)
        make clean
        info "Cleaned."
        ;;
    *)
        echo "Usage: $0 {build|iso|run|virtualbox|install-deps|clean}"
        exit 1
        ;;
esac
