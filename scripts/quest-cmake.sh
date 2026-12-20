#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# Work around the openxr-sys 0.14 Android install-directory defaults.
# Only configure invocations targeting the OpenXR SDK are changed.
set -eu
: "${OPENOMSI_REAL_CMAKE:?Set the real CMake path before calling this wrapper}"
case "${1:-}" in
    */openxr-sys-*/OpenXR-SDK)
        exec "$OPENOMSI_REAL_CMAKE" "$@" \
            -DCMAKE_INSTALL_INCLUDEDIR:STRING=include \
            -DCMAKE_INSTALL_BINDIR:STRING=bin \
            -DCMAKE_INSTALL_DATAROOTDIR:STRING=share \
            -DCMAKE_INSTALL_SYSCONFDIR:STRING=etc
        ;;
esac
exec "$OPENOMSI_REAL_CMAKE" "$@"
