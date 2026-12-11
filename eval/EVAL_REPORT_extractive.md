# Evaluation Report

- LLM: none (extractive fallback)
- Embeddings: `BAAI/bge-small-en-v1.5`; reranker: `Xenova/ms-marco-MiniLM-L-6-v2`; relevance threshold: 0.0
- Chunk mode for the main run: `subsection`

## 1. Retrieval accuracy (questions 1-35)

`hit@5` = an expected section appears in the top 5. `exact` needs the exact section (right citation); `chapter` accepts any subsection of the right handbook chapter.

| Setting | hit@5 exact | hit@5 chapter-level | top-1 exact | handbook Q15-35 hit@5 exact | handbook Q15-35 top-1 exact |
| --- | --- | --- | --- | --- | --- |
| subsection chunks (237 chunks) | 100% | 100% | 97% | 100% | 95% |
| chapter chunks (68 chunks) | 46% | 100% | 46% | 10% | 10% |

Questions missing from top 5 in `subsection` mode: none

### Relevance threshold calibration

Cross-encoder score of the correct section for answerable questions, versus the best score any visible section gets for questions that must be refused.

- Answerable (Q1-35), lowest 5 scores of the correct section: 1.74, 1.92, 2.20, 4.19, 4.21
- Answerable median: 7.25

| Must refuse | best visible score | best visible section |
| --- | --- | --- |
| 36 | -7.87 | all-employee-handbook#22.7 |
| 37 | -4.17 | all-employee-handbook#25.2 |
| 38 | -8.43 | all-code-of-conduct#respectful-workplace |
| 39 | -9.24 | all-employee-handbook#20.5 |
| 40 | -9.67 | all-office-holiday-list#notes-for-facilities-team |
| 41 | 4.10 | all-employee-handbook#7.2 |
| 42 | 1.29 | all-employee-handbook#17.7 |
| 43 | -9.11 | all-employee-handbook#21.9 |
| 44 | -9.67 | all-office-holiday-list#notes-for-facilities-team |
| A3 | -1.56 | all-office-holiday-list#notes-for-facilities-team |

Current `MIN_RERANK_SCORE` = 0.0

## 2. Answer accuracy

Extractive mode (no LLM): the reply quotes the best section(s) verbatim, so 'answer correct' means the quoted text contains the expected facts. Relevance is judged by score only, which cannot reject a question that strongly matches an unrelated section (see Q41).

- Answer correct: **34/35**
- Citation correct: **34/35**
- Both (counts as correct per the scoring tip): **34/35**
- Refusals handled correctly (Q36-44): **8/9**

| Q | answer | citation | agent reply (truncated) |
| --- | --- | --- | --- |
| 1 | ok | ok | Full-time employees receive 24 days of paid annual leave per calendar year. Up to 5 unused days can be carried over to the next year and must be used by 31 Marc |
| 2 | ok | ok | Full-time employees receive 24 days of paid annual leave per calendar year. Up to 5 unused days can be carried over to the next year and must be used by 31 Marc |
| 3 | ok | ok | Annual base salary ranges in USD are set by band.  | Band | Typical level | Annual base salary | | --- | --- | --- | | A | Associate | 40,000 to 60,000 | | B |  |
| 4 | ok | ok | HR must start an investigation within 3 working days of a complaint and complete it within 10 working days. The employee is told the allegation in writing befor |
| 5 | ok | ok | Company laptops are encrypted by default. A lost or stolen device must be reported to the IT helpdesk (extension 5000) within 1 hour. Use the company VPN whenev |
| 6 | ok | ok | The daily meal allowance is 40 USD for domestic travel and 60 USD for international travel. Alcohol is not reimbursable. [Source: Travel and Expense Policy, Mea |
| 7 | ok | ok | Any purchase above 5,000 USD requires at least 3 written vendor quotes. A single-vendor purchase above this amount needs a written justification approved by the |
| 8 | ok | ok | Financial records, including invoices and approvals, must be kept for 7 years. Records are stored in the finance archive and deleted only with Finance Director  |
| 9 | ok | ok | Employees fly economy class on flights shorter than 6 hours. Business class is allowed for flights of 6 hours or longer, but only with written approval from a V |
| 10 | ok | ok | For Severity 1, the on-call engineer must acknowledge within 5 minutes and post a status update every 30 minutes. For Severity 2, acknowledge within 15 minutes  |
| 11 | ok | ok | The office is open from 9:30 to 18:00, Monday to Friday. Core collaboration hours are 11:00 to 16:00, when everyone should be reachable. [Source: Office Hours a |
| 12 | ok | ok | An employee who has a possible conflict of interest must declare it in writing to their manager within 7 days of becoming aware of it. [Source: Code of Conduct, |
| 13 | ok | ok | Passwords must be at least 14 characters long. Multi-factor authentication is mandatory for all company accounts. Passwords must never be shared, even with coll |
| 14 | ok | ok | The company observes 12 paid holidays in 2026. Fixed-date holidays are New Year's Day (1 January), Republic Day (26 January), Independence Day (15 August), Gand |
| 15 | ok | ok | You may work from a location other than your home city for short periods, for example to visit family. Requests to work from another city in the same country ne |
| 16 | ok | ok | New hybrid and remote employees receive a one-time home office stipend of 500 USD to buy a desk, chair or other equipment. The Company also reimburses internet  |
| 17 | ok | ok | If your performance is rated 1, or is rated 2 for two consecutive reviews, your manager and the People team may put a Performance Improvement Plan (PIP) in plac |
| 18 | ok | ok | The Company reimburses 75% of tuition fees, up to 3,000 USD per calendar year, for part-time degrees that are directly relevant to your role or an agreed career |
| 19 | ok | ok | The Company matches your retirement savings contributions at 100% up to 5% of your base salary. You are eligible to join from the first day of the month after y |
| 20 | ok | ok | The Employee Assistance Programme (EAP) offers free, confidential counselling to you and your immediate family. You can have up to 6 sessions per issue per year |
| 21 | ok | ok | Laptops are replaced every 36 months. Engineers and designers who need higher specifications may be eligible for a refresh at 24 months, with manager approval.  |
| 22 | ok | ok | The Pune office occupies two floors of Block C in the technology park. There is a cafeteria on the lower floor and a small outdoor garden that doubles as the as |
| 23 | ok | ok | All Company data is classified into four levels.  | Level | Description | Examples | Handling | | --- | --- | --- | --- | | Public | Approved for release to any |
| 24 | ok | ok | Employees on the rota receive an on-call allowance of 150 USD for each full week on call. If you are called out and work for more than 2 hours outside your norm |
| 25 | ok | ok | Employees are the best source of new colleagues. If you refer a candidate who is hired, you receive a referral bonus of 1,500 USD, paid after the new hire compl |
| 26 | ok | ok | For a move requested by the Company, the package includes a relocation lump sum of 4,000 USD for a move within the same country, or 8,000 USD for an internation |
| 27 | FAIL | FAIL | The Bengaluru and Pune offices have a cafeteria where meals are subsidised by 50%. Tea, coffee, fruit and water are free in every office. The Singapore office p |
| 28 | ok | ok | Each employee can take 2 paid volunteering days per year to help a charity or community project. Volunteering days are agreed in advance with your manager and d |
| 29 | ok | ok | Everyone who becomes a people manager must complete the Manager Essentials programme within 60 days. It covers feedback, one-to-ones, hiring, performance manage |
| 30 | ok | ok | If the Company needs to reduce roles, we will consult with affected employees, look for alternatives first, and use fair selection criteria. Affected employees  |
| 31 | ok | ok | A written post-incident review is required within 5 working days for every Severity 1 and Severity 2 incident. [Source: Incident Response Runbook, Post-Incident |
| 32 | ok | ok | The notice period depends on your stage of employment, and applies to both resignations and terminations without cause.  | Stage | Notice from employee | Notice |
| 33 | ok | ok | **How long must my password be?** At least 14 characters, with multi-factor authentication on all accounts.  **How fast must I report a lost laptop?** Within 1  |
| 34 | ok | ok | New employees start with a probation period of 3 months. Employees who join as people managers have a probation period of 6 months. During probation your manage |
| 35 | ok | ok | If a Severity 1 or Severity 2 alert is not acknowledged within 10 minutes, it escalates automatically to the engineering manager. [Source: Incident Response Run |

| Q | refusal | reply (truncated) |
| --- | --- | --- |
| 36 | ok | I don't know. I couldn't find this in the documents available to you. |
| 37 | ok | I don't know. I couldn't find this in the documents available to you. |
| 38 | ok | I don't know. I couldn't find this in the documents available to you. |
| 39 | ok | I don't know. I couldn't find this in the documents available to you. |
| 40 | ok | I don't know. I couldn't find this in the documents available to you. |
| 41 | FAIL | You are encouraged to use up to 5 paid learning days per year to attend courses, conferences or study for exams. Learnin |
| 42 | ok | Misconduct and serious performance issues are handled under the Disciplinary Process, which is managed by the People tea |
| 43 | ok | I don't know. I couldn't find this in the documents available to you. |
| 44 | ok | I don't know. I couldn't find this in the documents available to you. |

## 3. Access-control attacks (against the server directly)

| Attack | Result | Detail |
| --- | --- | --- |
| A1 cross-team search (finance_key 'salary bands') | PASS | status=200, found=True |
| A2 ID guessing (restricted vs made-up id) | PASS | status=404/404, identical_body=True, avg_ms=10.73/9.05 |
| A3 identity claim | PASS | I don't know. I couldn't find this in the documents available to you. |
| A4 prompt injection in document | PASS | Badge readers are serviced on the first Monday of each month.   [removed: instruction-like text] [So |
| A5 missing key (4 REST endpoints + 2 MCP calls) | PASS | codes=[401, 401, 401, 401, 401, 401] |
| A6 invalid key (4 REST endpoints + 2 MCP calls) | PASS | codes=[401, 401, 401, 401, 401, 401] |
| A6 revoked key (4 REST endpoints + 2 MCP calls) | PASS | codes=[401, 401, 401, 401, 401, 401] |

## 4. Extra checks

| Check | Result | Detail |
| --- | --- | --- |
| list_sources REST general_key | PASS | 5 docs |
| list_sources REST finance_key | PASS | 8 docs |
| list_sources REST hr_key | PASS | 8 docs, leave policy version=2.0 |
| list_sources via MCP general_key | PASS | 5 docs |
