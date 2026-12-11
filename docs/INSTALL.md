# Windows installation
Close FIN360 launcher and Power BI Desktop. Download ZIP. Verify with `dir "%USERPROFILE%\Downloads\*Module6*"`. For first installation only, run:
```
python -m zipfile -e "%USERPROFILE%\Downloads\FIN360_Module6_Final_Complete_Project.zip" "C:\FIN360_AI" && call "C:\FIN360_AI\FIN360_Module6_Final\START_FIN360_M6.bat"
```
For later runs do not extract over edits; execute START_FIN360_M6.bat. No pip dependencies for runtime. Python 3.10+. Existing launcher config backed up when adding key 6. Existing custom key 6 and nonempty GitHub folder retained; if present, review manually. Existing PBIP directory retained on subsequent installation; no overwrite of user edits. Installer stops on failures. Modules 1–5 unchanged. Workbook check reads cached default values and does not execute Excel. If you deliberately change model inputs, existing workbook comparison is a default snapshot, not a dynamic comparison of new Python output; keep a separate editable workbook. Fixed workbook 5-year schedule. The source-only GitHub directory omits input data and output files, so run the full package for reproduction.

## Power BI
If not auto-opened: `start "" "C:\FIN360_AI\FIN360_PowerBI_Module6\FIN360_Module6_Transaction_Advisory.pbip"`. Refresh local CSVs and verify all 10 pages. Save As `C:\FIN360_AI\FIN360_Module6_Final\FIN360_Module6_Transaction_Advisory.pbix`. Export PDF and upload in chat for genuine screenshots. Power BI static schema and field checks passed; native DAX and rendering require local verification. If an error, provide full message; do not reinstall other modules. No live internet or API key needed for analytics.

## GitHub
Repository `FIN360-AI-Transaction-Advisory`; local folder `C:\FIN360_AI\GitHub_Portfolio\FIN360-AI-Transaction-Advisory`. Create empty private repo, review staged files, then commit and push; no automatic publishing. Add screenshots after actual export; review third-party rights and personal information, including commit email and history before public visibility. Profile section supplied. Modern launcher is registered via modules.local.json; resources open existing files and GitHub link only; no new server needed.
