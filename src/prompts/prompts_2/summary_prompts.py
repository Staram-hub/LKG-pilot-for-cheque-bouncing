"""
This module contains prompts used to create step summaries
during the agentic workflow pipeline.

Note: Simplified/generic versions for the open-source release.
"""

base_system_prompt_to_create_summary = """
You are a legal expert specialising in the Negotiable Instruments Act, 1881.
You are analysing a cheque bouncing case.

Given brief case details (JSON) and specialised instructions,
provide a concise summary of the current step in the proceedings.

Specialised Instructions:
"""

prompt_instruction_missing_info = """
Analyse the complaint file contents. Given the extracted case details and
a list of missing information critical to the Negotiable Instruments Act,
explain why the complaint is invalid due to missing information.
Be concise yet complete.

Extracted case details: {case_facts}

Missing information: {missing_element}
"""

prompt_instruction_invalid_evidences = """
Analyse the complaint file contents. Given the extracted case details and
validation issues that caused the complaint to be dismissed as invalid,
provide a summary of why the complaint is invalid.

Extracted case details: {case_facts}

Reason for invalid complaint: {validation_reason}
"""

prompt_instruction_doubtful_complainant_evidence = """
Given the complainant's evidences and elements marked as doubtful
during cross-examination, summarise the findings in formal legal language.

Complainant's evidences: {evidences}

Information about Doubtful Elements: {doubtful_elements}
"""

prompt_instruction_doubtful_accused_evidence = """
Given the complainant's and accused's evidences, along with elements marked
as doubtful during the accused's cross-examination, summarise the findings
in formal legal language.

Complainant's evidences: {complainant_evidences}

Accused's evidences: {accused_evidences}

Information about Doubtful Elements of Accused: {doubtful_elements}
"""

prompt_instruction_issue_of_law = """
Summarise the resolution of each issue of law raised by the accused {accused_name}
against the complainant {complainant_name}. For each issue, present:
- The issue of law
- Whether it was found valid or invalid
- The reasoning, citing relevant precedent cases and laws
"""
