#!/usr/bin/env bash
# Deploys public/ to https://guzerchuk.site/demo/tireservice/
exec "$(dirname "$0")/../deploy.sh" tireservice "$@"
