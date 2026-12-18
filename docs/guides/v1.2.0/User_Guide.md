# MyHR User Guide

Manage employee records, review pay decisions, and maintain your local database. This guide covers MyHR desktop 1.0.2 for Windows and uses the English interface labels.

## Install and sign in

### Install MyHR

Download `MyHR-setup.exe` and its SHA-256 checksum from the [MyHR 1.0.2 release](https://github.com/ibrahimify/MyHR/releases/tag/v1.0.2). The installer targets 64-bit Windows 10 version 1809 or later and Windows 11.

Open PowerShell in your download folder and run this command.

```powershell
Get-FileHash .\MyHR-setup.exe -Algorithm SHA256
```

Compare the displayed hash with the published checksum. If they differ, download a fresh copy and verify it again. Run the verified installer, follow the wizard, and open **MyHR** from the Windows Start Menu. Windows may show an unknown-publisher warning because the installer is unsigned.

### Set up accounts

On a new installation, choose separate passwords for `admin` and `hr_officer` when setup prompts you. Use the account that matches your role. An existing installation keeps its database and account credentials.

Choose English, Hungarian, or Arabic on the sign-in screen. Arabic uses right-to-left layout. The sidebar provides theme and sign-out controls. Language and theme return to English and light mode when you relaunch the desktop app. Employee names, notes, and organization labels remain as entered.

## Find your workspace

- **Administrator.** Use daily HR workflows and **Settings** for accounts, policy, reports, and backups. Administrators can edit restricted personal fields in existing employee records.
- **HR Officer.** Use employee records, hierarchy, performance reviews, promotion and pay approvals, commendations, sanctions, imports, and audit exports. Ask an administrator to perform tasks under **Settings**.

Start on **Dashboard** to review workforce totals and signals that need attention. Use the sidebar to complete each task in its dedicated view. The highlighted sidebar item identifies the open view.

**Promotion Race** and **Sub-Race** forecast future levels; use salary and promotion history to confirm applied decisions.

![The desktop dashboard and sidebar with demonstration data.](user-assets/dashboard.png)

## Manage employees and hierarchy

### Add or update an employee

1. Open **Employees** and select **Add Employee**. Complete the required fields. Select the degree, enter a join date and base salary, and set the organizational unit and reporting manager as applicable.
2. Check the level and the salary range shown on the form. Under the initial policy, BSc starts at L7, MSc at L6, and PhD at L5. **Other** has annual salary increments and no main level promotion.
3. Save, find the employee by name or employee ID, and reopen their profile to check the saved details. Use **Edit** for later corrections.

### Arrange the organizational structure

1. Open **Org Hierarchy** and select **Add Unit**. Choose the type and a compatible parent. The hierarchy runs from Organization through Division, Department, Unit, Team, and Position.
2. Select the unit on the canvas and review its details. Assign the head or person in charge where applicable. In the employee profile, check their reporting manager separately from their organizational placement.

Move employees and child units before removing an occupied unit. To resolve a rejected move, check the selected parent's type and whether the move would put the unit beneath one of its own descendants.

### Record a performance review

1. Open an employee profile, select **Performance**, and choose **Add Review**.
2. Enter the review date, type, period, scores, and any supporting notes. Save and reopen **Review History & Details** to verify the entry.

Use the rating and notes as evidence for promotion review. An employee's policy eligibility is calculated separately.

## Review promotions and pay changes

### Approve a promotion

1. Open **Promotions** and find the employee under **Eligible Employees**. Select the approval action and review the current and proposed level, estimated pay change, and decision evidence.
2. Read any warnings and use **Review Profile** when you need to inspect supporting records. Confirm the promotion after checking internal policy.
3. Reopen the employee record and check the new level and salary. Review the saved promotion history and its matching audit entry.

### Apply an annual salary increment

1. On **Dashboard**, select **Review** in **Salary Increments Due** when it appears.
2. Check each employee's anniversary and proposed salary. Use the row approval for an individual. Use **Approve All** only after reviewing the full list.
3. Confirm the new salary and history entry in the employee profile.

## Record commendations and sanctions

### Issue a commendation

1. Open **Commendations** and select **Issue Commendation**. Choose **Single Employee** or **Team Award** and select the recipient or team.
2. Choose a category, enter the reason, and review the selection before saving. The three categories reduce applicable promotion duration by one, three, or six months.
3. Check the employee's history and progression overview. Each eligible recipient can receive up to three commendations in the current role period. A team award skips recipients who have reached that limit.

### Issue or resolve a sanction

1. Open **Sanctions** and choose **Issue Sanction**. Select the employee and sanction type, enter the reason, and set a delay between one and twelve months.
2. Check the saved entry in the employee history. An unresolved sanction issued in the current role period adds delay to the applicable promotion calculation.
3. To close a case, find it under **Active Sanctions**, select **Resolve**, and confirm. The resolved record remains in history, and its delay stops counting toward eligibility.

<!-- pagebreak -->

## Import employee records

1. In **Import Data**, select **Download Template File**. Keep the headers and remove sample rows. Required columns are `first_name`, `last_name`, `department`, `degree`, `position`, `join_date`, and `base_salary`.
2. Enter dates as `YYYY-MM-DD` and use `BSc`, `MSc`, `PhD`, or `Other` for degree. Include an employee ID or a work email for manager references where needed. For a first import, start with a small file and ask an administrator to back up the database first.
3. Upload your CSV or XLSX file. Check **Validation Results** and correct errors in the source spreadsheet, then reload it. Look for duplicate IDs or emails, unrecognized degrees, and invalid dates. Check that salaries fit the configured level ranges. An out-of-range salary can still reject a row during import.
4. Choose **Import Valid Rows** when the valid count matches what you intend to add. The button displays the count, for example **Import 1 Valid Row**. Check the result for skipped rows. Open a few employee profiles to confirm the saved values before starting a larger import.

![The import validation preview identifies an invalid degree in a fictional employee record.](user-assets/import-validation.png)

## Review records and protect the database

### Export an audit trail or report

- Open **Audit Log** and filter by action category, target, operator, date, or search text. Open a matching entry to inspect the available before and after values. Export the filtered results as CSV or PDF.
- For a yearly PDF, sign in as an administrator and open **Settings**, then **Database**. Select a year and report type, review the scope and filters, and preview the report before choosing **Generate PDF**. Current employee summaries can reflect present records even when dated activity is filtered to an earlier year.

### Back up and update

1. Avoid making changes during the backup. In **Settings**, open **Database** and choose **Create Backup**. Save the SQLite copy to an approved location outside the application folder. Check that the file exists and retain an independent copy.
2. For an update, back up first and close MyHR. Download and verify the new installer from [GitHub Releases](https://github.com/ibrahimify/MyHR/releases). Run it from the same Windows account and choose the existing installation directory.
3. Reopen MyHR and verify that the expected accounts and employee records are present.

The installed app stores the database at `%LOCALAPPDATA%\MyHR\myhr.db` under the current Windows account. The database and exports can contain sensitive employee data. Use approved storage and restrict file access. Uninstalling MyHR retains the per-user database.

For employee data exchange, use **Export Employees CSV** in **Settings**, then **Database**. Keep the SQLite backup for recovery of related records and history.

## Troubleshoot common problems

### You cannot sign in or find Settings

Check that you are using the correct username and matching password on the Windows account that runs MyHR. If your role is HR Officer, ask an administrator to change your account or perform the required Settings task. For a browser deployment, contact its administrator for the authorized sign-in and organization setup.

### Employees are missing after an update

Check the Windows account and clear any employee search or status filters. If the expected records are still missing, close MyHR and keep separate copies of the current database and your backup. Ask the maintainer to confirm which backup to use and what later changes it would discard. After an approved restore, reopen MyHR under the same Windows account and verify the accounts, employee records, and recent history.

### An employee is missing from an approval list

For a promotion, check the employee's current level, promotion rule, service period, commendations, and active sanction delays. For an annual increment, check that the employee is active, their anniversary has passed, and the increase has not already been approved for that anniversary.

### You need to report a defect

Record your MyHR and Windows versions, the steps you took, and the expected and actual results. Use a fictional record when reproducing the issue. [Open a MyHR issue](https://github.com/ibrahimify/MyHR/issues).
