#!/usr/bin/env bash
set -eu

case ${1:-} in
    lock)
        swaync-client -cp -sw || :
        exec /usr/libexec/eku-mango/lock
        ;;
esac

exec python3 "${BASH_SOURCE[0]%/*}/power-confirmation.py" "$@"
