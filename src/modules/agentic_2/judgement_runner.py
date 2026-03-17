"""
This module contains runners that run the judgement pipeline to give the judgement
"""

from src.modules.llm_api import AIModel
from src.helper.helper import get_logger
from src.modules.agentic_2.runner_2 import BaseRunnerClass
from src.modules.agentic_2.agents_judgement import (
    SentenceGiver,
    MitigateSentence,
    JudgementDrafter,
)
from src.modules.agentic_2.extraction import DocumentSummarizer2

# Import prompts file
from src.prompts.prompts_2 import prompts as prompts_2
from src.modules import cypher_queries as prompts

# Import necessary data models
from src.models.models_2.data_models import MitigatingSentence

# Import standard libraries
import logging
from typing import Any
import json


logger = get_logger(name=__name__, level=logging.DEBUG)


class RunnerJudgementFile(BaseRunnerClass):
    """
    This runner is responsible for drafting a judgement for the current case
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        super().__init__(model, state_id)

        self.judge_agent = JudgementDrafter(
            model=model,
            convict_system_prompt=prompts_2.system_prompt_draft_judgement,
            acquit_system_prompt=prompts_2.system_prompt_draft_judgement_acquit,
            response_model=None,
        )

    def __initialise_convict_process(self) -> None:
        """
        This sets the agents to produce sentencing if the accused is convicted
        """

        self.agent_sentence_giver: SentenceGiver = SentenceGiver(
            model=self.model,
            system_prompt=prompts_2.system_prompt_give_original_sentence,
            response_model=None,
        )
        self.mitigating_agent = MitigateSentence(
            model=self.model,
            system_prompt=prompts_2.system_prompt_mitigate_sentence,
            response_model=MitigatingSentence,
        )

    @staticmethod
    def __get_arguments_accused(case_data: dict[str, Any]) -> str:
        """
        This method is used to format the arguments so that it can be properly used

        Arguments:
            case_data (dict[str,Any]): case data summary in json format
        """
        arguments = case_data.get(
            "accused_arguments",
            {
                "arguments": [{"argument": "No arguments provided by accused"}],
                "issues_of_law": [],
            },
        ).get("arguments")
        output = ""
        for argument in arguments:
            # Traverse through the arguments
            output += argument.get("argument", "") + "\n\n"

        return output

    async def run(self, case_state: str = "convict") -> dict[str, Any]:
        """
        Run the pipeline to draft a judgement

        Arguments:
            case_state (str): Tells if the current state of the case is 'convict' or 'acquit'

        Returns:
            dict[str, Any]: A dictionary containing the draft judgement and reasoning on mitigation, if applicable
        """

        logger.info("Starting Judgement Process")
        try:
            # Extract case facts
            blob_name = f"{self.state_id}/case"
            if await self.blob_database.blob_exists(blob_name) == False:
                raise FileNotFoundError(
                    f"The file '{blob_name}' in blob was not found."
                )

            case_data = json.loads(
                await self.blob_database.retrieve_data(query=blob_name)
            )

            initial_sentence: str | None = None
            mitigated_sentence: dict[str, Any] = {}
            judgement: str = ""
            mitigating_reason: str = ""
            if case_state == "convict":
                logger.debug("Proceeding to convict the accused")
                # Proceed the convicting pipeline
                self.__initialise_convict_process()

                # Get Initial sentence/punishment on accused
                initial_sentence = await self.agent_sentence_giver.give_sentence(
                    case_facts=json.dumps(case_data),
                    query=prompts.cypher_query_for_new_data_section_retrieval,
                    params={"act_name": "the negotiable instruments act, 1881"},
                )

                # get accused arguments
                accused_arguments: str = self.__get_arguments_accused(case_data)

                mitigating_document_content = case_data.get(
                    "mitigating_document",
                    "No mitigating document was provided on sentencing by accused",
                )

                accused_arguments = (
                    "Mitigating arguments: \n"
                    + accused_arguments
                    + "\nMitigating document on sentencing (if any):\n"
                    + mitigating_document_content
                )

                # Check if the sentence can be mitigated
                mitigated_sentence = await self.mitigating_agent.mitigate_sentence(
                    case_data=json.dumps(case_data),
                    original_sentence=initial_sentence,
                    document_info=accused_arguments,
                )
                if mitigated_sentence.get("mitgating_reason") != None:
                    mitigating_reason: str = mitigated_sentence.get(
                        "mitgating_reason", ""
                    )
                    initial_sentence = mitigated_sentence.get(
                        "mitigating_sentence", initial_sentence
                    )

                judgement = await self.judge_agent.convict_accused(
                    case_facts=case_data, sentence=initial_sentence
                )
            elif case_state == "acquit":
                logger.debug("Proceeding to acquit the accused")
                # give judgement for acquittal of accused
                list_reasons = case_data.get("reason_for_acquittal", [])
                reason_for_acquittal = "\n\n".join(list_reasons)

                judgement = await self.judge_agent.convict_accused(
                    case_facts=case_data,
                    sentence=reason_for_acquittal,
                    case_state="acquit",
                )

            return {
                "original_sentence": initial_sentence,
                "mitigated_sentence": mitigated_sentence,
                "judgement": judgement,
                "mitigating_reason": mitigating_reason,
            }
        except Exception as e:
            logger.error(
                f"The following error occured during the drafting of judgement: {e}"
            )
            raise ValueError("Error occured in drafting judgement process")


class UploadMitigatingDocument(BaseRunnerClass):
    """
    This class is responsible to upload for uploading the mitigating document
    """

    def __init__(self, model: AIModel, state_id: str) -> None:
        super().__init__(model, state_id)

        self.document_summarizer = DocumentSummarizer2(
            model=self.model,
            system_prompt=prompts_2.system_prompt_for_summarizing_documents_2,
        )

    async def upload_mitigating_document(self, document_text: bytes) -> dict[str, Any]:

        logger.info("Starting Uploading Process of mitigating document")
        try:
            # Retrieval query
            blob_name = f"{self.state_id}/case"
            if await self.blob_database.blob_exists(blob_name) == False:
                raise FileNotFoundError(
                    f"The file '{blob_name}' in blob was not found."
                )

            # Step 0: Extract the text
            mitigating_document_text = await self.extract_document_text(
                document_text=document_text
            )

            case_data = await self.blob_database.retrieve_data(query=blob_name)
            case_data = json.loads(case_data)
            summary_document: str = (
                await self.document_summarizer.summarize_document(
                    document_text=mitigating_document_text
                )
            ).get("response", "")
            case_data["mitigating_document"] = summary_document
            await self.blob_database.upload_data(
                data=json.dumps(case_data),
                blob_name=blob_name,
            )

            return {"status": "success"}
        except Exception as e:
            logger.error(f"Error in Complaint Process: {e}")
            raise ValueError("Error in Complaint Process")
