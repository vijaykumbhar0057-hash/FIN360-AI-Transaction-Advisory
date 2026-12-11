# FIN360 AI | Module 06 — Investment Banking & Transaction Advisory

Public-source academic case studies: Coromandel International's acquisition of NACL Industries and Advance Agrolife's IPO. Built with AI-assisted guidance for a postgraduate finance learner with B.Sc. (Hons.) Agriculture. Not a fairness opinion, investment recommendation, legal review or completed diligence engagement.

## Scope and differentiation
Module 1 covers corporate valuation and introductory M&A/LBO; Module 6 concentrates on public-source screening, quality of earnings, debt-like items, cash-free/debt-free price bridges, working capital true-ups, acquisition accounting, financing and EPS effects, IPO issuance economics, independent LBO debt sweep, sensitivity and governance. No Module 1–5 data or source files are changed. The two real transactions are unrelated to the synthetic LBO.

## Architecture
`data/` (reported inputs, source register and explicit hypothetical assumptions) → `pipeline.py` → 17 CSVs, SQLite and offline HTML report → SQL queries and native Power BI PBIP. Excel independently computes the default scenario and compares cells with Python. `install.py` registers the new module with the existing modern launcher and prepares a source-only GitHub portfolio. No automatic Git publication.

## Results (default, INR crore unless specified)
- NACL FY25/FY26 operating EBITDA proxy: -62.87 / 102.82; CFO: 468.98 / -104.14. The turnaround did not translate into operating cash in FY26.
- Initial disclosed control investment 820.01 for 53.08%; implied pro-rata full equity 1,544.86. FY25 net debt including leases 341.36; indicative EV 1,886.22, not the actual contractual EV. Negative FY25 operating EBITDA makes EV/EBITDA not meaningful.
- Disclosed goodwill 386.15; arithmetic residual NCI 383.51 (not an independent valuation). Subsequent rights investment 144.38 is separate from initial purchase.
- Illustrative QoE EBITDA 105.82; hypothetical two-date NWC true-up +81.425. No actual contractual closing peg or adjustments available.
- Separate hypothetical 100% EV-to-equity sensitivity, using FY26 as a retrospective proxy and assumed 6–12x multiples.
- Synthetic acquirer EPS 30.00 before deal, base recurring EPS 24.89, first-year EPS 23.28. Not Coromandel's actual EPS or financing.
- IPO: 45m pre-issue shares + 19,285,720 fresh shares = 64,285,720 post-issue shares; gross 192.842, estimated net 169.087, offer-price post-equity 642.8572, dilution ~30%; static post-issue P/E 25.07x.
- Independent profitable synthetic LBO: entry EV 800, initial debt 320, sponsor equity 495 (includes fees); 5-year IRR 18.12%, MOIC 2.30x. No evidence that this is an actual buyout of either named company.

## Installation
First installation only, close the modern launcher and Power BI. In Windows CMD run:
```bat
python -m zipfile -e "%USERPROFILE%\Downloads\FIN360_Module6_Final_Complete_Project.zip" "C:\FIN360_AI" && call "C:\FIN360_AI\FIN360_Module6_Final\START_FIN360_M6.bat"
```
No additional Python libraries for the runtime. Excel and Power BI Desktop are external apps. If already installed, back up edits before extraction. For subsequent runs use START_FIN360_M6.bat without extracting again. See docs/INSTALL.md. Native PBIP structure is tested; Power BI refresh/rendering is Windows-only and requires user confirmation.

## Research limits
FY25 comparatives are taken from the FY26 filing and thus retrospective, not an as-of-announcement dataset. Historical net debt includes leases but only cash and cash equivalents are offset; restricted cash, tax, guarantees, contingencies and actual closing balances remain unverified. Two annual snapshots are not sufficient for a contractual WC peg. EBITDA removes other income, associate results and disclosed exceptional items, but further normalisation is hypothetical. IPO proceeds and uses are prospectus estimates, not audited final utilisation. No actual LBO debt commitments, lender covenants or company confidential information. The fixed five-year Excel LBO schedule is a default-input model; changing JSON does not automatically update Excel. Source documents could be inspected via indexed extracted tables but full PDF rendering was unavailable. The source register contains original URLs and document scope.

## Files
- `FIN360_Module6_Final_Master.xlsx`: formula model, dashboard and independent default checks.
- `pipeline.py`, `run_sql.py`, `sql/queries.sql`: standard-library analytics.
- `build_powerbi.py`, `powerbi/`: native report generator and definitions.
- `verify_workbook.py`: read-only cached default workbook checks, not live Excel calculation.
- `docs/LEARNING_GUIDE.md`, `docs/INTERVIEW.md`, `docs/INSTALL.md`, `docs/PROFILE_SECTION.md`.
- `tests/`: calculation, input rejection, DB closure, report structure and installation tests.

Source links: see `data/sources.csv` and the Sources workbook tab. Source-only portfolio omits input datasets and generated artifacts; use full local package to reproduce. Review privacy and third-party rights before publishing screenshots.

## Public portfolio scope
Source-only research portfolio. Market data, input files, workbook, databases and outputs are deliberately omitted. Run the full local installation package for reproduction. Power BI refresh requires local analytical CSVs.
