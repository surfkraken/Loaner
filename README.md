<div align="center">
  <img src="assets/loaner-logo.png" width="180" alt="Loaner wrench and return-arrow logo">
  <h1>Loaner</h1>
  <p><strong>Track your shit.</strong></p>
  <p>Stop wondering who borrowed your tools. Loaner remembers for you.</p>
</div>

Ever go looking for your drill, ladder or socket set, only to realize someone borrowed it? Loaner is an Apple Shortcut that remembers what you lent out, who has it and when you should get it back.

## 🔧 Install the Shortcut

### [Download Loaner](https://www.icloud.com/shortcuts/887b2286a7b746feb339206f050d08ab)

Open the link on your iPhone or iPad, add Loaner to Apple Shortcuts, and run it. Allow access to Files and Reminders when prompted.

No third-party apps or accounts required.

---

## 📋 What Loaner Does

| Feature | What it does |
| --- | --- |
| Loan an item | Record the item, borrower and date it was lent. |
| Automatic reminders | Creates an Apple Reminder for 14 days after the loan date at 5 p.m. |
| Mark as returned | Select an outstanding loan and record its return, without losing its history. |
| Loan report | View outstanding loans and returned items in one formatted report. |
| Report preferences | Choose how much returned history appears, with 90 days as the default. |
| Data management | Preview or share your saved JSON, clear returned history, or reset all data with typed confirmation. |
| Circular menus | Complete multiple tasks without restarting the shortcut. |
| Automatic updates | Check GitHub at startup and offer an updated shortcut when a newer build is available. |

---

## 📦 How It Works

1. **Loan an item:** Enter what you lent, the date and the person's name. Loaner saves the record and creates your reminder.
2. **View your report:** See what's still out, who has it and what has come back.
3. **Mark it returned:** Select the loan when the item comes home. Loaner keeps the original loan date and records the return date.

## 📊 Your Loan Report

<div align="center">
  <img src="assets/report-preview.png" width="360" alt="Example Loaner report showing outstanding and returned items">
  <p><em>Illustrative report with sample data.</em></p>
</div>

- **Still out:** Oldest loans first, so the items that have been gone the longest are easy to spot.
- **Returned:** Most recent returns first, with both loan and return dates.
- **History control:** Returned history defaults to 90 days. Change the report preferences to show more or less history without deleting your saved records.

---

## ⚙️ Settings

- **Report Preferences:** Control the amount of returned history displayed in the report.
- **Clear Returned History:** Remove completed loans only, leaving outstanding loans intact.
- **Saved JSON:** View or share a copy of your loan database.
- **Erase All Data:** Reset your entire loan history using a typed confirmation.
- **SurfKraken GitHub:** Visit the creator's repository.

---

## 📢 Updates

### Version 1.0 | Build 108

- Chronological reports, including loan and return dates.
- Configurable returned history with a 90-day default.
- Persistent Settings navigation.
- Case-sensitive confirmation safeguards for destructive actions.
- Automatic startup update checks using numeric build comparisons.
- Existing loan data is kept separate from the shortcut itself.

Loaner checks [latest.json](latest.json) when it launches. When a newer build is available, it offers the signed iCloud download. Apple Shortcuts requires your approval to import the update.

---

## 🔒 Your Data Stays Yours

Loaner stores its records in a separate `Loaner.json` file in the Shortcuts folder in iCloud Drive. The loan database is not sent to GitHub or an external service. iCloud may sync it between your own devices.

Installing an updated shortcut does not replace the existing database. The file is created only if it is missing.

Need a backup? Open **Settings → Saved JSON** to preview or share a copy. Clearing returned history and erasing all data are separate, intentional actions.

---

## 🐙 About SurfKraken

Loaner is built with Apple Shortcuts for people who lend things out and actually want them back.

Created by **🐙SurfKraken**.

[More shortcuts from SurfKraken](https://github.com/surfkraken/)
