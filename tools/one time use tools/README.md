# One-time and draft tools

## Semrush Positions paste converter

`semrush_positions_from_paste.py` converts manually copied Semrush Positions report pages into one CSV. It validates page counts, skips identical copies, and reports missing pages. This was used for the December 2026 MID Construction import. The recurring workflow uses the native Semrush CSV export.

From the repository root, pass the pasted text files in page order:

```powershell
uv run "tools/one time use tools/semrush_positions_from_paste.py" <page-1.txt> <page-2.txt> --output <positions.csv>
```

Add `--last-page-without-footer` if the last paste omitted the final page footer.
