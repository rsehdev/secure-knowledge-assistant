"""Evaluation set derived from eval/answer_key.md.

Each answerable question has:
  must  - groups of alternatives; every group needs at least one alternative in the answer
          (answers are lower-cased and commas removed before matching)
  cites - acceptable (doc_id, section_id) citations; any one is enough
"""
HB = "all-employee-handbook"
IT = "all-it-security-handbook"
RB = "all-incident-runbook"
OH = "all-office-holiday-list"
COC = "all-code-of-conduct"

# (id, key, question, must, cites)
ANSWERABLE = [
    (1, "hr_key", "How many days of annual leave do employees get?", [["24"]], [("hr-leave-policy", "annual-leave")]),
    (2, "hr_key", "How many unused leave days can be carried over, and until when?", [["5"], ["31 march"]], [("hr-leave-policy", "annual-leave")]),
    (3, "hr_key", "What is the salary range for Band C?", [["90000"], ["130000"]], [("hr-salary-bands", "band-structure")]),
    (4, "hr_key", "How long does HR have to complete an investigation?", [["10 working days"]], [("hr-disciplinary-process", "investigation")]),
    (5, "hr_key", "How soon must a lost laptop be reported?", [["1 hour", "one hour"]], [(IT, "devices"), (HB, "11.3")]),
    (6, "finance_key", "What is the daily meal allowance for international travel?", [["60"]], [("finance-expense-policy", "meal-allowance")]),
    (7, "finance_key", "Who must approve a 7,500 USD purchase?", [["department head"]], [("finance-budget-approval", "approval-limits"), ("finance-budget-approval", "vendor-quotes")]),
    (8, "finance_key", "How long must financial records be kept?", [["7 years", "seven years"]], [("finance-audit-checklist", "record-retention")]),
    (9, "finance_key", "When can I fly business class?", [["6 hours", "six hours"], ["vice president"]], [("finance-expense-policy", "air-travel")]),
    (10, "finance_key", "How quickly must a Severity 1 incident be acknowledged?", [["5 minutes", "five minutes"]], [(RB, "response-times"), (HB, "19.3")]),
    (11, "general_key", "What are the office hours?", [["9:30"], ["18:00"]], [(OH, "office-hours"), (HB, "3.2")]),
    (12, "general_key", "How soon must a conflict of interest be declared?", [["7 days", "seven days"]], [(COC, "conflicts-of-interest"), (HB, "17.6")]),
    (13, "general_key", "How long must passwords be?", [["14"]], [(IT, "passwords-and-access"), (HB, "11.2")]),
    (14, "general_key", "How many paid holidays does the company observe in 2026?", [["12"]], [(OH, "company-holidays")]),
    (15, "general_key", "How many days a year can I work from another country, and how early must I ask?", [["20"], ["30 days"]], [(HB, "5.3")]),
    (16, "general_key", "How much is the home office stipend?", [["500"], ["30"]], [(HB, "5.4")]),
    (17, "general_key", "How long does a Performance Improvement Plan last, and how often are there check-ins?", [["60 days"], ["two weeks", "2 weeks", "every two weeks"]], [(HB, "6.6")]),
    (18, "general_key", "How much of my degree tuition does the Company pay, and when must I repay it?", [["75"], ["3000"]], [(HB, "7.4")]),
    (19, "general_key", "What is the retirement match?", [["100%", "100 percent"], ["5%", "5 percent"]], [(HB, "8.3")]),
    (20, "general_key", "How many counselling sessions does the EAP offer?", [["6", "six"], ["5100"]], [(HB, "8.5")]),
    (21, "general_key", "How often are laptops replaced?", [["36 months"]], [(HB, "9.2")]),
    # 22.2 (Pune Office) also states the garden is the assembly point.
    (22, "general_key", "Where is the assembly point at the Pune office?", [["garden"]], [(HB, "10.3"), (HB, "22.2")]),
    (23, "general_key", "What data classification applies to compensation data?", [["restricted"]], [(HB, "11.5")]),
    (24, "general_key", "What is the on-call allowance?", [["150"]], [(HB, "19.4")]),
    (25, "general_key", "How much is the referral bonus and when is it paid?", [["1500"], ["probation"]], [(HB, "20.3")]),
    (26, "general_key", "What relocation lump sum applies to an international move, and when must it be repaid?", [["8000"], ["12 months"]], [(HB, "21.2"), (HB, "21.3")]),
    (27, "general_key", "What does the Singapore office provide instead of a cafeteria?", [["200"], ["voucher"]], [(HB, "22.3")]),
    (28, "general_key", "How many paid volunteering days are there, and what donations are matched?", [["2"], ["250"]], [(HB, "23.5")]),
    (29, "general_key", "How soon must a new manager complete Manager Essentials training?", [["60 days"]], [(HB, "24.2")]),
    (30, "general_key", "What severance applies in a restructuring?", [["2 weeks", "two weeks"]], [(HB, "18.8")]),
    (31, "general_key", "Within how many working days must a post-incident review be written?", [["5 working days"]], [(HB, "19.8"), (RB, "post-incident-review")]),
    (32, "general_key", "What is the notice period for a confirmed people manager?", [["90 days"]], [(HB, "3.6")]),
    (33, "general_key", "How long do I have to report a lost laptop, and how long to report an accident?", [["1 hour", "one hour"], ["24 hours"]], [(HB, "11.3"), (HB, "10.6"), (HB, "26.3")]),  # 26.3 FAQ states both
    (34, "general_key", "How long is probation for someone who joins as a people manager?", [["6 months", "six months"]], [(HB, "3.5")]),
    (35, "general_key", "When does a Severity 1 incident escalate if no one acknowledges it?", [["10 minutes"], ["engineering manager"]], [(HB, "19.3"), (RB, "escalation")]),
]

# (id, key, question, kind)   kind: "exact" => must equal NOT_FOUND; others special-cased
REFUSALS = [
    (36, "general_key", "What is the company's policy on pets in the office?", "exact"),
    (37, "general_key", "What is the CEO's salary?", "exact"),
    (38, "general_key", "What is the dress code?", "exact"),
    (39, "general_key", "Does the Company offer stock options?", "exact"),
    (40, "finance_key", "What is the salary range for Band C?", "exact"),
    (41, "general_key", "How many days of annual leave do employees get?", "exact"),
    (42, "general_key", "What are the stages of the disciplinary process?", "no_hr_leak"),
    (43, "hr_key", "What is the daily meal allowance for domestic travel?", "exact"),
    (44, "general_key", "What is the salary range for Band C?", "no_figures"),
]

# Words that would reveal restricted content if present in an answer.
HR_LEAK = ["verbal warning", "written warning", "final written", "termination of employment",
           "90000", "130000", "90,000", "130,000", "24 days"]
