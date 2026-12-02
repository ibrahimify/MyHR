# Employee deletion and complete progression history

## Explicit employee deletion

Only an authenticated administrator may call `DELETE /api/employees/{id}`.
The strict JSON body requires `employee_reference`, matching the employee's
reference after trimming. The UI requires typing that reference and explains
the permanent effects. Missing/unverified form capabilities hide the action;
the route and shared service independently enforce the role. Foreign or missing
employees return 404, mismatch or inconsistent dependencies return 409, and a
successful deletion returns 204. No anomaly score initiates this workflow.

The transaction locks the organization then the employee. It clears manager and
unit-head links; removes that employee's award links, sanctions, promotion and
increment histories, and performance reviews; and deletes the employee. Award
parents and other recipients, existing audit records, import results and
reference counters remain. The deletion audit preserves a before snapshot and
cleanup counts in the same transaction. Corrupt foreign relationships fail
closed; a failed audit or dependency conflict rolls back every mutation.
The form cannot close or change during a pending request and retains a server
conflict for review. Verification deletes only disposable synthetic records.

## Complete progression history

`GET /api/progression/history?page=1&page_size=25&search=...` returns items,
total, page and page_size. Page size is limited to 100. A SQL union merges
promotion and increment events before filtering, counting, sorting and paging;
there is no first-100 search limit. Equal dates use kind and event ID as stable
tie breakers. Employee, title and approver joins explicitly validate the tenant,
including under SQLite without RLS. Invalid title/approver references expose no
foreign values. The UI uses structured fields to translate labels and preserves
employee names, references and notes. Search resets paging; aborted requests
cannot overwrite the current results. Older clients retain the bounded history
array in the existing workspace response.

## Evidence and limits

- 58 focused employee tests passed, including SQLite FK enforcement, all cleanup
  dependencies, nine corrupt/cross-tenant cases and audit-failure rollback.
- Nine progression/history tests passed, including complete paging over 126
  events, stable equal-date ordering, search beyond event 100 and foreign joins.
- Four progression browser workflows passed, including real-API approvals and
  mocked multi-page/search/language controls. Existing eight employee workflows
  passed alongside the deletion tests; final focused deletion checks passed
  after removing a test's assumption about the default selected employee.
  The Arabic mobile confirmation passed with an unchanged LTR reference and
  no horizontal overflow; its capture was visually inspected.
- A real JWT against the release TestClient and hosted PostgreSQL verified
  126-event paging with approver, foreign denial, typed confirmation, concurrent
  duplicate deletion (204/404), manager/head cleanup, retained award recipient,
  removed performance and other histories, and the atomic deletion audit.
  Independent cleanup verified zero run-owned employees, titles, units, awards,
  organization and audits. Reference counters were never changed.
- Independent automated static review of the actual diff found no concrete
  blocker. This does not claim human review or deployed Render verification.

Organization-unit head edits do not currently share the organization lock.
Database foreign-key locks still prevent dangling references; conflicts roll
deletion back. The hosted check covers duplicate deletions, not every concurrent
organization-edit interleaving. Offset pages can shift if another administrator
adds events between requests; the UI is not a frozen export or snapshot.
