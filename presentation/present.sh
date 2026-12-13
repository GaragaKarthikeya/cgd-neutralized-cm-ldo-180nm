#!/bin/bash
# Start pdfpc for this talk: install the presenter layout, then open slides.pdf
# with a 30-min countdown. Extra arguments (e.g. -S, -s) are passed to pdfpc.
# Harmless Mesa/DBus warnings from WSL are filtered out.
cd "$(dirname "$0")"
mkdir -p ~/.config/pdfpc
tr -d '\r' < pdfpcrc > ~/.config/pdfpc/pdfpcrc
pdfpc -d 30 "$@" slides.pdf 2> >(grep -v -e MESA -e DBus >&2)
