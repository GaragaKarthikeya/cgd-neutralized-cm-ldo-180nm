@echo off
REM Launch the deck in pdfpc (runs in WSL, shown on Windows via WSLg).
REM Presenter console (notes, next slide, 30-min countdown) on the laptop; slides on the projector.
REM Add -s to swap screens, or -S for single-screen rehearsal. The work is done in present.sh.
wsl -d Ubuntu-26.04 --cd "%~dp0" -- bash present.sh %*
