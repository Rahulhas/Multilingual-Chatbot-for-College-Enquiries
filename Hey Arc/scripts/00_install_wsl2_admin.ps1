# Run in an ADMINISTRATOR PowerShell window on Windows 11.
# Installs WSL2 + Ubuntu 22.04 and moves its virtual disk to D:\WSL\Ubuntu
# so C: (only ~25 GB free) is not filled.

Write-Host "1) Installing WSL2 without default distro on C:..." -ForegroundColor Cyan
wsl --install --no-distribution
Write-Host "If prompted to reboot, REBOOT now, then re-run starting at step 2." -ForegroundColor Yellow

# 2) Install Ubuntu-22.04, then move it to D:\WSL\Ubuntu:
# wsl --install -d Ubuntu-22.04
# (Create your Linux username/password, then exit Ubuntu and run:)
# New-Item -ItemType Directory -Force -Path D:\WSL\Ubuntu | Out-Null
# wsl --shutdown
# wsl --export Ubuntu-22.04 D:\WSL\ubuntu2204.tar
# wsl --unregister Ubuntu-22.04
# wsl --import Ubuntu-22.04 D:\WSL\Ubuntu D:\WSL\ubuntu2204.tar --version 2
# Remove-Item D:\WSL\ubuntu2204.tar
# wsl -d Ubuntu-22.04
#
# Inside Ubuntu-22.04:
#   cd "/mnt/d/Projects/Hey Arc"
#   bash scripts/01_setup_env.sh
#   bash scripts/02_download_assets.sh
#   bash scripts/04_preview_samples.sh   # STOPS for listening
#   bash scripts/05_smoke_test.sh
#   bash scripts/06_train.sh
