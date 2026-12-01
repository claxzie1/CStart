#!/bin/sh
set -eu

if ! command -v cmake >/dev/null 2>&1; then
    printf '%s\n' 'CMake was not found on PATH. Install CMake 3.24 or newer and reopen your terminal.' >&2
    exit 1
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec cmake -P "$script_dir/check-setup.cmake"
