"""
This module contains agents responsible for
v2.0 judgement app
"""

from src.modules.llm_api import AIModel
from src.helper.helper import get_logger
from src.models.models_2.data_models import ValidationResult

from pydantic import BaseModel
from typing import Any
import logging

logger = get_logger(name=__name__, level=logging.DEBUG)

default_system_prompt = "You are a helpful assistant"


class BaseAgentInitialiser(object):
    """
    Base Class for agents providing constructor to initialise the agents
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str,
        response_model: BaseModel = None,
    ) -> None:
        self.model = model
        self.response_model = response_model
        self.system_prompt = system_prompt


class CaseSummarizer(BaseAgentInitialiser):
    """
    This agent takes in details, produces a summary of the current case
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
        )

    def set_system_prompt(self, system_prompt: str = default_system_prompt) -> None:
        """
        Method to change system prompt
        """
        self.system_prompt = system_prompt

    async def return_summary(self, instruction: str) -> str:
        """
        This function is used to get summary of the current case

        Attributes:
            instruction (str): String of instruction needed to create a good summary

        Returns:
            str: Summary of current step
        """
        logger.info("Creating summary of step")
        try:
            response = await self.model.generate_output(
                system_prompt=self.system_prompt,
                prompt=instruction,
                temperature=0.0,
            )
            return response.get("response", "")
        except Exception as e:
            logger.error(f"Encountered Error while creating summary: {e}")
            raise ValueError("Encountered Error while creating summary")


class FactExtractorComplaint(BaseAgentInitialiser):
    """
    This Agent is responsible to take in Complaint File and then
    Extract facts accordingly
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
        response_model: BaseModel = None,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
            response_model,
        )

    async def extract_facts(self, document_text: str) -> dict[str, Any]:
        """
        Takes in document text (eg. Complaint File), and then returns extracted facts

        Parameters:
            document_text (str): Text of Complaint File

        Returns:
            dict[str,Any]: Returns an instance of ChequeBounceCase styled facts
        """

        logger.info("Starting Extraction of (eg. Complaint File)")
        try:
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=self.system_prompt,
                    prompt=document_text,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=self.system_prompt,
                    prompt=document_text,
                    temperature=0.0,
                )

            return response

        except Exception as e:
            logger.error(f"Error extracting facts, refer to: {e}")
            raise ValueError("Error extracting facts from the Complaint File") from e


class EvidenceValidator(object):
    """
    Validator Class that checks for missing facts, does proper validation checks
    """

    @staticmethod
    def correct_cheques(extracted_facts: dict[str, Any]) -> None:
        """
        This removes cheques which might have been mentioned in the Complaint File but not necessarily were dishonoured

        Arguments:
            extracted_facts (dict[str, Any]): The extracted facts from the Complaint document

        Returns:
            dict[str, Any]: Corrected facts with proper cheques
        """

        if "Cheques" not in extracted_facts:
            return

        # Remove all cheques that are not found to be dishonoured
        temp_cheques_list = [
            cheque
            for cheque in extracted_facts["Cheques"]
            if cheque.get("ReasonForDishonour") is not None
            and cheque.get("ReasonForDishonour") != ""
        ]
        extracted_facts["Cheques"] = temp_cheques_list

    @staticmethod
    def check_for_missing_evidence(
        extracted_facts: dict[str, Any]
    ) -> tuple[bool, list[str]]:
        """
        This function takes in all the case facts, and then checks if the necessary evidences are present or not

        Arguments:
            extracted_facts (dict[str, Any]): The extracted facts from the Complaint document

        Returns:
            (bool, str): Returns a tuple of bool and str.
                Returns True if any evidence is missing, and along with what is missing,
                False if all required evidence is present
        """
        logger.info("Starting the check for missing Evidences")

        list_missing: list[str] = []
        # boolean that identifies if any element is missing or not
        bool_missing: bool = False

        for key in ["Cheques", "ProofofDelivery"]:
            if extracted_facts.get(key) == None or extracted_facts.get(key) == []:
                # This data was empty list
                bool_missing = True
                list_missing.append(f"{key}")

        for key in ["DemandNotice", "Debt"]:
            if (
                extracted_facts.get(key) == None
                or extracted_facts.get(key, {}).get("is_present", False) == False
            ):
                # This data was not found in document
                bool_missing = True
                list_missing.append(key)

        return (bool_missing, list_missing)

    from typing import Any, Optional, Tuple

    @staticmethod
    def validate_evidences(
        extracted_facts: dict[str, Any]
    ) -> tuple[bool, str, list[ValidationResult]]:
        """
        Validates all case facts and checks if necessary evidences are present.

        Args:
            extracted_facts: The extracted facts from the Complaint document
        Returns:
            Tuple of (is_invalid, message) where is_invalid is True if any evidence fails validation
        """
        logger.info("Starting to validate the Evidences")

        validators = [
            EvidenceValidator._validate_authority_documents,
            EvidenceValidator._validate_dishonour_memos,
            EvidenceValidator._validate_demand_notice,
            EvidenceValidator._validate_debt_amount,
            EvidenceValidator._validate_proof_of_delivery,
        ]

        result_bool: bool = False
        result_message: str = "The Evidences don't fail any tests"
        validation_steps: list[ValidationResult] = []

        for validator in validators:
            result = validator(extracted_facts)
            validation_steps.append(result)
            if result.is_invalid:
                result_bool = True
                result_message = result.message

        return result_bool, result_message, validation_steps

    @staticmethod
    def _validate_authority_documents(facts: dict[str, Any]) -> ValidationResult:
        """Validates board resolution or letter of authority if required."""
        petitioner = facts.get("Petitioner", {})
        letter_of_authority = facts.get("letter_of_authority", {})

        if petitioner.get("name", "") == "":
            return ValidationResult(
                is_invalid=True,
                message="Petitioner is not present in Complaint File, please provide correct file",
            )

        needs_authority = (
            petitioner.get("is_authority", False) is True
            and letter_of_authority is not None
            and not letter_of_authority.get("board_resolution_letter_authority")
        )

        if needs_authority == True:
            return ValidationResult(
                is_invalid=needs_authority,
                message="Board Resolution, Letter of Authority not found",
            )
        message: str = ""
        if petitioner.get("is_authority", False) == False:
            message = "Petitioner is not of Authority, hence Board Resolution/ Letter of Authority is not needed"
        else:
            message = "Petitioner is of Authority, Board Resolution/ Letter of Authority is present"

        return ValidationResult(
            is_invalid=False,
            message=message,
        )

    @staticmethod
    def _validate_dishonour_memos(facts: dict[str, Any]) -> ValidationResult:
        """Validates that all cheques have matching dishonour memos."""
        cheques = facts.get("Cheques", [])
        dishonour_memos = facts.get("DishonourMemos", [])

        if cheques == []:
            return ValidationResult(
                is_invalid=True,
                message="""Failed to compare Dishonour Memo with Cheque.\n
                Reason: Cheque not present in Complaint File""",
            )
        if dishonour_memos == []:
            return ValidationResult(
                is_invalid=True,
                message="""Failed to compare Dishonour Memo with Cheque.\n
                Reason: Dishonour Memo not present in Complaint File""",
            )

        memo_dict = {
            memo["ChequeNumber"]: memo["AmountDishonoured"] for memo in dishonour_memos
        }

        for cheque in cheques:
            cheque_num = cheque["ChequeNumber"]
            if (
                cheque_num not in memo_dict
                or cheque["TransactionAmount"] != memo_dict[cheque_num]
            ):
                return ValidationResult(
                    is_invalid=True,
                    message=f"Dishonour Memo Failed for Cheque: {cheque_num}",
                )

        return ValidationResult(
            is_invalid=False, message="No discrepency b/w Dishonour Memo and Cheques"
        )

    @staticmethod
    def _validate_demand_notice(facts: dict[str, Any]) -> ValidationResult:
        """Validates that demand notice matches at least one cheque."""
        cheques = facts.get("Cheques", [])
        demand_notice = facts.get("DemandNotice", {})

        if demand_notice == {} or demand_notice.get("is_present", False) == False:
            return ValidationResult(
                is_invalid=True,
                message="""Failed to compare Demand Notice with Cheque.\n
                Reason: Demand Notice is not present in Complaint File""",
            )

        if cheques == []:
            return ValidationResult(
                is_invalid=True,
                message="""Failed to compare Demand Notice with Cheque.\n
                Reason: Cheque not present in Complaint File""",
            )

        cheque_amount: float = 0
        message: str = "Cheques and Demand Notice are valid"
        is_invalid: bool = False

        for cheque in cheques:
            if cheque.get("ChequeNumber") not in demand_notice.get("NIIdentifier"):
                # This dishonoured cheque is not mentioned in demand notice
                # This Complaint is invalid

                is_invalid = True
                message = f"Cheque with Cheque Number {cheque.get('ChequeNumber')} not\
                    present in demand notice"

            # Else add the cheque amount
            cheque_amount += cheque.get("TransactionAmount")

        if is_invalid == False and cheque_amount != demand_notice.get(
            "AmountDishonoured"
        ):
            # The amount in dishonoured cheques is not equal to the amount in demand notice
            # This Complaint is invalid
            is_invalid = True
            message = f"Cheque Amounts don't match with Demand Notice Amount\n\
                Total dishonoured Cheque Amount: {cheque_amount}\n\
                Amount mentioned in Demand Notice: {demand_notice.get('AmountDishonoured')}"

        return ValidationResult(
            is_invalid=is_invalid,
            message=message,
        )

    @staticmethod
    def _validate_debt_amount(facts: dict[str, Any]) -> ValidationResult:
        """Validates that debt amount is consistent with dishonoured amounts."""
        cheques = facts.get("Cheques", [])
        debt = facts.get("Debt", {})
        principal_amount = debt.get("principal_amount")

        if debt == {} or debt.get("is_present", False) == False:
            return ValidationResult(
                is_invalid=True,
                message="""Failed to compare Debt Principal Amount with Cheque Amount.\n
                Reason: Information about Debt not present in Complaint File""",
            )

        if cheques == []:
            return ValidationResult(
                is_invalid=True,
                message="""Failed to compare Debt Principal Amount with Cheque Amount.\n
                Reason: Cheque not present in Complaint File""",
            )

        if principal_amount is None:
            return ValidationResult(
                is_invalid=False,
                message="Principal amount of Debt is not mentioned in Complaint",
            )

        dishonoured_amount = sum(cheque["TransactionAmount"] for cheque in cheques)

        if principal_amount < dishonoured_amount:
            return ValidationResult(
                is_invalid=principal_amount < dishonoured_amount,
                message="Debt mentioned in complaint file is less than cheque dishonoured amount mentioned",
            )
        return ValidationResult(
            is_invalid=False,
            message="Debt Amount is more than the dishonoured cheque(s) amount(s)",
        )

    @staticmethod
    def _validate_proof_of_delivery(facts: dict[str, Any]) -> ValidationResult:
        """Validates that proof of delivery exists."""
        proof_of_delivery = facts.get("ProofofDelivery", [])

        if len(proof_of_delivery) == 0:
            return ValidationResult(
                is_invalid=True,
                message="Failed to find existence of Proof of Delivery in Complaint",
            )
        return ValidationResult(
            is_invalid=False,
            message="Proof of delivery of Demand Notice is present in Complaint",
        )


class DocumentSummarizer2(BaseAgentInitialiser):
    """
    Given a document text (eg. Complaint File, etc.), summarize the document
    and returns it
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
        response_model: BaseModel = None,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
            response_model,
        )

    async def summarize_document(self, document_text: str) -> dict[str, Any]:
        """
        Method to Summarize Document

        Arguments:
            document_text (str): The text that needs to be summarised

        Returns:
            dict[str,Any]: Dictionary Containing summary in key "response"
        """

        logger.info("Starting Summarization of document(eg. Complaint File)")
        try:
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=self.system_prompt,
                    prompt=document_text,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=self.system_prompt,
                    prompt=document_text,
                    temperature=0.0,
                )

            return response

        except Exception as e:
            logger.error(
                f"Error performing the summarization of the document, refer: {e}"
            )
            raise ValueError("Error creating summary of document")


class CrossExamineFacts(BaseAgentInitialiser):
    """
    This Agent is responsible for looking at the existing facts, and checking via the cross examine file, if the
    facts are doubtful or not
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
        response_model: BaseModel = None,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
            response_model,
        )

    async def cross_examine_facts(
        self,
        facts: dict[str, Any],
        cross_examine_text: str,
        party_type: str = "Complaint",
    ) -> dict[str, Any]:
        """
        Taking in facts and text for cross examination, checks whether the facts/evidences are
        'Doubtful' or not. Also Frames Issues of Facts for the doubtful evidences

        Arguments:
            facts (dict[str,Any]): The initial extracted facts that are being cross questioned here
            cross_examine_text (str): The document that contains questioning of the evidences.

        Returns:
            dict[str, Any]: Contains evidences which are marked as 'Doubtful'. Also contains Reasoning
                as to why that evidence is marked doubtful
            party_type (str): Tells if the evidence is for Complainant or Accused
        """

        logger.info("Examining the Facts")
        try:
            dict_party_type = {
                "Complaint": "Complainant",
                "Accused": "Accused",
            }
            party_type = dict_party_type.get(party_type, "Complainant")
            sys_prompt = self.system_prompt.format(evidences=facts, party=party_type)
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=cross_examine_text,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=cross_examine_text,
                    temperature=0.0,
                )
            return response

        except Exception as e:
            logger.error(f"Error performing examination of the facts, refer: {e}")
            raise ValueError("Error performing examination of the facts")


class ArgumentExtractorComplaint(BaseAgentInitialiser):
    """
    This Agent is responsible to take in Argument File of Complainant/Accused and then
    Extract facts accordingly
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
        response_model: BaseModel = None,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
            response_model,
        )

    async def extract_arguments(self, document_text: str, party: str) -> dict[str, Any]:
        """
        Takes in arguments file, and then returns arguments and issues of laws

        Parameters:
            document_text (str): Text for Arguments File
            party (str): tells if the arguments are of Complainant/Accused

        Returns:
            dict[str,Any]: Returns an instance of ChequeBounceCase styled facts
        """

        logger.debug("Starting to extract arguments")
        try:
            sys_prompt = self.system_prompt.format(party=party)
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=document_text,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=document_text,
                    temperature=0.0,
                )

            return response

        except Exception as e:
            logger.error(f"Error extracting arguments, refer to: {e}")
            raise ValueError(
                "Error extracting arguments from the Arguments File"
            ) from e


class AnalyseIssuesOfLaw(BaseAgentInitialiser):
    """
    This Agent is responsible to analyse all issues of laws and tell if they are valid or not
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
        response_model: BaseModel = None,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
            response_model,
        )

    async def analyse_issue_law(
        self, case_details: str, precedent_cases: str, issues_of_laws: str
    ) -> dict[str, Any]:
        """
        Given brief case details (in json format), issues of laws, precedent cases, this agent analyses
        if the issues of law raised by the accused are valid or not

        Attributes:
            case_details (str): In json format, brief details about the case details.
            issues_of_laws (str): Issues of laws raised by accused
            precedent_cases (str): Contains facts and results of precedent cases that might be similar to
                current case

        Returns:
            dict[str, Any]: Issues of laws and their resolution
        """

        logger.debug("Starting analysis of Issues of law")
        try:
            sys_prompt = self.system_prompt.format(
                case_details=case_details, precedent_cases=precedent_cases
            )
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=issues_of_laws,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=issues_of_laws,
                    temperature=0.0,
                )

            return response

        except Exception as e:
            logger.error(f"Error analysing issues of law, refer to: {e}")
            raise ValueError("Error analysing issues of law") from e

    async def analyse_list_issue_of_laws(
        self,
        case_details: str,
        precedent_cases_list: list[str],
        issues_of_laws: list[str],
    ) -> dict[str, Any]:
        """
        Takes in a list of issue of laws, list of relevant precedent cases, case details

        Attributes:
            case_details (str): In json format, brief details about the case details.
            issues_of_laws (list[str]): Issues of laws raised by accused
            precedent_cases (list[str]): Contains facts and results of precedent cases that might be similar to
                current issue of law

        Returns:
            dict[str, Any]: Issues of laws and their resolution
        """
        output_analysis = []
        assert len(precedent_cases_list) == len(issues_of_laws)
        for i, issue in enumerate(issues_of_laws):
            current_analysis = await self.analyse_issue_law(
                case_details=case_details,
                precedent_cases=precedent_cases_list[i],
                issues_of_laws=issue,
            )
            output_analysis.append(current_analysis)

        return {
            "analysis_of_issues_of_law": output_analysis,
        }


class ProveIssueFacts(BaseAgentInitialiser):
    """
    This Agent is responsible to analyse all issues of facts and tell if they are Proven or Not Proven
    """

    def __init__(
        self,
        model: AIModel,
        system_prompt: str = default_system_prompt,
        response_model: BaseModel = None,
    ) -> None:
        super().__init__(
            model,
            system_prompt,
            response_model,
        )

    async def prove_issue_fact(
        self,
        complainant_facts: dict[str, Any],
        issues_of_facts: str,
        complainant_arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Given complainant's facts, arguments and issues in complainant's facts, this agent
        tries to see if the issues of facts are proven or not

        Attributes:
            complainant_facts (dict[str, Any]): Facts/Evidences provided by complainant
            issues_of_facts (str): Issue of facts raised during
                cross examination of Complainant
            complainant_arguments (dict[str, Any]): Arguments provided by complainant to prove the
                issues of facts

        Returns:
            dict[str, Any]: Marked Issues as 'Proven' or 'Not Proven'
        """

        logger.debug("Starting Check for Proving issues of facts")
        try:
            sys_prompt = self.system_prompt.format(
                complainant_facts=complainant_facts,
                complainant_arguments=complainant_arguments,
            )
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=issues_of_facts,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=issues_of_facts,
                    temperature=0.0,
                )

            return response

        except Exception as e:
            logger.error(f"Error proving issues of facts, refer to: {e}")
            raise ValueError("Error proving issues of facts") from e
