# User Acceptance Test Checklist

| ID | Test | Steps | Expected result |
|---|---|---|---|
| UAT-01 | Valid trainer login | Sign in with trainer demo account | Trainer workspace opens |
| UAT-02 | Invalid login | Enter wrong password | Access is denied |
| UAT-03 | Learner account binding | Sign in as learner | Only the account-linked learner record is shown |
| UAT-04 | Grounded course answer | Ask about overfitting | Answer/excerpt references approved Module 2 content |
| UAT-05 | Unsupported question | Ask about a topic absent from approved material | Assistant abstains |
| UAT-06 | Trainer escalation | Escalate an unsupported question | Question status changes to escalated and is auditable |
| UAT-07 | Assignment submission | Submit non-empty work as learner | Submission is saved and appears in trainer review queue |
| UAT-08 | Empty submission | Submit without content | Validation message; no empty submission stored |
| UAT-09 | Draft privacy | Generate feedback draft as trainer | Draft remains pending and is not shown to learner |
| UAT-10 | Human approval | Edit and publish a draft as trainer | Final feedback is stored with trainer and timestamp |
| UAT-11 | Approval bypass | Attempt to call publish service as learner/admin | Service raises PermissionError |
| UAT-12 | Learner feedback | Open learner workspace before and after approval | Only published feedback for signed-in learner is visible |
| UAT-13 | Audit trail | Perform Q&A, submission and publication | Corresponding events appear in audit log |
| UAT-14 | Attendance chart | Open trainer dashboard | Chart uses stored synthetic attendance records |

## Production-only security tests still required

- Learner A attempts to access Learner B's record by changing an API identifier; backend must deny access.
- Trainer attempts to access an unassigned batch; backend must deny access.
- Unauthenticated requests to learner records must be denied.
- Verify private file access, retention/deletion, audit integrity, rate limits and session expiry.
