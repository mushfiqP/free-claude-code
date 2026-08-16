#!/bin/sh
set -eu

# Lightweight installer to install the local copy of free-claude-code
# Uses `uv tool install` with a local path package spec so you can install
# directly from your working tree.

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_VERSION="3.14.0"
DRY_RUN=0
voice_nim=0
voice_local=0
voice_all=0
enable_rtk=0
torch_backend=""

show_usage() {
    cat <<'USAGE'
Usage: install_local.sh [options]

Installs the local repository as a uv tool package named `free-claude-code`.

Options:
  --repo PATH        Path to the repository (default: script's parent dir)
  --python VERSION   Python version to request (default: 3.14.0)
  --dry-run          Print commands without running them
  --help             Show this help text
USAGE
}

fail() {
    printf 'error: %s\n' "$*" >&2
    exit 1
}

print_command() {
    printf '+'
    for arg in "$@"; do
        printf ' %s' "$arg"
    done
    printf '\n'
}

parse_args() {
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --repo)
                shift
                [ "$#" -gt 0 ] || fail "--repo requires a path"
                REPO_DIR=$1
                ;;
            --voice-nim)
                voice_nim=1
                ;;
            --voice-local)
                voice_local=1
                ;;
            --voice-all)
                voice_all=1
                ;;
            --rtk)
                enable_rtk=1
                ;;
            --torch-backend)
                shift
                [ "$#" -gt 0 ] || fail "--torch-backend requires a value"
                torch_backend=$1
                ;;
            --python)
                shift
                [ "$#" -gt 0 ] || fail "--python requires a version"
                PYTHON_VERSION=$1
                ;;
            --dry-run)
                DRY_RUN=1
                ;;
            --help|-h)
                show_usage
                exit 0
                ;;
            *)
                show_usage >&2
                fail "unknown option: $1"
                ;;
        esac
        shift
    done
}

assert_no_fcc_processes_running() {
    FCC_COMMANDS="fcc-desktop fcc-server fcc-claude fcc-codex fcc-pi free-claude-code"
    if command -v pgrep >/dev/null 2>&1; then
        for cmd in $FCC_COMMANDS; do
            if pgrep -x "$cmd" >/dev/null 2>&1; then
                fail "Free Claude Code appears to be running (process $cmd). Stop it before installing."
            fi
        done
        return 0
    fi

    # Fallback: rudimentary ps check
    ps -A -o args 2>/dev/null | grep -E "fcc-(server|claude|codex|pi)|fcc-desktop|free-claude-code" >/dev/null && \
        fail "Free Claude Code appears to be running. Stop it before installing."
}

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "$1 is required. Install it first and re-run."
}

main() {
    parse_args "$@"

    printf 'Installing local free-claude-code from: %s\n' "$REPO_DIR"

    assert_no_fcc_processes_running
    require_command uv

    # Build extras like the original installer. Validate torch backend usage.
    include_nim=$voice_nim
    include_local=$voice_local
    if [ "$voice_all" -eq 1 ]; then
        include_nim=1
        include_local=1
    fi
    if [ -n "$torch_backend" ] && [ "$include_local" -ne 1 ]; then
        fail "--torch-backend requires --voice-local or --voice-all"
    fi

    extras=""
    if [ "$include_nim" -eq 1 ] && [ "$include_local" -eq 1 ]; then
        extras="[voice,voice_local]"
    elif [ "$include_nim" -eq 1 ]; then
        extras="[voice]"
    elif [ "$include_local" -eq 1 ]; then
        extras="[voice_local]"
    fi

    # file:// URL must have spaces escaped
    repo_url="file://$(printf '%s' "$REPO_DIR" | sed 's/ /%20/g')"
    spec="free-claude-code${extras} @ ${repo_url}"

    if [ "$DRY_RUN" -eq 1 ]; then
        print_command uv tool install --force --refresh-package free-claude-code --python "$PYTHON_VERSION" "$spec"
        printf '\nDry run complete. No changes made.\n'
        exit 0
    fi

    if [ -n "$torch_backend" ]; then
        print_command uv tool install --force --refresh-package free-claude-code --python "$PYTHON_VERSION" --torch-backend "$torch_backend" "$spec"
        if uv tool install --force --refresh-package free-claude-code --python "$PYTHON_VERSION" --torch-backend "$torch_backend" "$spec"; then
            :
        else
            fail "uv tool install failed"
        fi
    else
        print_command uv tool install --force --refresh-package free-claude-code --python "$PYTHON_VERSION" "$spec"
        if uv tool install --force --refresh-package free-claude-code --python "$PYTHON_VERSION" "$spec"; then
        :
        else
            fail "uv tool install failed"
        fi
    fi

    print_command uv tool update-shell
    uv tool update-shell || true

    print_command uv tool dir --bin
    if tool_bin=$(uv tool dir --bin); then
        :
    else
        fail "Could not determine uv tool bin directory"
    fi

    add_path_entry() {
        [ -n "$1" ] || return 0
        case ":$PATH:" in
            *":$1:") ;;
            *) PATH="$1:$PATH" ;;
        esac
    }

    add_path_entry "$tool_bin"
    export PATH
    hash -r 2>/dev/null || true

    for command_name in fcc-desktop fcc-server fcc-claude fcc-codex fcc-pi; do
        [ -x "$tool_bin/$command_name" ] || fail "Expected $tool_bin/$command_name to exist after installation"
    done

    print_command "$tool_bin/fcc-server" --version
    if ! "$tool_bin/fcc-server" --version; then
        fail "fcc-server verification failed"
    fi

    printf '\nInstalled and verified local free-claude-code.\n'
    printf 'You may want to make this script executable: chmod +x %s\n' "$(basename "$0")"
}

main "$@"
