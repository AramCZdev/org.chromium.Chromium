#!/bin/bash
# Launch the precompiled Chromium binary inside the Flatpak sandbox.
# Chromium's own SUID sandbox cannot run inside Flatpak; the Flatpak sandbox
# provides isolation instead.
exec /app/chromium/chrome --no-sandbox "$@"
