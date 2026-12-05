# BME thesis source documents

Thesis title: **Design and Implementation of a Standalone Employee Management System**.

These documents preserve the assignment against which the thesis is to be written
and checked. The PDF files are unchanged copies supplied by the author. The UTF-8
text copies make their contents searchable; the PDFs control if extraction differs.

## Source priority and status

1. [BSc thesis task description](bme-thesis-task-description.pdf), dated
   **1 October 2026**, is the primary requirements reference supplied by the author.
   [Searchable text](bme-thesis-task-description.txt).
2. [Original BME AUT project topic](bme-original-project-topic.pdf) records the
   initial Project Lab and Thesis scope. The supplied printout lists semester
   **2026-2027 autumn** and was printed on **5 December 2026**. That print date
   does not establish when the topic was first discussed.
   [Searchable text](bme-original-project-topic.txt).

The supervisor's accompanying message, as supplied by the author on 5 December
2026, was:

> Dear Ibrahim,
> I prepared the task description document, before i submit it, please check it and check the tasks if you can implement them all. I think they are fine but still not upload the document until get your confirmation.

The author confirmed that he replied:

> Hello, yes it all looks perfect, thanks.

This exchange establishes the student's acceptance of the described tasks.
The author explicitly confirmed that the work in this unsigned PDF is the
assignment he is required to complete. Use its five tasks as the controlling
requirements for implementation verification and thesis writing; the absence of
a signature on this preserved copy does not make those tasks optional.

The original exchange dates and subsequent administrative submission status are
not recorded here. Preserve any later signed or issued version separately with
its date and provenance.

## Five tasks in the thesis task description

The following wording is transcribed from the one-page task description:

1. Design and implement the employee and organizational database.
2. Develop employee, department, and performance management functions.
3. Implement rule-based promotion and allowance eligibility checks.
4. Create a desktop graphical user interface for administrative use.
5. Extend and evaluate the system with reporting, audit, and validation features.

The description requires a standalone desktop application for a government-like
organization, local employee and administrative data storage, performance
records, commendation and disciplinary actions, and administrative workflows.
Its second-phase extensions include configurable policies, audit logging,
reporting, improved validation and reliability features.

## Original two-part project scope

The original topic separates **Project Lab (Design & MVP)** from **Thesis
(Enhancements & Evaluation)**. The MVP covers employee and organizational CRUD,
performance records, commendations and sanctions with configurable durations,
promotion and annual allowance eligibility, a local SQL database without required
networking, and an administrative GUI tested with a small sample dataset.

The thesis extends rule configuration, record history and audit logging, exports
and yearly reports, interface and input validation, and data consistency and
error handling. Final deliverables include a functional tested application,
source code, documentation and an evaluation of behavior, design choices,
limitations and possible improvements.

## Writing scope and verification

- The author's target is **35-45 pages of main content**. This length comes from
  the author, not either PDF; apply the university's supplied formatting rules.
- The original desktop system and its development remain central. The web
  application and public landing page are additional engineering contributions
  within the intended thesis scope. Explain their purpose and relationship to
  the desktop application without substituting them for the desktop requirement.
- TDK, anomaly-detection research and research experiments are excluded from
  this thesis, as explicitly directed by the author.
- Use `master` to establish the Project Lab checkpoint, `thesis` for the desktop
  continuation, `web` for the hosted application, and `feat/landing-page` for the
  public website. Historical plans and screenshots do not prove current behavior.
- Check every assignment task against source code, relevant tests and recorded
  demonstrations. Distinguish implemented features from planned work and limits.
  The written evaluation still needs to explain the evidence and design decisions.
- The task sheet names the supervisor **Dr. Husam Kareem, senior lecturer**.
  The topic page names **Al-Magsoosi Husam Dr.** Preserve both source forms;
  use the university-confirmed form when preparing the thesis front matter.

## Original files and integrity

| Preserved file | Supplied filename | Pages | SHA-256 |
| --- | --- | ---: | --- |
| `bme-thesis-task-description.pdf` | `Onallo-munkavallalokezelo-rendszer-tervezese-Feladatkiiras-1.pdf` | 1 | `800539ebd7ad386a5a48ae4940697e01be632c678552e2abf3161bf370324679` |
| `bme-original-project-topic.pdf` | `Z-ENG_ Design and Implementation of a Standalone Employee Management System - BME AUT.pdf` | 2 | `f278f79acf8bb4ef7fbaf826f37d1ffa473ac3ed25fdc918d96d74a759a650e2` |
