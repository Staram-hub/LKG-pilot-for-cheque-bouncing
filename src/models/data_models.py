"""
This Module contains data models for the data that would be
extracted from an input document.
"""

from pydantic import BaseModel, Field
from typing import Optional, List


class Case(BaseModel):
    """
    This class represents the data model for a legal case.

    Attributes:
        CaseID (str): The ID of the case.
        Title (str): The title of the case.
        Court (str): The court where the case is being heard.
        Judge (str): The judge presiding over the case.
        FilingDate (str): The filing date of the case.
        Status (str): The current status of the case.
    """

    CaseID: str = Field(..., description="The ID of the case.")
    Title: str = Field(..., description="The title of the case.")
    Court: str = Field(..., description="The court where the case is being heard.")
    Judge: str = Field(..., description="The judge presiding over the case.")
    FilingDate: str = Field(..., description="The filing date of the case.")
    Status: str = Field(..., description="The current status of the case.")


class Petitioner(BaseModel):
    """
    This class contains data models for the petitioner.

    Attributes:
        name (str): The name of the petitioner.
        is_company (str): The company or individual of the petitioner.
        Role (str): If the petitioner is drawer or payee.
    """

    name: str = Field(..., description="The name of the petitioner.")
    is_company: bool = Field(
        ...,
        description="Is True if the Petitioner is a company. Is False if Petitioner is/are an \
        individual/group of individuals",
    )
    Role: str = Field(..., description="If the petitioner is drawer or payee.")


class Respondent(BaseModel):
    """
    This class contains data models for the respondent.

    Attributes:
        name (str): The name of the respondent.
        is_company (str): The company or individual of the respondent.
        Role (str): If the respondent is drawer or payee.
    """

    name: str = Field(..., description="The name of the respondent.")
    is_company: bool = Field(
        ...,
        description="Is True if the Respondent is a company. Is False if Respondent is/are an \
        individual/group of individuals",
    )
    Role: str = Field(..., description="If the respondent is drawer or payee.")


class NegotiableInstrument(BaseModel):
    """
    This class represents the data model for a negotiable instrument.

    Attributes:
        Type (str): Type of instrument: cheque, promissory note, bill of exchange.
        Amount (float): Monetary amount specified in the instrument.
        Date (str): Date of the instrument.
        Drawer (str): Person who writes the instrument.
        Drawee (str): Person/institution expected to pay the amount.
        Payee (str): Person to whom the instrument is payable.
        DueDate (str): Date by which the payment should be made.
        Status (str): Status of the instrument: cleared, bounced, pending.
        Executant (Optional[str]): Executant of NI in case if the drawer is a company.
        Currency (str): Currency of the instrument.
        ContractualElement (Optional[str]): Contractual element of the instrument.
        Jurisdiction (Optional[str]): Jurisdiction of the instrument.
        Commitment (Optional[str]): Commitment of the instrument.
    """

    Type: str = Field(
        ..., description="Type of instrument: cheque, promissory note, bill of exchange"
    )
    Amount: float = Field(
        ..., description="Monetary amount specified in the instrument"
    )
    Date: str = Field(..., description="Date of the instrument")
    Drawer: str = Field(..., description="Person who writes the instrument")
    Drawee: str = Field(
        ..., description="Person/institution expected to pay the amount"
    )
    Payee: str = Field(..., description="Person to whom the instrument is payable")
    DueDate: str = Field(..., description="Date by which the payment should be made")
    Status: str = Field(
        ..., description="Status of the instrument: cleared, bounced, pending"
    )
    Executant: Optional[str] = Field(
        ..., description="Executant of NI in case if the drawer is a company"
    )
    Currency: str = Field(..., description="Currency of the instrument")
    ContractualElement: Optional[str] = Field(
        ..., description="Contractual element of the instrument"
    )
    Jurisdiction: Optional[str] = Field(
        ..., description="Jurisdiction of the instrument"
    )
    Commitment: Optional[str] = Field(..., description="Commitment of the instrument")


class Cheque(BaseModel):
    """
    This class represents the data model for a cheque.

    Attributes:
        TransactionAmount (float): Transaction Amount.
        DateOfIssue (str): Date of issue of Cheque.
        DateOfPresentment (str): Date of Presentment of Cheque.
        DateOfReceiptOfInformationOfDishonor (str): Date of Receipt of Information of Dishonor.
        ChequeNumber (str): Cheque Number.
        BankInformation (str): Bank Information (which banks were involved in the transaction
            along with their branches).
        ReasonForDishonour (Optional[str]): Reason for Dishonour.
    """

    TransactionAmount: float = Field(..., description="Transaction Amount")
    DateOfIssue: str = Field(..., description="Date of issue of Cheque")
    DateOfPresentment: str = Field(..., description="Date of Presentment of Cheque")
    DateOfReceiptOfInformationOfDishonor: str = Field(
        ..., description="Date of Receipt of Information of Dishonor"
    )
    ChequeNumber: int = Field(..., description="Cheque Number")
    BankInformation: str = Field(
        ...,
        description="Bank Information (which banks were involved in the transaction along with their branches)",
    )
    ReasonForDishonour: Optional[str] = Field(..., description="Reason for Dishonour")


class DemandNotice(BaseModel):
    """
    This class represents the data model for a demand notice.

    Attributes:
        IssueDate (str): Date of Issue of Demand Notice.
        NIIdentifier (str): Identifier of the Negotiable Instrument for which the Demand Notice is issued.
        ReasonForNotice (str): Reason for issuing the Demand Notice.
        ChequeBounceDate (Optional[str]): Date of Bounce of Cheque, if Cheques are involved.
    """

    IssueDate: str = Field(..., description="Date of Issue of Demand Notice")
    NIIdentifier: str = Field(
        ...,
        description="Identifier of the Negotiable Instrument for which the Demand Notice is issued",
    )
    ReasonForNotice: str = Field(
        ..., description="Reason for issuing the Demand Notice"
    )
    ChequeBounceDate: Optional[str] = Field(
        ..., description="Date of Bounce of Cheque, if Cheques are involved"
    )


class Evidence(BaseModel):
    """
    This class represents the data model for evidence.

    Attributes:
        Type (str): Type of Evidence: document, witness testimony.
        Date (str): Date of Evidence.
        Source (str): Source of Evidence.
        Summary (str): Summary of Evidence.
        PresentedBy (str): Which Party presented the evidence.
    """

    Type: str = Field(..., description="Type of Evidence: document, witness testimony")
    Date: str = Field(..., description="Date of Evidence")
    Source: str = Field(..., description="Source of Evidence")
    Summary: str = Field(..., description="Summary of Evidence")
    PresentedBy: str = Field(..., description="Which Party presented the evidence")


class ChequeBounceCase(BaseModel):
    """
    This class represents the data model for a cheque bounce case.

    Attributes:
        CaseDetails (Case): Details of the case.
        Petitioner (Petitioner): Details of the petitioner.
        Respondent (Respondent): Details of the respondent.
        NegotiableInstruments (list[NegotiableInstrument]): List of negotiable instruments involved.
        Cheques (list[Cheque]): List of cheques involved.
        DemandNotice (DemandNotice): Details of the demand notice.
        Evidences (list[Evidence]): List of evidences presented in the case.
    """

    CaseDetails: Case
    Petitioner: Petitioner
    Respondent: Respondent
    NegotiableInstruments: list[NegotiableInstrument]
    Cheques: list[Cheque]
    DemandNotice: DemandNotice
    Evidences: list[Evidence]


class LegalReasoningResponse(BaseModel):
    """
    This class represents the data model for the response of legal reasoning.

    Attributes:
        Verdict (str): Indicates whether the NIA Act is applicable or not.
        Applicable (bool): Boolean value indicating if the NIA Act is applicable.
        Reasoning (str): Detailed reasoning for the verdict.
    """

    Verdict: str = Field(..., description="Is NIA Act Applicable or not")
    Applicable: bool = Field(..., description="If the NIA Act is applicable or not")
    Reasoning: str = Field(..., description="The reasoning for the verdict")


class ReasoningEvaluationResponse(BaseModel):
    """
    Data model for the response of reasoning evaluation.

    Attributes:
        answer (bool): The boolean value indicating the evaluation result.
        reason (str): The reasoning behind the evaluation result.
    """

    answer: bool
    reason: str


class InconsistencyModel(BaseModel):
    """
    Data model for representing inconsistencies in values.

    Attributes:
        is_inconsistent (bool): Indicates if there are inconsistencies present.
        inconsistent_values (Optional[dict[str, str]]): Dictionary of inconsistent values if present.
    """

    is_inconsistent: bool
    inconsistent_values: Optional[dict[str, str]]


# Below are models for Judgement Process


class MissingInformationResponse(BaseModel):
    """
    Data model for the response of missing information.

    Attributes:
        is_missing_information (bool): Boolean value indicating if there is missing information.
        missing_information (list[str]): The list of missing information.
    """

    is_missing_information: bool = Field(
        ...,
        description="Boolean value indicating if there is missing information",
    )
    missing_information: list[str] = Field(
        ...,
        description="The list of missing information, if any. If no information is missing \
            return empty list",
    )


class LegilativeSections(BaseModel):
    """
    Data Model for retrieving relevant Sections applicable to a specific legal case.
    This model contains a list of sections that are deemed pertinent based on the
    analysis of the case facts and legal context.
    """

    sections: list[str] = Field(
        ..., description="A list of relevant legal sections applicable to the case."
    )


class LegalAnalysis(BaseModel):
    """
    Represents the analysis of a legal case.
    """

    factual_analysis: str = Field(
        ...,
        description="Summary of key facts and their relation to applicable laws.",
    )
    precedent_comparison: str = Field(
        ...,
        description="Comparison of the current case with precedent cases.",
    )
    legal_reasoning: str = Field(
        ...,
        description="Reasoning on how laws and precedents apply to the case.",
    )
    conclusion: str = Field(
        ...,
        description="Summary of the legal opinion based on the analysis.",
    )
