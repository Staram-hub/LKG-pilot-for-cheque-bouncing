"""
This module is responsible to consist of agents for the judgement pipeline
"""

from src.modules.llm_api import AIModel
from src.helper.helper import get_logger
from src.modules.agentic_2.extraction import (
    BaseAgentInitialiser,
    FactExtractorComplaint,
)
from src.modules.retrieve_neo4j import Neo4jRetrieveLegislation

from src.models.models_2.data_models import DoubtfulElement, Arguments

# Import standard libraries
import logging
from typing import Any
from pydantic import BaseModel
import json

logger = get_logger(name=__name__, level=logging.DEBUG)

default_system_prompt = "You are a helpful assistant"


class SentenceGiver(BaseAgentInitialiser):
    """
    This class is responsible for giving the initial sentence to a convicted accused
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

    @staticmethod
    async def __retrieve_sections(
        query: str,
        params: dict[str, Any] = {},
    ) -> dict[str, Any]:
        """
        This method is used to retrieve sections for the case
        """
        try:
            neo4j_agent = Neo4jRetrieveLegislation()
            sections = await neo4j_agent.retrieve_nodes_neo4j(
                query=query, params=params
            )
            return sections
        except Exception as e:
            logger.error(f"Error retrieving sections, refer to: {e}")
            raise ValueError("Error retrieving sections") from e

    async def __get_sentence(self, case_data: str, sections: str) -> dict[str, Any]:
        """
        Takes in case data and relevant sections, produces a sentence

        Arguments:
            case_facts (str): the current facts of the case provided in a json format
            sections (str): The sections that would be applicable for this case, stay true
                to the law and present the most apt sentencing on the convict according to your
                understanding
        """
        logger.debug("Starting to get sentence by LLM")
        try:
            sys_prompt = self.system_prompt.format(case_data=case_data)
            if self.response_model is not None:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=sections,
                    temperature=0.0,
                    response_model=self.response_model,
                )

            else:
                response = await self.model.generate_output(
                    system_prompt=sys_prompt,
                    prompt=sections,
                    temperature=0.0,
                )

            return response

        except Exception as e:
            logger.error(f"Error giving sentencing, refer to: {e}")
            raise ValueError("Error giving sentencing") from e

    async def give_sentence(
        self,
        case_facts: str,
        query: str,
        params: dict[str, Any] = {},
    ) -> str:
        """
        This function takes in case facts, a cypher query and params to retrieve laws, and
        produces a sentence to give to the convicted accused

        Arguments:
            case_facts (str): the current facts of the case provided in a json format
            query (str): the cypher query to retrieve legislation and laws
            params (dict[str, Any]): the parameters the cypher query might require, default = {}
        """

        logger.info("Starting to give sentence")
        try:
            sections = await self.__retrieve_sections(
                query=query,
                params=params,
            )

            sentence = await self.__get_sentence(
                case_data=case_facts, sections=json.dumps(sections)
            )
            return sentence["response"]
        except Exception as e:
            logger.error(f"Error extracting facts, refer to: {e}")
            raise ValueError("Error extracting facts from the Complaint File") from e


class MitigateSentence(FactExtractorComplaint):
    """
    This agent is responsible to check the original sentencing given to the accused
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

    async def mitigate_sentence(
        self,
        case_data: str,
        original_sentence: str,
        document_info: str,
    ) -> dict[str, Any]:
        """
        Agent that checks for any mitigating factors provided in arguments file of accused or

        Arguments:
            case_data (str): case data in json format
            original_sentence (str): The original sentence given to the convicted accused
            document_info (str): Arguments provided by accused trying to mitigate the sentence

        Returns:
            mitigating_sentence (str): mitigated sentence to the accused
            mitgating_reason (str): Reason for mitigation of sentence, returns None if no mitigating
                is done
        """

        logger.info("Starting the mitigating sentence process")
        try:
            if document_info == "" or document_info == None:
                return {
                    "mitigating_sentence": original_sentence,
                    "mitgating_reason": None,
                }

            self.system_prompt = self.system_prompt.format(
                case_data=case_data, original_sentence=original_sentence
            )

            mitigating_sentence: dict[str, Any] = await self.extract_facts(
                document_text=document_info
            )

            return mitigating_sentence
        except Exception as e:
            logger.debug(f"Error in mitigating sentence, refet to: {e}")
            raise ValueError("Error in mitigating sentence")


class JudgementDrafter(object):
    """
    This agent is responsible for drafting judgement
    """

    def __init__(
        self,
        model: AIModel,
        convict_system_prompt: str,
        acquit_system_prompt: str,
        response_model: BaseModel = None,
    ) -> None:
        self.model = model
        self.response_model = response_model
        self.convict_system_prompt = convict_system_prompt
        self.acquit_system_prompt = acquit_system_prompt

    @staticmethod
    def __get_arguments(arguments_list: None | Arguments) -> str:
        """
        Takes in arguments of a party, turns it into a string
        """
        temp_argument: str = ""
        if arguments_list is not None:
            temp_argument: str = "\n".join(
                issue.get("argument") for issue in arguments_list.get("arguments", [{}])
            )
        return temp_argument

    async def convict_accused(
        self,
        case_facts: dict[str, Any],
        sentence: str | None,
        case_state: str = "convict",
    ) -> str:
        """
        This function returns judgement is the accused is 'convicted'

        Arguments:
            case_facts (dict[str,Any]): facts of the case, which will be used to extract relevant data

        Returns:
            judgement (str): The judgement on the convicted accused
        """
        logger.info("Starting the Conviction process")

        try:
            # Step 1: gather necessary facts
            # Facts from complaint file
            complainant_facts: dict[str, Any] = case_facts.get(
                "complainant_extracted_facts", {}
            )

            # Evidence provided by accused
            accused_evidence: dict[str, Any] = case_facts.get(
                "accused_extracted_facts", {}
            )

            # issues of facts in the current case
            list_issues_of_facts: list[DoubtfulElement] = case_facts.get(
                "doubtful_elements", {}
            ).get(
                "list_doubtful_elements",
                [],
            )

            issues_of_fact: str = ""
            for issue in list_issues_of_facts:
                issues_of_fact += issue.get("issue_of_fact", "") + "\n"

            # Get arguments and issues of laws raised by the accused
            complainant_arguments_list: None | Arguments = case_facts.get(
                "complainant_arguments"
            )
            accused_arguments_list: None | Arguments = case_facts.get(
                "accused_arguments"
            )
            issues_of_laws: str = ""
            if accused_arguments_list is not None:
                # implement logic to get issues of laws
                issues_of_laws: str = "\n".join(
                    issue.get("issue_of_law")
                    for issue in accused_arguments_list.get("issues_of_law", [{}])
                )

            # Get arguments for both
            complainant_arguments: str = "Complainant's Arugument:\n\n"
            accused_arguments: str = "Accused's Arugument:\n\n"

            complainant_arguments += self.__get_arguments(complainant_arguments_list)
            accused_arguments += self.__get_arguments(accused_arguments_list)

            if case_state == "convict":
                sys_prompt = self.convict_system_prompt.format(
                    complainant_facts=complainant_facts,
                    accused_evidence=accused_evidence,
                    issues_of_facts=issues_of_fact,
                    issues_of_laws=issues_of_laws,
                    arguments=complainant_arguments + accused_arguments,
                    case_state=case_state,
                    sentencing=sentence,
                )
            else:
                # state is of acquit
                sys_prompt = self.acquit_system_prompt.format(
                    complainant_facts=complainant_facts,
                    accused_evidence=accused_evidence,
                    issues_of_facts=issues_of_fact,
                    issues_of_laws=issues_of_laws,
                    arguments=complainant_arguments + accused_arguments,
                    case_state=case_state,
                    reason_for_acquit=sentence,
                )

            judgement = await self.model.generate_output(
                system_prompt=sys_prompt,
                prompt="draft the judgement",
                temperature=0.0,
            )
            return judgement.get("response", "")
        except Exception as e:
            logger.error(f"Error in coviction process, refer to: {e}")
            raise ValueError("Error in coviction process")
