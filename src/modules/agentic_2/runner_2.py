"""
This module contains runners that run the respective
pipeline flows
"""

from src.modules.llm_api import AIModel, OpenAIEmbedder
from src.helper.helper import get_logger, calculate_file_hash

# Import all the helper functions
from src.modules.preprocessing_models import (
    BlobDatabase,
    simple_image_extract,
)

# Import required agents for runners
from src.modules.agentic_2.extraction import (
    FactExtractorComplaint,
    EvidenceValidator,
    DocumentSummarizer2,
    CrossExamineFacts,
    ArgumentExtractorComplaint,
    AnalyseIssuesOfLaw,
    ProveIssueFacts,
    CaseSummarizer,
)

# Import neo4j to retrieve data
from src.modules.retrieve_neo4j import Neo4jDatabaseUpload, Neo4jSearchPrecedent

# Import Data Models
from src.models.models_2 import data_models

# Import prompts file
from src.prompts.prompts_2 import prompts
from src.prompts.prompts_2 import summary_prompts

# Import standard libraries
import logging
from typing import Any
import asyncio
import json

logger = get_logger(name=__name__, level=logging.DEBUG)


class BaseRunnerClass(object):
    """
    Base Class for runner agents providing base constructor
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        self.model = model
        self.state_id = state_id
        self.blob_database = BlobDatabase()
        self.step_summarizer = CaseSummarizer(model=model)

        # PDF text extraction via pytesseract + pdf2image
        logger.debug("Using Pytesseract for PDF text extraction")
        self.image_to_text = simple_image_extract()

    async def extract_document_text(self, document_text: bytes) -> str:
        """
        Extracts text from the provided document text and handles storage in BlobDatabase.

        Args:
            document_text (bytes): The document text to extract text from.

        Returns:
            str: The extracted text from the document.

        Raises:
            Exception: If there is an issue with blob existence check or data retrieval/upload.
        """
        file_hash = calculate_file_hash(document_text)
        if await self.blob_database.blob_exists(file_hash):
            logger.debug(f"Information Exists in blob, hash: {file_hash}")
            return await self.blob_database.retrieve_data(query=file_hash)
        else:
            logger.debug(f"Information Does not Exist in blob, hash: {file_hash}")
            extracted_text = await self.image_to_text.extract_images(
                pdf_file=document_text
            )
            await self.blob_database.upload_data(
                data=extracted_text, blob_name=file_hash
            )
            return extracted_text

    @staticmethod
    async def extract_facts(
        document_text: str, fact_extractor: FactExtractorComplaint
    ) -> dict[str, Any]:
        """Extracts facts from the provided document text.

        Args:
            document_text (str): The text of the document to extract facts from.
            fact_extractor (FactExtractorComplaint): Agent that extracts facts

        Returns:
            dict[str, Any]: A dictionary containing the extracted facts.

        Raises:
            None
        """
        logger.debug("Extracting facts from the document text")
        return await fact_extractor.extract_facts(document_text)


######################################################
#          Complaint File Runner                     #
######################################################


class RunnerComplaintFile(BaseRunnerClass):
    """
    Runner Agent that executes the pipeline when we upload the Complaint File
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        super().__init__(model, state_id)

        self.neo4j_database = Neo4jDatabaseUpload()
        self.fact_extractor = FactExtractorComplaint(
            model=self.model,
            response_model=data_models.ChequeBounceCase1,
            system_prompt=prompts.prompt_for_extracting_case_information,
        )
        self.proof_of_delivery_extractor = FactExtractorComplaint(
            model=self.model,
            response_model=data_models.ChequeBounceCase2,
            system_prompt=prompts.prompt_for_extracting_proof_of_delivery,
        )
        self.validate_evidence_agent = EvidenceValidator()
        self.document_summarizer = DocumentSummarizer2(
            model=self.model,
            system_prompt=prompts.system_prompt_for_summarizing_documents,
        )

    async def missing_message_process(
        self, extracted_facts: dict[str, Any], missing_element: list[str]
    ) -> dict[str, Any]:
        # Stop the process, missing evidence found
        instruction = summary_prompts.prompt_instruction_missing_info.format(
            case_facts=extracted_facts, missing_element=missing_element
        )
        summary = await self.step_summarizer.return_summary(instruction=instruction)
        missing_element_string: str = ", ".join(missing_element)
        return {
            "complaint_step_summary": summary,
            "Validation": f"The following evidence is(are) missing: {missing_element_string}",
            "Reason": "Complaint Dismissed. Reason: Insufficient Evidence",
        }

    async def invalid_evidence(
        self, extracted_facts: dict[str, Any], validation_reason: str
    ) -> dict[str, Any]:
        # Stop the process, validation test has failed
        instruction = summary_prompts.prompt_instruction_invalid_evidences.format(
            case_facts=extracted_facts, validation_reason=validation_reason
        )
        summary = await self.step_summarizer.return_summary(instruction=instruction)

        return {
            "complaint_step_summary": summary,
        }

    @staticmethod
    def fix_dictionary(copy_working_dictionary: dict[str, Any]) -> None:
        """
        Converts demand notices' Identifier element to string so that
        we can upload it to neo4j

        Attributes:
            copy_extracted_facts (dict[str, Any]): Copy of extracted facts from the document
        """
        if (
            copy_working_dictionary.get("DemandNotice", {}) != {}
            and copy_working_dictionary.get("DemandNotice", {}).get("NIIdentifier", [])
            != []
        ):
            copy_working_dictionary["DemandNotice"]["NIIdentifier"] = json.dumps(
                copy_working_dictionary.get("DemandNotice", {}).get("NIIdentifier", [])
            )

    async def run(self, document_text: bytes) -> dict[str, Any]:
        """
        Run the pipeline for Complaint File

        Parameters:
            document_text (bytes): The Document text to extract information from

        Returns:
            dict[str, Any]: A dictionary containing extracted facts, and document summary of the complaint file.

        Raises:
            Exception: If an error occurs during the Complaint process.
        """

        logger.info("Starting Complaint Process")
        try:
            # Step 0: Extract the text
            extracted_text = await self.extract_document_text(
                document_text=document_text
            )

            # Create a task to asynchronously get document summary
            complaint_summary_task = asyncio.create_task(
                self.document_summarizer.summarize_document(
                    document_text=extracted_text
                )
            )

            # Step 1: Extract Facts
            results = await asyncio.gather(
                self.extract_facts(
                    document_text=extracted_text,
                    fact_extractor=self.fact_extractor,
                ),
                self.extract_facts(
                    document_text=extracted_text,
                    fact_extractor=self.proof_of_delivery_extractor,
                ),
            )
            logger.debug("Finished Extracting Facts")

            extracted_facts = {**results[0], **results[1]}
            del results

            # Step 1.1 Remove unecessary cheques which are not dishonoured
            self.validate_evidence_agent.correct_cheques(
                extracted_facts=extracted_facts
            )

            # Upload the facts to Blob Database
            logger.info("Uploading facts to Blob")
            working_dictionary = {
                "complainant_extracted_facts": extracted_facts,
                "reason_for_acquittal": [],
            }

            # Step 2: Start Validation process of evidences
            # Step 2.1: Check for missing evidences, if yes return missing evidence
            validation_error, missing_element = (
                self.validate_evidence_agent.check_for_missing_evidence(
                    extracted_facts=extracted_facts
                )
            )

            # Step 2.2: Proper Validation of Evidences
            validation_test, validation_reason, validation_list = (
                self.validate_evidence_agent.validate_evidences(
                    extracted_facts=extracted_facts
                )
            )

            if (validation_error | validation_test) == True:
                missing_dict: dict[str, Any] = {}
                invalid_dict: dict[str, Any] = {}
                return_dict: dict[str, Any] = {
                    "validation_bool": validation_error,
                    "missing_evidence": False,
                    "extracted_facts": extracted_facts,
                    "Validation": "",
                }

                if validation_error:
                    missing_dict = await self.missing_message_process(
                        extracted_facts=extracted_facts,
                        missing_element=missing_element,
                    )
                    return_dict["missing_evidence"] = True
                    return_dict["Validation"] += missing_dict.get("Validation", "")

                # check for validation tests
                if validation_test:
                    invalid_dict = await self.invalid_evidence(
                        extracted_facts=extracted_facts,
                        validation_reason=validation_reason,
                    )
                    return_dict["validation_list"] = validation_list

                summary: str = (
                    missing_dict.get("complaint_step_summary", "")
                    + "  \n\n"
                    + invalid_dict.get("complaint_step_summary", "")
                )
                return_dict["complaint_step_summary"] = summary

                return return_dict

            # await document summary task and uploading facts to blob task
            document_summary: str = (await complaint_summary_task).get("response", "")

            # Upload the document summary of Complaint File
            working_dictionary.update(
                {"complainant_document_summary": document_summary}
            )
            document_summary_blob_name: str = f"{self.state_id}/case"

            copy_working_dictionary = extracted_facts.copy()

            self.fix_dictionary(copy_working_dictionary)

            await asyncio.gather(
                self.blob_database.upload_data(
                    data=json.dumps(working_dictionary),
                    blob_name=document_summary_blob_name,
                ),
                self.neo4j_database.upload_case_data(
                    case_data=copy_working_dictionary,
                    case_id=copy_working_dictionary.get("CaseDetails", {}).get(
                        "CaseID", None
                    ),
                ),
            )

            return {
                "chat_id": self.state_id,
                "validation_bool": False,
                "Validation": validation_reason,
                "validation_list": validation_list,
                "extracted_facts": extracted_facts,
                "document_summary": document_summary,
            }
        except Exception as e:
            logger.error(f"Error in Complaint Process: {e}")
            raise ValueError("Error in Complaint Process")


######################################################
#          Cross Examination Runner                  #
######################################################


class RunnerCrossExaminerProcess(BaseRunnerClass):
    """
    Runner for Cross Examination Process
    """

    def __init__(
        self,
        model: AIModel,
        state_id: str,
    ) -> None:
        super().__init__(model=model, state_id=state_id)

        self.neo4j_database = Neo4jDatabaseUpload()

        # Agent responsible for cross examining
        self.cross_examiner_agent = CrossExamineFacts(
            model=model,
            system_prompt=prompts.system_prompt_for_cross_examining_facts,
            response_model=data_models.ListDoubtfulElements,
        )

    async def run(
        self, document_text: bytes, type_of_examination: str = "Complaint"
    ) -> dict[str, Any]:
        """
        Run the pipeline for Cross Examine File

        Parameters:
            document_text (bytes): The Document text to extract information from
            type_of_examination (str): Tells if the examination is for complainant or the accused. Can
                be either "Complaint" or "Accused"

        Returns:
            dict[str, Any]: A dictionary containing extracted facts, and document summary of the complaint file.

        Raises:
            Exception: If an error occurs during the Complaint process.
        """

        logger.info("Starting Cross Examination Process")
        try:
            # Retrieval query
            blob_name = f"{self.state_id}/case"
            # accused_extracted_facts
            # complainant_extracted_facts
            facts_dictionary_name = type_of_examination.lower() + "_extracted_facts"
            if await self.blob_database.blob_exists(blob_name) == False:
                raise FileNotFoundError(
                    f"The file '{blob_name}' in blob was not found."
                )

            # Step 0: Extract the text
            cross_examine_text = await self.extract_document_text(
                document_text=document_text
            )

            case_data = await self.blob_database.retrieve_data(query=blob_name)

            case_data = json.loads(case_data)
            facts = case_data[facts_dictionary_name]

            # Step 1: Cross Examine the facts
            doubtful_elements = await self.cross_examiner_agent.cross_examine_facts(
                facts=facts,
                cross_examine_text=cross_examine_text,
                party_type=type_of_examination,
            )

            # Step 2: Upload Doubtful element to Blob
            # Note: We override previous issues of facts, if they exists

            logger.info("Uploading issues of facts to database")
            file_name = f"{self.state_id}/case"
            case_data.update(
                {type_of_examination.lower() + "_doubtful_elements": doubtful_elements}
            )
            await asyncio.gather(
                self.blob_database.upload_data(
                    data=json.dumps(case_data),
                    blob_name=file_name,
                ),
                self.neo4j_database.upload_list_elements(
                    upload_dict=doubtful_elements,
                    key="list_doubtful_elements",
                    case_id=case_data.get("complainant_extracted_facts", {})
                    .get("CaseDetails", {})
                    .get("CaseID", None),
                ),
            )

            return {
                "chat_id": self.state_id,
                type_of_examination.lower() + "_doubtful_elements": doubtful_elements,
            }

        except Exception as e:
            logger.error(f"Error in Cross Examining Process: {e}")
            raise ValueError("Error in Cross Examining Process")


######################################################
#          Accused Facts Runner                      #
######################################################


class RunnerAccusedFile(BaseRunnerClass):
    """
    Runner agent for accused evidence file
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        super().__init__(model, state_id)

        self.neo4j_database = Neo4jDatabaseUpload()

        self.fact_extractor = FactExtractorComplaint(
            model=self.model,
            response_model=data_models.AccusedEvidences,
            system_prompt=prompts.system_prompt_for_accused_facts,
        )

    async def run(self, document_text: bytes) -> dict[str, Any]:
        """
        Run the pipeline for Complaint File

        Parameters:
            document_text (bytes): The Document text to extract information from

        Returns:
            dict[str, Any]: A dictionary containing extracted facts, and document summary of the complaint file.

        Raises:
            Exception: If an error occurs during the Complaint process.
        """

        logger.info("Starting Accused Facts Process")
        try:
            blob_name = f"{self.state_id}/case"
            if await self.blob_database.blob_exists(blob_name) == False:
                raise FileNotFoundError(
                    f"The file '{blob_name}' in blob was not found."
                )
            # Step 0: Extract the text
            extracted_text = await self.extract_document_text(
                document_text=document_text
            )

            extracted_facts = await self.fact_extractor.extract_facts(
                document_text=extracted_text
            )

            logger.info("Uploading to Database")
            case_data = json.loads(
                await self.blob_database.retrieve_data(query=blob_name)
            )
            case_data.update({"accused_extracted_facts": extracted_facts})
            file_name = f"{self.state_id}/case"

            await asyncio.gather(
                self.blob_database.upload_data(
                    data=json.dumps(case_data),
                    blob_name=file_name,
                ),
                self.neo4j_database.upload_list_elements(
                    upload_dict=extracted_facts,
                    key="evidences",
                    case_id=case_data.get("complainant_extracted_facts", {})
                    .get("CaseDetails", {})
                    .get("CaseID", None),
                ),
            )

            return {
                "chat_id": self.state_id,
                "accused_facts": extracted_facts,
            }

        except Exception as e:
            logger.error(f"Error in Accused Process: {e}")
            raise ValueError("Error in Accused Process")


######################################################
#          Arguments Process Runner                  #
######################################################


class RunnerArgumentsProcess(BaseRunnerClass):
    """
    This class is responsible for processing arguments file for each side
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        # Initialise llm model, set state id, and set database
        super().__init__(model, state_id)
        self.neo4j_database = Neo4jDatabaseUpload()

        self.argument_extractor = ArgumentExtractorComplaint(
            model=self.model,
            response_model=data_models.Arguments,
            system_prompt=prompts.system_prompt_for_extracting_arguments,
        )

    def __initiate_stage_2(self) -> None:
        """
        If both arguments file are present, then we need to set new agents that will be used for
        next steps
        """
        openai_embedder = OpenAIEmbedder()
        self.retrieve_precedent_cases = Neo4jSearchPrecedent(embedder=openai_embedder)
        self.issues_analyser = AnalyseIssuesOfLaw(
            model=self.model,
            response_model=data_models.IssueAnalysis,
            system_prompt=prompts.system_prompt_to_validate_issues_of_laws,
        )

    def __check_for_resolution_of_evidences(
        self, resolution_of_issues_of_law: dict[str, Any]
    ) -> tuple[bool, list[str]]:
        """
        This function checks if the any issue of law is true, if yes, return False, meaning we
        don't proceed to resolving evidences. If True, we move to resolution of evidences

        Arguments:
            resolution_of_issues_of_law (dict[str,Any]): list of resolution of Accused's
                issues of laws

        Return:
            bool: True, if all issues of laws are invalid, else False
        """
        acquit_issues_of_laws = []
        state_of_issue_of_law = True
        for resolution in resolution_of_issues_of_law.get(
            "analysis_of_issues_of_law", []
        ):
            # If is_valid key not present, assume that issue of law is not valid
            if resolution.get("is_valid", False) == True:
                # This issue of law is true, no need to further process
                state_of_issue_of_law = False
                acquit_issues_of_laws.append(
                    resolution.get("issue_of_law", "")
                    + " Reason: "
                    + resolution.get("reason", "")
                )
        return (state_of_issue_of_law, acquit_issues_of_laws)

    @staticmethod
    def __prepare_issue_of_laws(case_data: dict[str, Any]) -> list[str]:
        """
        Prepares input for analysing issues of laws. Converts the list of issue of laws to
        list of string
        """
        issues_of_law_dict = case_data.get("accused_arguments", {}).get(
            "issues_of_law", [""]
        )
        issues_of_law: list[str] = [
            issue_of_law.get("issue_of_law", "") for issue_of_law in issues_of_law_dict
        ]

        return issues_of_law

    @staticmethod
    def __prepare_precedent_cases(prec_cases: list[list[dict[str, Any]]]) -> list[str]:
        """
        Prepares input for precedent cases
        """
        output_prec_cases = [json.dumps(prec_case) for prec_case in prec_cases]

        return output_prec_cases

    @staticmethod
    def __prepare_reason_summary(
        resolution_of_issues_of_law: dict[str, Any],
        precedent_cases: list[list[dict[str, Any]]],
    ) -> str:
        """
        Prepares a readable string for reason of acquittal for frontend
        """
        reasons_summary: str = "Resolution of issue of laws:  \n\n"

        # Attach precedent cases retrieved for each issue of law
        for i, resolution in enumerate(
            resolution_of_issues_of_law.get("analysis_of_issues_of_law", [])
        ):
            resolution["precedent_cases_extracted"] = precedent_cases[i]
            reasons_summary += (
                "**Issue of Law "
                + str(i + 1)
                + ": "
                + resolution.get("issue_of_law", "")
                + "**  \nIs Issue of Law Valid: "
                + str(resolution.get("is_valid", False))
                + "  \nReason: "
                + resolution.get("reason", "")
                + "\n\n"
            )
        return reasons_summary

    async def __upload_arguments_neo4j(
        self,
        case_data: dict[str, Any],
        party: str,
        key: str,
        blob_name: str,
    ) -> None:
        """
        This method is used to upload arguments to blob storage and neo4j

        Args:
            case_data (dict[str,Any]): The updated case data to be uploaded to neo4j
            party_argument (str): Specifies which argument will be uploaded to neo4j
            key (str): key for neo4j upload
            blob_name (str): name of the blob storage to upload to
        """
        logger.info("Uploading to Blob Database")
        # Set argument party to either "Petitioner" or "Respondent"
        argument_party = "Petitioner" if party == "complainant" else "Respondent"
        await asyncio.gather(
            self.blob_database.upload_data(
                data=json.dumps(case_data),
                blob_name=blob_name,
            ),
            self.neo4j_database.upload_list_elements(
                upload_dict=case_data[party.lower() + "_arguments"],
                key=key,
                case_id=case_data.get("complainant_extracted_facts", {})
                .get("CaseDetails", {})
                .get("CaseID", None),
                argument_party=argument_party,
            ),
        )

    async def run(
        self, document_text: bytes, party: str, mode_of_retrieval: str = "Facts"
    ) -> dict[str, Any]:
        """
        Run the pipeline for Arguments File

        Parameters:
            document_text (bytes): The Document text to extract information from
            party (str): tells if the arguments are of Complainant/Accused

        Returns:
            dict[str, Any]: A dictionary containing extracted facts, and document summary of the arguments file.

        Raises:
            Exception: If an error occurs during the Argument process.
        """

        logger.info("Starting Arguments Process")
        try:
            blob_name = f"{self.state_id}/case"
            if await self.blob_database.blob_exists(blob_name) == False:
                raise FileNotFoundError(
                    f"The file '{blob_name}' in blob was not found."
                )

            case_data = json.loads(
                await self.blob_database.retrieve_data(query=blob_name)
            )

            # Step 0: Extract the text
            extracted_text = await self.extract_document_text(
                document_text=document_text,
            )
            # Step 1: Extract arguments and issues of laws
            case_data[party.lower() + "_arguments"] = (
                await self.argument_extractor.extract_arguments(
                    document_text=extracted_text,
                    party=party,
                )
            )

            # Step 2: Upload the arguments to blob and neo4j
            await self.__upload_arguments_neo4j(
                case_data=case_data,
                blob_name=blob_name,
                party=party.lower(),
                key="arguments",
            )

            # Step 3: check if both arguments are present in case data or not
            if (
                "complainant_arguments" not in case_data
                or "accused_arguments" not in case_data
            ):
                # Just return Extracted arguments
                logger.info(f"Only {party} arguments are present")
                return {
                    "resolve_evidence": False,
                    "extracted_arguments": case_data[party.lower() + "_arguments"],
                    "arguments_present": f"Only {party} arguments are present",
                    "case_state": "convict",
                }

            # Initialise neo4j agents
            self.__initiate_stage_2()

            # Step 5: If both arguments are present, look for precedent cases
            logger.info("Retrieving precedent cases")

            # Prepare inputs:
            case_data_input = {
                "complainant_extracted_facts": case_data["complainant_extracted_facts"],
                "accused_extracted_facts": case_data.get("accused_extracted_facts", {}),
            }
            issues_of_laws = self.__prepare_issue_of_laws(case_data=case_data)

            precedent_cases = (
                await self.retrieve_precedent_cases.search_similar_facts_list(
                    query_list=issues_of_laws,
                    top_k=4,
                    mode_of_retrieval=mode_of_retrieval,
                )
            )
            precedent_cases_list: list[str] = self.__prepare_precedent_cases(
                precedent_cases
            )

            # Step 6: Validate issues of laws of accused from precedent cases & legislation
            resolution_of_issues_of_law: dict[str, Any] = (
                await self.issues_analyser.analyse_list_issue_of_laws(
                    case_details=json.dumps(case_data_input),
                    precedent_cases_list=precedent_cases_list,
                    issues_of_laws=issues_of_laws,
                )
            )
            # logger.debug(resolution_of_issues_of_law)

            # Upload issue of laws to neo4j
            await self.neo4j_database.upload_issue_of_laws(
                upload_dict=resolution_of_issues_of_law,
                case_id=case_data.get("complainant_extracted_facts", {})
                .get("CaseDetails", {})
                .get("CaseID", None),
            )

            reasons_summary: str = self.__prepare_reason_summary(
                resolution_of_issues_of_law, precedent_cases
            )

            logger.debug("Finished analysis of Issues of law")

            resolve_evidence, incorrect_issue_of_law = (
                self.__check_for_resolution_of_evidences(resolution_of_issues_of_law)
            )

            if resolve_evidence == False:
                # acquittal needed
                reason_for_acquittal = []
                reason_for_acquittal.extend(
                    [
                        "The following issue of law in favour of accused is true: "
                        + issue_of_law_incorrect
                        for issue_of_law_incorrect in incorrect_issue_of_law
                    ]
                )
                case_data["reason_for_acquittal"] = reason_for_acquittal
                await self.blob_database.upload_data(
                    data=json.dumps(case_data),
                    blob_name=blob_name,
                )

            return {
                "resolve_evidence": resolve_evidence,
                "extracted_arguments": case_data[party.lower() + "_arguments"],
                "resolution_of_law_issues": resolution_of_issues_of_law,
                "issue_of_law_summary": reasons_summary,
                "case_state": "acquit" if resolve_evidence == False else "convict",
                "case_data": case_data,
            }
        except Exception as e:
            logger.error(f"Error in Arguments Process: {e}")
            raise ValueError("Error in Arguments Process")


######################################################
#          Resoloving Evidences Runner               #
######################################################


class RunnerResolutionEvidence(BaseRunnerClass):
    """
    This class is responsible for resolving all issues of facts
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        # Initialise llm model, set state id, and set database
        super().__init__(model, state_id)
        self.argument_extractor = ProveIssueFacts(
            model=self.model,
            response_model=data_models.ProvenIssues,
            system_prompt=prompts.system_prompt_to_prove_issue_facts,
        )

    @staticmethod
    def __check_facts(
        resolution_of_issues: dict[str, Any]
    ) -> tuple[str, list[dict[str, Any]], str]:
        """
        Checks if any issue of fact is False or not. If all are true, we convict, otherwise
        we acquit

        Arguments:
            resolution_of_issues (dict[str, Any]): Consists of information about the issue of facts and their resonsing
        """
        unproven_issues = []
        resolution_issue_of_fact: str = "Resolution of issue of Facts:  \n\n"
        for i, resolution in enumerate(
            resolution_of_issues.get("analysis_of_issues_of_facts", [])
        ):
            resolution_issue_of_fact += (
                "**Issue of Fact "
                + str(i + 1)
                + ": "
                + resolution.get("issue_of_fact", "")
                + "**  \nIs Issue of Fact Proven: "
                + str(resolution.get("is_proven", False))
                + "  \nReason: "
                + resolution.get("reason", "")
                + "\n\n"
            )
            if resolution.get("is_proven") == False:
                # Found 1 fact that is 'Not Proven'
                unproven_issues.append(resolution)

        case_state = "convict" if len(unproven_issues) == 0 else "acquit"
        return (case_state, unproven_issues, resolution_issue_of_fact)

    async def run(self, case_data: dict[str, Any]) -> dict[str, Any]:
        """
        Run the pipeline for Resolving issues of facts

        Parameters:
            case_data (dict[str, Any])): Json data of the case

        Returns:
            dict[str, Any]: Issues of Facts which are marked as 'Proven' or 'Not Proven'

        Raises:
            Exception: If an error occurs during the Resolution process.
        """

        try:
            # Extract relevant case facts for resolving evidences
            complainant_facts = case_data.get("complainant_extracted_facts", {})
            issues_of_facts = json.dumps(
                case_data.get("complainant_doubtful_elements", {}).get(
                    "list_doubtful_elements",
                    [],
                )
            )
            complainant_arguments = case_data.get("complainant_arguments", {})

            # Trigger resolution of evidences
            resolution_of_issues = await self.argument_extractor.prove_issue_fact(
                complainant_facts=complainant_facts,
                issues_of_facts=issues_of_facts,
                complainant_arguments=complainant_arguments,
            )
            case_state, unproven_issues, reason_facts_summary = self.__check_facts(
                resolution_of_issues
            )
            if case_state == "acquit":
                # unproven issues means that we need to update reason for acquittal
                reason_for_acquittal: list[str] = case_data.get(
                    "reason_for_acquittal", []
                )
                reason_for_acquittal.extend(
                    "**The following issue of fact is not proven: "
                    + unproven_issue.get("issue_of_fact", "")
                    + "**\nReason is: "
                    + unproven_issue.get("reason", "")
                    for unproven_issue in unproven_issues
                )
                case_data["reason_for_acquittal"] = reason_for_acquittal
                blob_name = f"{self.state_id}/case"
                await self.blob_database.upload_data(
                    data=json.dumps(case_data),
                    blob_name=blob_name,
                )

            return {
                "resolution_of_issues_of_facts": resolution_of_issues,
                "case_state": case_state,
                "unproven_issues": unproven_issues,
                "resolution_issue_facts": reason_facts_summary,
                "acquittal_reason": case_data.get("reason_for_acquittal", []),
            }

        except Exception as e:
            logger.error(f"Error in Resolution Process: {e}")
            raise ValueError("Error in Resolution Process")
