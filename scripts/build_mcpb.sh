#!/bin/sh
# Build the Claude Desktop bundle (.mcpb) into dist/. Needs Node (npx) and network
# access to fetch the official CLI @anthropic-ai/mcpb, which is not installed globally.
# Run from the repository root. Nothing is published.
set -eu
out="${1:-dist/rekordbox-xml-mcp.mcpb}"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
git archive HEAD | tar -x -C "$stage"
mkdir -p "$(dirname "$out")"
npx --yes @anthropic-ai/mcpb pack "$stage" "$(cd "$(dirname "$out")" && pwd)/$(basename "$out")"
