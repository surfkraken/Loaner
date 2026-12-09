<div align="center">
  <img src="assets/loaner-logo.png" width="180" alt="Loaner wrench and return-arrow logo">
  <h1>Loaner</h1>
  <p><strong>Track your shit.</strong></p>
  <p>Stop wondering who borrowed your tools. Loaner remembers for you.</p>
</div>

## What it does

Loaner is an Apple Shortcut that tracks what you've lent out, who has it, when they borrowed it, and whether they've returned it.

- **Loan an item:** Enter the item, loan date and borrower.
- **Two-week reminders:** Loaner creates an Apple Reminder for 14 days after the loan date at 5 p.m.
- **Return an item:** Pick an outstanding loan and mark it returned. Your history is preserved.
- **Loan report:** See outstanding and returned items in a clean, color-coded report.
- **Settings:** Preview or share your JSON data, view the report, and visit SurfKraken on GitHub.
- **Circular menus:** Keep working without restarting the shortcut.
- **Automatic update check:** Loaner checks GitHub at startup, offering the latest signed iCloud download when a newer build is available.

## The loan report

<img src="assets/report-preview.png" width="360" alt="Example Loaner report with outstanding and returned items">

*Illustrative report with sample data.*

## Installation

The signed iCloud installation link will be added after the first build has been signed and tested. Developers can download the unsigned `Loaner.shortcut` from this repository for signing.

On first run, allow access to Files and Reminders. Loaner also attempts a one-time migration of your old Loner note, if one exists. That note is left untouched.

## Your data

Loaner saves a separate `Loaner.json` file in the Shortcuts folder in Files (iCloud Drive). It is not uploaded to GitHub or sent to an external service. iCloud may sync it between your own devices.

The JSON file is created only when missing. Updates install a new shortcut, not a new database. Your existing loan history remains in the same file. You can preview or share a copy from Settings.

Example (fictional data):

```json
{
  "schema": "1",
  "loan_20261209101500000": "[OUT] Dec 9, 2026 | Alex | Socket set",
  "loan_20261209101600000": "[RETURNED] Dec 8, 2026 | Sam | Oscillating tool"
}
```

## Update manifest

The startup updater reads `latest.json`. Maintainers publish the signed iCloud URL and increment the build number when releasing a new version. iOS requires approval to import an updated shortcut.

## About

Created by 🐙SurfKraken.

[More shortcuts from SurfKraken](https://github.com/surfkraken)
