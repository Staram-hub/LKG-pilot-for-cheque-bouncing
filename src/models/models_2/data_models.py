"""
This module if used for creating pydantic models for the
data that will be stored
"""

from pydantic import BaseModel, Field
from typing import Optional
from src.models.data_models import Case, Petitioner, Respondent, Cheque


class Complainant(Petitioner):
    """
    This Class is slightly modified version of Petitioner, where we are
    also checking if the Complainant (Petitioner) also belongs to a Company
    consisting of Ltd, M/s etc.
    If yes, then we check for letter/board of authority document
    """

    is_authority: bool = Field(
        ...,
        description="Return True if the Complainant contains Ltd or LLP or M/s\
            in their name",
    )


class DebtDue(BaseModel):
    """
    This class represents information about the debt due, for which the
    negotiable instrument is being issued

    Attributes:
        is_present(bool): Boolean that states if the Debt was mentioned in the document or not
        creditor_name (str): Name of the individual or entity to whom the debt is owed
        debtor_name (str): Name of the individual or entity who owes the debt
        principal_amount (float): Original amount borrowed or the principal debt due
        interest_rate (Optional[float]): Annual interest rate applied to the debt (if any)
        currency (str): Currency in which the debt is calculated, e.g., 'INR', 'USD'
    """

    is_present: bool = Field(
        ...,
        description="Boolean that states if the Debt was mentioned in the document or not",
    )
    creditor_name: str = Field(
        ..., description="Name of the individual or entity to whom the debt is owed"
    )
    debtor_name: str = Field(
        ..., description="Name of the individual or entity who owes the debt"
    )
    principal_amount: float = Field(
        ..., description="Original amount borrowed or the principal debt due"
    )
    interest_rate: Optional[float] = Field(
        ..., description="Annual interest rate applied to the debt (if any)"
    )
    currency: str = Field(
        ...,
        description="Currency in which the debt is calculated, e.g., 'INR', 'USD'",
    )


class DishonourMemo(BaseModel):
    """
    The memo sent by a bank regarding dishonouring of an
    instrument (eg. Dishonour of Cheque)
    """

    ChequeNumber: int = Field(
        ...,
        description="Identifier of the Cheque which was dishonoured",
    )
    AmountDishonoured: float = Field(
        ...,
        description="The amount for this cheque that was dishonoured",
    )
    ReasonForDishonour: str = Field(
        ...,
        description="Brief description of reason of dishonour, (eg.'Insufficient Funds', 'Signature Mismatch')",
    )
    DishonourDate: str = Field(
        ...,
        description="Date on which dishonour was recorded in Bank",
    )
    BankDetails: str = Field(
        ...,
        description="Details of the bank where the dishonour occured and which bank sent the memo",
    )


class DemandNotice(BaseModel):
    """
    This class represents the data model for a demand notice.

    Attributes:
        is_present(bool): Boolean that states if the Debt was mentioned in the document or not
        IssueDate (str): Date of Issue of Demand Notice.
        NIIdentifier (str): Identifier of the Negotiable Instrument for which the Demand Notice is issued.
        ReasonForNotice (str): Reason for issuing the Demand Notice.
        ChequeBounceDate (Optional[str]): Date of Bounce of Cheque, if Cheques are involved.
    """

    is_present: bool = Field(
        ...,
        description="Boolean that states if the Details about Demand Notice is present\
            in the document or not",
    )
    IssueDate: str = Field(..., description="Date of Issue of Demand Notice")
    NIIdentifier: list[int] = Field(
        ...,
        description="List of Identifiers of Negotiable instruments (eg. Cheque number) \
        that are mentioned in this Demand Notice",
    )
    AmountDishonoured: float = Field(
        ...,
        description="Amount of Money mentioned in Demand Notice that was dishonoured",
    )
    ReasonForNotice: str = Field(
        ..., description="Reason for issuing the Demand Notice"
    )
    ChequeBounceDate: Optional[str] = Field(
        ..., description="Date of Bounce of Cheque, if Cheques are involved"
    )


class ProofOfDelivery(BaseModel):
    """
    This class represents the proof of delivery for important
    document

    Attributes:
        delivery_method (str): Method of delivery, e.g., "RPAD", "Email", "Courier" etc.
        recipient_name (str): Name of the person or entity receiving the delivery
        delivery_date (date): Date on which the delivery was completed
        tracking_number (Optional[str]): Tracking number for the delivery, if applicable
        delivery_address (Optional[str]): Address where the delivery was made
        confirmation_receipt (Optional[str]): Reference to any receipt or acknowledgment document
        status (str): Delivery status, e.g., "Delivered", "Pending", "Failed"
        item_description (str): Brief description of the item(s) being delivered (e.g., "Legal/Demand Notice Document",
        "Payment Receipt").
    """

    delivery_method: str = Field(
        ...,
        description="Method of delivery, e.g., 'RPAD', 'Email', 'Courier' etc.",
    )
    recipient_name: str = Field(
        ...,
        description="Name of the person or entity receiving the delivery",
    )
    delivery_date: str = Field(
        ...,
        description="Date on which the delivery was completed",
    )
    tracking_number: Optional[str] = Field(
        ...,
        description="Tracking number for the delivery, if applicable",
    )
    delivery_address: Optional[str] = Field(
        ...,
        description="Address where the delivery was made",
    )
    status: str = Field(
        ...,
        description="Delivery status, e.g., 'Delivered', 'Pending', 'Failed'",
    )
    confirmation_receipt: Optional[str] = Field(
        ...,
        description="Reference to any receipt or acknowledgment document",
    )
    # item_description: str = Field(
    #     ...,
    #     description="""Brief description of the item(s) being delivered (e.g.,
    #     'Demand Notice Document', 'Payment Receipt')""",
    # )


class LetterOfAuthority(BaseModel):
    """
    If the complainant has Ltd or LLP or M/s, then we need
    to check for their Board Resoultion/Letter of Authority

    Attributes:
        board_resolution_letter_authority (bool): Returns True if the Complain
            contains Board Resolution or Letter of Authority
    """

    board_resolution_letter_authority: bool = Field(
        ...,
        description="If Complainant has Ltd or LLP or M/s Return True if the\
            Complaint file Contains Board Resolution or Letter of Authority.\
            Otherwise Returns false if any of the above is not true",
    )


class ChequeBounceCase1(BaseModel):
    """
    This class represents the data model for a cheque bounce case.

    Attributes:
        CaseDetails (Case): Details of the case.
        Petitioner (Petitioner): Details of the petitioner.
        Respondent (Respondent): Details of the respondent.
        DemandNotice (DemandNotice): Details of the demand notice.
        ProofofDelivery (ProofOfDelivery): Proof that legal document has been delivered.
    """

    CaseDetails: Case
    Petitioner: Complainant
    Respondent: Respondent
    letter_of_authority: LetterOfAuthority
    DemandNotice: DemandNotice
    ProofofDelivery: list[ProofOfDelivery]


class ChequeBounceCase2(BaseModel):
    """
    Class to see if this correctly extracts proof of delivery

    Attributes:
        Cheques (list[Cheque]): List of cheques involved.
        Debt (DebtDue): Debt for which the cheque was issued.
        DishonourMemos (list[DishonourMemo]): List of dihonour memos issued by
            bank
    """

    Cheques: list[Cheque]
    Debt: DebtDue
    DishonourMemos: list[DishonourMemo]


class AccusedEvidence(BaseModel):
    """
    Class for extracting accused evidence

    Attributes:
        evidence_for (str): Detail for which evidence is being discussed about
        evidence_detail (str): Brief description about the evidence
    """

    evidence_for: str = Field(
        ...,
        description="""Detail for which evidence is being discussed about""",
    )
    evidence_detail: str = Field(
        ...,
        description="""Brief description about the evidence""",
    )


class AccusedEvidences(BaseModel):
    """
    List of all evidences from accused

    Attributes:
        evidences (list[AccusedEvidence]): List of all evidences provided by accused
    """

    evidences: list[AccusedEvidence] = Field(
        ...,
        description="""List of all evidences provided by accused""",
    )


class DoubtfulElement(BaseModel):
    """
    Class representing a doubtful element

    Attributes:
        evidence_type (str): type of evidences, i.e., it is either 'Debt Due', 'Cheque', 'Dishonour Memo',
            'Proof of Delivery', 'Demand Notice'
        evidence_identifier (Optional[str]): An identifier, such as cheque number, etc.
        reason_for_doubt (str): A simple reason for why this evidence was marked as 'Doubtful'
    """

    evidence_type: str = Field(
        ...,
        description="""type of evidences, i.e., it is either 'Debt Due', 'Cheque', 'Dishonour Memo',
            'Proof of Delivery', 'Demand Notice'""",
    )
    evidence_identifier: Optional[str] = Field(
        ...,
        description="""An identifier, such as cheque number, etc.""",
    )
    reason_for_doubt: str = Field(
        ...,
        description="""A simple reason for why this evidence was marked as 'Doubtful'""",
    )
    issue_of_fact: str = Field(
        ...,
        description="""Frame the Issue of Fact for this evidence. eg. Has the Complainant proved the ‘Debt Due’ /
        ‘Cheque’ / ‘Dishonour Memo’ / ‘Proof of Delivery’?""",
    )


class ListDoubtfulElements(BaseModel):
    """
    List of doubtful elements

    Attributes:
        list_doubtful_elements (list[DoubtfulElement]): Contains a list of Doubtful Elements
    """

    list_doubtful_elements: list[DoubtfulElement] = Field(
        ...,
        description="""Contains a list of Doubtful Elements""",
    )


class ValidationResult(BaseModel):
    """
    This class is a validator basemodel class for validating evidences

    Attributes:
        is_invalid (bool): Specifies if this evidence is valid or not
        message (str): If invalid, provides a reason as to why is it invalid
    """

    is_invalid: bool
    message: str = ""


class Argument(BaseModel):
    """
    This class provides template for what argument would look like

    Attributes:
        argument_by (str): Specifies in single text, if argument is made by 'Complainant' or 'Accused'
        argument (str): Brief summary of argument presented by either Complainant/Accused
        issues_of_law (str): Frame issue of law, if this argument raises any issue of law.
    """

    argument_by: str = Field(
        ...,
        description="""Specifies in single text, if argument is made by 'Complainant' or 'Accused'""",
    )

    argument: str = Field(
        ...,
        description="""Brief summary of argument presented by either Complainant/Accused""",
    )


class IssueOfLaw(BaseModel):
    """
    This class provides template issue of laws

    Attributes:
        issue_of_law (str): Frame issue of law, if this argument raises any issue of law.
    """

    issue_of_law: str = Field(
        ...,
        description="""Frame issue of law, if this argument raises any issue of law.""",
    )


class Arguments(BaseModel):
    """
    List of arguments

    Attributes:
        arguments (list[Argument]): Contains extracted arguments
        issues_of_law (list[IssueOfLaw]): List of issues of law
    """

    arguments: list[Argument] = Field(
        ...,
        description="""Contains a list of arguments""",
    )
    issues_of_law: list[IssueOfLaw] = Field(
        ...,
        description="""List of issues of law raise by accused. If party is 'Complainant',
        return empty list""",
    )


class IssueAnalysis(BaseModel):
    """
    Analysis of an issue of law

    Attributes:
        issue_of_law (str): The issue of law which is being studied
        is_valid (bool): Boolean, which states True if issue is correct, otherwise false
        reason (str): Reason as to why this issue has been considered True or False
    """

    issue_of_law: str = Field(
        ...,
        description="""The issue of law which is being studied""",
    )
    is_valid: bool = Field(
        ...,
        description="""Boolean, which states True if issue is correct, otherwise false""",
    )
    reason: str = Field(
        ...,
        description="""Proper description of why this issue of law is valid or invalid. Properly cite
        ILOCaseNo. of precedent cases and Laws/Legislations that were used to resolve this issue of law""",
    )
    precedent_referred_id: list[str] = Field(
        ...,
        description="""List of only ILOCaseNo identifier for cases that influenced resolution of this issue.
        Note you only need to return ILOCaseNo of cases that were used for the resoultion
        of this issue of law. Others should not be mentioned""",
    )


class IssuesAnalysis(BaseModel):
    """
    Analysis of all issues of laws

    Attributes:
        arguments (list[Argument]): Contains extracted arguments
        issues_of_law (list[IssueOfLaw]): List of issues of law
    """

    analysis_of_issues_of_law: list[IssueAnalysis] = Field(
        ...,
        description="""Analysis of each issue of law""",
    )


class ProvenIssue(BaseModel):
    """
    Analysis of an issue of fact

    Attributes:
        issue_of_fact (str): The issue of fact which is being studied
        is_proven (bool): Boolean, which states True if issue is proven by Complainant beyond
            reasonable doubt, otherwise False
        reason (str): Reason as to why this issue has been considered 'Proven' or 'Not Proven'
    """

    issue_of_fact: str = Field(
        ...,
        description="""The issue of fact which is being studied""",
    )
    is_proven: bool = Field(
        ...,
        description="""Boolean, which states True if issue is proven by Complainant beyond
            reasonable doubt, otherwise False""",
    )
    reason: str = Field(
        ...,
        description="""Proper legal reasoning as to why this issue of fact is considered
            proven or not proven.""",
    )


class ProvenIssues(BaseModel):
    """
    Analysis of all issues of facts

    Attributes:
        analysis_of_issues_of_facts (list[ProvenIssue]): List of all issues of facts that needs
            to be proven
    """

    analysis_of_issues_of_facts: list[ProvenIssue] = Field(
        ...,
        description="""List of all issues of facts that needs
            to be proven""",
    )


class MitigatingSentence(BaseModel):
    """
    Class provides format for mitigating sentence

    Attributes:
        mitigating_sentence (str): mitigated sentence to the accused. If there is no need for mitigation
            Return the original sentence as it is instead
        mitgating_reason (None| str): Reason for mitigating the original sentence.
            Returns None if original sentence will not be mitigated
    """

    mitgating_reason: None | str = Field(
        ...,
        description="""Reason for mitigating the original sentence. Returns None if original sentence
        will not be mitigated""",
    )
    mitigating_sentence: str = Field(
        ...,
        description="""Mitigated sentence to the accused. If there is no reason to mitigate
        the original sentence, return the original sentence exactly as it was mentioned""",
    )
