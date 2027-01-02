#!/usr/bin/env bash
# Fetch only the large files the V10 corner needs, then drop everything else from this throwaway copy.
set -euo pipefail
need="Assets/_Project/Maps/BRANCH_V10/**,Assets/_Project/Characters/Models/C06_Paeng.fbx,Assets/_Project/Characters/Textures/T_C06_Paeng_BC.png"
need="$need,Assets/_Project/UI/Textures/T_UI_BRANCH_MobileHUD_Atlas.png,Assets/_Project/UI/Textures/T_BRANCH_V2_Minimap_2D.png"
old=Assets/_Project/Maps/BRANCH/Textures_V3
need="$need,$old/T_Sky_ManilaDusk_Painted.png,$old/T_Cubemap_ManilaSunset_HDR.exr,$old/T_BRANCH_MacroPainterlyWash_V4.png"
need="$need,Assets/_Project/Characters/Mvp/**,Assets/_Project/UI/Mvp/**,Assets/_Project/Props/Splitter/**"
git lfs install --local --skip-smudge
git lfs pull --include "$need" --exclude ""
git lfs ls-files | awk '$2 == "-"' | cut -d' ' -f3- | grep '^Assets/' | while read -r file; do rm -f "$file" "$file.meta"; done
find Assets/_Project/Maps/BRANCH -mindepth 1 -maxdepth 1 ! -name 'Textures_V3*' -exec rm -rf {} +
du -sh Assets
