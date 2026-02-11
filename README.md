# Casper Youth Hub - Baseline Survey Report

Anonymized survey data and reports from the Casper Youth Hub Baseline Survey (Dec 2025 - Feb 2026).

## Files

- **`Casper_Youth_Hub_Summary_Report.html`** - Aggregate summary report with interactive charts (Chart.js), key statistics, and curated youth voice quotes
- **`Casper_Youth_Hub_Survey_Report.html`** - Individual response report with each survey response on its own printable page (all PII removed)
- **`generate_summary_report.py`** - Python script to regenerate the summary report from the raw CSV
- **`generate_report.py`** - Python script to regenerate the individual response report from the raw CSV
- **`netlify-drop/`** - Ready-to-deploy folder for [Netlify Drop](https://app.netlify.com/drop)

## Live Report

The summary report is hosted at: [lighthearted-baklava-d0f43f.netlify.app](https://lighthearted-baklava-d0f43f.netlify.app/)

## Privacy

The raw CSV survey data is excluded from this repository via `.gitignore` because it contains personally identifiable information (names, phone numbers, emails). All generated reports are fully anonymized.

## Embedding in Squarespace

To embed the report on a Squarespace page, add a Code Block with:

```html
<div id="report-wrapper" style="max-width:1200px; margin:0 auto;">
  <iframe src="https://lighthearted-baklava-d0f43f.netlify.app/" width="100%" height="15000" style="border:none; overflow:hidden;" scrolling="no" title="Casper Youth Hub Survey Report"></iframe>
</div>
```
