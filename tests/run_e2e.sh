#!/bin/bash
# Roda o e2e do criador no Chromium headless via CDP.
HERE="$(cd "$(dirname "$0")" && pwd)"
node "$HERE/e2e.mjs"
