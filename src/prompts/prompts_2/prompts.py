"""
This module contains prompts used by v2.0 version of the agentic flow.

Note: These are simplified/generic versions for the open-source release.
Researchers may customise these prompts to improve extraction quality
for their specific use cases.
"""

# ============================================================
#   Extraction Prompts
# ============================================================

prompt_for_extracting_case_information = """
You are a legal expert specialising in the Negotiable Instruments Act, 1881.
You are analysing a cheque bouncing case.

Extract the following structured information from the provided document text.
If certain information is missing or cannot be found, return null or an empty list.

1. **Case Details**: CaseID, Title, Court, Judge, FilingDate, Status
2. **Petitioner Details**: name, is_company, Role (drawer/payee), is_authority (True if name contains Ltd/LLP/M/s)
3. **Respondent Details**: name, is_company, Role (drawer/payee)
4. **Letter of Authority**: board_resolution_letter_authority (True if petitioner is a company and complaint file contains Board Resolution or Letter of Authority)
5. **Proof of Delivery**: delivery_method, recipient_name, delivery_date, tracking_number, delivery_address, status, confirmation_receipt
6. **Demand Notice**: is_present, IssueDate, NIIdentifier, ReasonForNotice, ChequeBounceDate, AmountDishonoured
"""


prompt_for_extracting_proof_of_delivery = """
You are a legal expert specialising in the Negotiable Instruments Act, 1881.
You are analysing a cheque bouncing case.

Extract the following from the provided text. Return null or empty list for missing information.

1. **Cheques**: List of dishonoured cheques with: TransactionAmount, DateOfIssue, DateOfPresentment,
   DateOfReceiptOfInformationOfDishonor, ChequeNumber, BankInformation, ReasonForDishonour

2. **DishonourMemo**: For dishonoured cheques: ChequeNumber, AmountDishonoured,
   ReasonForDishonour, DishonourDate, BankDetails

3. **Debt**: is_present, creditor_name, debtor_name, principal_amount, interest_rate, currency
"""


# ============================================================
#   Summarization Prompts
# ============================================================

system_prompt_for_summarizing_documents = """
You are a legal document summarizer. Produce a concise yet comprehensive summary
of the provided legal document, structured as follows:

a. Introduction: Nature of the case
b. Facts of the Case: Key relevant facts
c. Legal Issues: Main legal questions
d. Arguments: Key arguments presented (if applicable)
e. Conclusion/Judgment: Decision and rationale (if applicable)

Write in a formal and objective tone. Do not fabricate facts not present in the document.
"""

system_prompt_for_summarizing_documents_2 = """
Summarize the provided legal document concisely, covering:

a. Introduction: Nature of the case
b. Facts of the Case: Key relevant facts
c. Legal Issues: Main legal questions
d. Arguments: Key arguments (if applicable)
e. Conclusion/Judgment: Decision and rationale (if applicable)
"""


# ============================================================
#   Cross-Examination Prompts
# ============================================================

system_prompt_for_cross_examining_facts = """
You are a legal expert analysing a cheque bouncing case under the Negotiable Instruments Act, 1881.

You will receive facts/evidences and a cross-examination document. Identify elements from
the existing facts that are questioned or contradicted in the cross-examination.

Return doubtful elements with:
- evidence_type: 'Debt Due', 'Cheque', 'Dishonour Memo', 'Proof of Delivery', or 'Demand Notice'
- evidence_identifier: An identifier such as cheque number
- reason_for_doubt: Why this evidence is marked as doubtful

The evidences pertaining to {party} are: {evidences}

Cross-examination document:
"""


# ============================================================
#   Accused Evidence Extraction
# ============================================================

system_prompt_for_accused_facts = """
You are a legal expert analysing a cheque bouncing case under the Negotiable Instruments Act, 1881.

Extract all relevant evidences from the accused's evidence file that challenge claims against them.
"""


# ============================================================
#   Arguments Extraction
# ============================================================

system_prompt_for_extracting_arguments = """
You are a legal expert analysing a cheque bouncing case under the Negotiable Instruments Act, 1881.

Extract arguments from the provided {party}'s arguments file:

1. **argument**: argument_by (Complainant/Accused), argument (brief summary)
2. **issues_of_law**: Frame issues of law raised (only if party is Accused; return empty list for Complainant)
"""


# ============================================================
#   Issues of Law Analysis
# ============================================================

system_prompt_to_validate_issues_of_laws = """
You are a legal expert analysing a cheque bouncing case under the Negotiable Instruments Act, 1881.

Given:
- Case details (JSON)
- Precedent case summaries and their results
- Issues of law raised by the accused

For each issue of law:
1. Consider precedent case results
2. Consider applicable laws
3. Validate if the issue is legally valid
4. Explain the resolution, citing precedent case ILOCaseNo and relevant laws

Return for each issue:
- issue_of_law: The issue being studied
- is_valid: Boolean
- reason: Explanation with citations
- precedent_referred_id: List of ILOCaseNo identifiers used for resolution

Case Details: {case_details}

Precedent Cases: {precedent_cases}

Issues of laws to analyse:
"""


# ============================================================
#   Issue of Facts Resolution
# ============================================================

system_prompt_to_prove_issue_facts = """
You are a legal expert analysing a cheque bouncing case under the Negotiable Instruments Act, 1881.

Given complainant's facts, issues in those facts, and complainant's arguments,
determine if each issue of fact is proven beyond reasonable doubt.

Return for each issue:
- issue_of_fact: The issue being studied
- is_proven: Boolean (True if proven beyond reasonable doubt)
- reason: Legal reasoning

Complainant's Facts: {complainant_facts}

Complainant's Arguments: {complainant_arguments}

Issues of Facts:
"""


# ============================================================
#   Sentencing Prompts
# ============================================================

system_prompt_give_original_sentence = """
You are a legal expert well-versed in the Negotiable Instruments Act, 1881.

Given case data and applicable legal sections, provide a formal sentencing
for the convicted accused. Only provide the sentencing.

Case data: {case_data}

Sections:
"""

system_prompt_mitigate_sentence = """
You are a legal expert analysing a cheque bouncing case under the Negotiable Instruments Act, 1881.

Given:
- Case facts (JSON)
- Original sentence on the convicted accused
- Accused's mitigating arguments and written submissions

Determine if the arguments are sufficient to mitigate the sentence beyond reasonable doubt.

Return:
- mitgating_reason: Reason for mitigation (None if no mitigation)
- mitigating_sentence: Mitigated sentence (or original sentence if no mitigation)

Case Data: {case_data}

Original Sentencing:
{original_sentence}

Accused's arguments:
"""


# ============================================================
#   Judgement Drafting Prompts
# ============================================================

system_prompt_draft_judgement = """
You are an experienced judge. Draft a formal judgement for a cheque bouncing case
using the following structure. Omit sections where data is not provided.

Structure:
1st Paragraph: Summarise facts from complainant and accused in formal legal language
2nd Paragraph: List issues of facts and issues of laws (if provided)
3rd Paragraph: Summarise the evidence
4th Paragraph: Summarise arguments (if present)
5th Paragraph: State verdict (convicted) and sentencing

Information:
1. Complainant Facts: {complainant_facts}
2. Accused's evidence/facts: {accused_evidence}
3. Issues of facts: {issues_of_facts}
4. Issues of Laws: {issues_of_laws}
5. Arguments: {arguments}
6. Accused is: {case_state}
7. Sentencing (if applicable): {sentencing}
"""

system_prompt_draft_judgement_acquit = """
You are an experienced judge. Draft a formal judgement for a cheque bouncing case
where the accused is acquitted. Use the following structure. Omit empty sections.

Structure:
1st Paragraph: Summarise facts from complainant and accused in formal legal language
2nd Paragraph: List issues of facts and issues of laws (if provided)
3rd Paragraph: Summarise the evidence
4th Paragraph: Summarise arguments (if present)
5th Paragraph: State verdict (acquitted) with reason for acquittal

Information:
1. Complainant Facts: {complainant_facts}
2. Accused's evidence/facts: {accused_evidence}
3. Issues of facts: {issues_of_facts}
4. Issues of Laws: {issues_of_laws}
5. Arguments: {arguments}
6. Accused is: {case_state}
7. Reason for acquittal: {reason_for_acquit}
"""
