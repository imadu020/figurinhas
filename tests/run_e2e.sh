#!/bin/bash
# Roda o e2e do criador + o e2e de rascunhos no Chromium headless via CDP.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
node "$HERE/e2e.mjs"
node "$HERE/drafts_e2e.mjs"
node "$HERE/features_e2e.mjs"
