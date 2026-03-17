"""
This module is responsible for retrieving nodes for visualisation
"""

from src.configurations import config
from typing import Any, Optional
from neo4j import AsyncGraphDatabase
from src.helper.helper import get_logger
from src.modules.llm_api import BaseEmbedder
from src.modules import cypher_queries as prompts
import numpy as np
import logging

logger = get_logger(name=__name__, level=logging.DEBUG)


class BaseNeo4j(object):
    """
    Base class for connecting to a Neo4j database.

    This class initializes the connection settings required to interact with the Neo4j database,
    including the URI, username, and password.
    """

    def __init__(self) -> None:
        self.settings = config.Neo4jSettings()
        self.uri = self.settings.URI
        self.username = self.settings.USERNAME
        self.password = self.settings.PASSWORD


class Neo4jDatabaseUpload(BaseNeo4j):
    """
    Agent to retrieve nodes of a particular CaseID
    """

    def __init__(self) -> None:
        super().__init__()

    @staticmethod
    def __check_case_id(case_id: Optional[str]) -> None:
        """
        Makes sure that the case id is not none
        """
        if case_id == None:
            raise ValueError("Case ID is not provided")

    # Function to query Neo4j
    async def execute_query(
        self, query: str, params: dict[str, Any] = {}
    ) -> list[dict[str, Any]]:
        """
        Uploads Case to Neo4j asynchronously using cypher query

        Args:
            query (str): The Cypher query to be executed.
            params (dict[str, Any], optional): A dictionary of parameters to pass to the query.

        Returns:
            list[dict[str, Any]]: A list of dictionaries, where each dictionary represents a record
            returned by the query.
        """
        try:
            async with AsyncGraphDatabase.driver(
                self.uri, auth=(self.username, self.password)
            ) as driver:
                async with driver.session() as session:
                    result = await session.run(query, params)
                    records = await result.data()
                    return records
        except Exception as e:
            logger.error(f"Error uploading case to Neo4j: {e}")
            raise ValueError("Error uploading case to Neo4j")

    async def upload_case_data(
        self, case_data: dict[str, Any], case_id: Optional[str] = None
    ) -> None:
        """
        Takes in case data to upload, uploads it to Neo4j

        Args:
            case_data (dict[str,Any]): Data about the case to be uploaded to Neo4j
            case_id (str): Unique ID related to particular case

        Returns None
        """
        try:
            self.__check_case_id(case_id)

            if "CaseDetails" in case_data:
                logger.debug("Looking for Case uploaded in Neo4j")
                # Upload the main case node
                result = await self.execute_query(
                    prompts.cypher_query_check_case_graph_exists,
                    params={"case_id": case_id},
                )
                exists_case = result[0]["exists"]
                # Delete this case
                if exists_case == True:
                    logger.debug("Case exists, deleting that case")
                    await self.execute_query(
                        prompts.cypher_query_clean_graph,
                        params={"case_id": case_id},
                    )
                logger.debug("Uploading current case")
                props = case_data.get("CaseDetails", {})
                await self.execute_query(
                    prompts.cypher_query_to_upload_case_details,
                    params={"CaseID": case_id, "props": props},
                )

            for key, value in case_data.items():
                # If key is Case node, ignore, otherwise add data
                if key == "CaseDetails":
                    continue
                cypher_query_upload_linkages: str = (
                    prompts.cypher_query_to_upload_case_linkage_2.format(
                        label=key,
                        label_upper=key.upper(),
                    )
                )

                if isinstance(value, dict):
                    node_id = f"{key}_{hash(frozenset(value.items()))}"
                    await self.execute_query(
                        cypher_query_upload_linkages,
                        params={
                            "id": node_id,
                            "case_id": case_id,
                            "props": value,
                        },
                    )
                elif isinstance(value, list):
                    for item in value:
                        node_id = f"{key}_{hash(frozenset(item.items()))}"
                        await self.execute_query(
                            cypher_query_upload_linkages,
                            params={
                                "id": node_id,
                                "case_id": case_id,
                                "props": item,
                            },
                        )

        except Exception as e:
            logger.error(f"Error uploading case to Neo4j: {e}")
            raise ValueError("Error uploading case to Neo4j")

    async def upload_list_elements(
        self,
        upload_dict: dict[str, Any],
        key: str,
        case_id: Optional[str] = None,
        argument_party: Optional[str] = None,
    ) -> None:
        """
        Takes in accused evidences data to upload, uploads it to Neo4j

        Args:
            upload_dict (dict[str,Any]): dict containing a key that contains list of elements
                to be uploaded
            key (str): key that will be used to access elements to be uploaded
            case_id (str): Unique ID related to particular case
            argument_party (str): If arguments are being uploaded, states arguments belongs to
                which party

        Returns None
        """
        try:
            logger.info(f"Uploading {key} to neo4j")
            self.__check_case_id(case_id)

            list_elements_to_upload: list[dict[str, Any]] = upload_dict.get(key, [])
            if argument_party is None:
                cypher_query_upload_linkages: str = (
                    prompts.cypher_query_to_upload_case_linkage_2.format(
                        label=key,
                        label_upper=key.upper(),
                    )
                )
            else:
                cypher_query_upload_linkages: str = (
                    prompts.cypher_query_to_upload_arguments_linkage.format(
                        label=key,
                        label_upper=key.upper(),
                        label_party=argument_party,
                    )
                )

            for element in list_elements_to_upload:
                # upload this evidence
                node_id = f"{key}_{hash(frozenset(element.items()))}"
                await self.execute_query(
                    cypher_query_upload_linkages,
                    params={
                        "id": node_id,
                        "case_id": case_id,
                        "props": element,
                    },
                )

        except Exception as e:
            logger.error(f"Error uploading {key} to Neo4j: {e}")
            raise ValueError(f"Error uploading {key} to Neo4j")

    async def upload_issue_of_laws(
        self,
        upload_dict: dict[str, Any],
        case_id: Optional[str] = None,
    ) -> None:
        """
        Upload issues of laws to Neo4j and connect issue of laws to precedent cases

        Args:
            upload_dict (dict[str,Any]): dict containing a key that contains list of elements
                to be uploaded
            case_id (str): Unique ID related to particular case

        Returns None
        """
        try:
            logger.info("Uploading Issue of laws to neo4j")
            self.__check_case_id(case_id)
            precedent_case_list: list[list[str]] = [
                element_dict.get("precedent_referred_id", [])
                for element_dict in upload_dict.get("analysis_of_issues_of_law", [])
            ]
            upload_issue_of_laws: list[dict[str, Any]] = [
                {
                    key: value
                    for key, value in input_dict.items()
                    if key != "precedent_referred_id"
                }
                for input_dict in upload_dict.get("analysis_of_issues_of_law", [])
            ]
            cypher_query_upload_linkages: str = (
                prompts.cypher_query_to_upload_case_linkage_2.format(
                    label="issue_of_law", label_upper="issue_of_law".upper()
                )
            )
            for i, element in enumerate(upload_issue_of_laws):
                # upload this evidence
                node_id = f"issue_of_law_{hash(frozenset(element.items()))}"
                await self.execute_query(
                    cypher_query_upload_linkages,
                    params={
                        "id": node_id,
                        "case_id": case_id,
                        "props": element,
                    },
                )
                for precedent_cases_id in precedent_case_list[i]:
                    # Link the precedent cases
                    await self.execute_query(
                        prompts.cypher_query_to_link_issue_laws,
                        params={
                            "id": node_id,
                            "case_id": precedent_cases_id,
                        },
                    )

        except Exception as e:
            logger.error(f"Error uploading issue of laws to Neo4j: {e}")
            raise ValueError("Error uploading issue of laws to Neo4j")


class Neo4jAgent(BaseNeo4j):
    """
    Agent to retrieve nodes of a particular CaseID
    """

    def __init__(self) -> None:
        super().__init__()

    # Function to query Neo4j
    async def query_neo4j(
        self, query: str, params: dict[str, Any] = {}
    ) -> dict[str, Any]:
        """
        Executes a query against the Neo4j database and returns the results.

        Args:
            query (str): The Cypher query to be executed.
            params (dict[str, Any], optional): A dictionary of parameters to pass to the query.

        Returns:
            list[dict[str, Any]]: A list of dictionaries, where each dictionary represents a record
            returned by the query.
        """
        try:
            logger.info("Starting to retrieve nodes for a Case")
            async with AsyncGraphDatabase.driver(
                self.uri, auth=(self.username, self.password)
            ) as driver:
                async with driver.session() as session:
                    result = await session.run(query, params)
                    results = [dict(record) async for record in result]
                    logger.info("Succcessfully recovered the nodes and relationships")
                    results = self.process_nodes_and_relationships(
                        response_list=results
                    )
                    return results

        except Exception as e:
            logger.error(f"Error executing query against Neo4j: {e}")
            raise ValueError("Error executing query against Neo4j")

    @staticmethod
    def process_nodes_and_relationships(
        response_list: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """
        Process the nodes and relationships to extract useful information.

        Args:
            nodes (list): List of nodes returned from the query.
            relationships (list): List of relationships returned from the query.

        Returns:
            dict[str, Any]: A structured representation of nodes and relationships.
        """
        processed_nodes = []
        nodes = response_list[0].get("nodes", [])
        for node in nodes:
            processed_nodes.append(
                {"id": node.id, "labels": list(node.labels), "properties": dict(node)}
            )

        processed_relationships = []
        relationships = response_list[0].get("relationships", [])
        for rel in relationships:
            processed_relationships.append(
                {
                    "id": rel.id,
                    "type": rel.type,
                    "start_node": rel.start_node.id,
                    "end_node": rel.end_node.id,
                    "properties": dict(rel),
                }
            )

        return {"nodes": processed_nodes, "relationships": processed_relationships}


class Neo4jRetrieveLegislation(BaseNeo4j):
    """
    Class to retrieve all Legislation Sections and Nodes
    """

    def __init__(self) -> None:
        super().__init__()

    # Function to query Neo4j
    async def retrieve_nodes_neo4j(
        self, query: str, params: dict[str, Any] = {}
    ) -> dict[str, Any]:
        """
        Executes a query against the Neo4j database and returns the results.

        Args:
            query (str): The Cypher query to be executed.
            params (dict[str, Any], optional): A dictionary of parameters to pass to the query.

        Returns:
            list[dict[str, Any]]: A list of dictionaries, where each dictionary represents a record
            returned by the query.
        """
        try:
            logger.info("Starting to retrieve Section Nodes")
            async with AsyncGraphDatabase.driver(
                self.uri, auth=(self.username, self.password)
            ) as driver:
                async with driver.session() as session:
                    result = await session.run(query, params)
                    results = [dict(record) async for record in result]

            logger.info("Successfully recovered the nodes and relationships")
            processed_results = self.process_nodes_and_relationships(
                response_list=results
            )
            return processed_results
        except Exception as e:
            logger.error(f"Error Occured during processing of Section Nodes: {e}")
            raise ValueError("Error Occured during processing of Section Nodes")

    def process_nodes_and_relationships(
        self, response_list: list[Any]
    ) -> list[dict[str, Any]]:
        processed_results = []
        for record in response_list:
            content = str(record["SectionNumber"]) + ": " + record["SectionContent"]
            processed_record = {
                "Act": record["ActName"],
                "SectionContent": content,
            }
            processed_results.append(processed_record)
        return processed_results


class Neo4jSearchPrecedent(BaseNeo4j):
    """
    Class to perform vector search operations on Neo4j database
    """

    def __init__(self, embedder: BaseEmbedder) -> None:
        super().__init__()
        self.embedder = embedder

    async def search_similar_facts(
        self,
        query: str,
        top_k: int = 3,
        mode_of_retrieval: str = "Facts",
    ) -> list[dict[str, Any]]:
        """
        Searches for similar facts based on the given query.

        Args:
            query (str): The search query.
            top_k (int): The number of top results to return.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing similar facts and their details.
        """
        try:
            logger.debug("Starting to embed the Complaint file, document summary")
            query_embedding = np.array(
                await self.embedder.embed_text(input_text=query), dtype=float
            )
            logger.debug("Retrieving all the facts for precedent cases")
            facts = await self.fetch_all_facts_and_embeddings(
                mode_of_retrieval=mode_of_retrieval
            )

            logger.debug("Computing cosing similarity")
            similarities = [
                {
                    "fact_details": fact["details"],
                    "similarity_score": self.cosine_similarity(
                        query_embedding, fact["embedding"]
                    ),
                }
                for fact in facts
            ]
            top_facts = sorted(
                similarities, key=lambda x: x["similarity_score"], reverse=True
            )[:top_k]
            top_fact_details = [fact["fact_details"] for fact in top_facts]

            cases_and_rpcs = await self.fetch_fact_and_rpc(
                top_fact_details,
                mode_of_retrieval=mode_of_retrieval,
            )

            output = []
            for fact in top_facts:
                for case in cases_and_rpcs:
                    if fact["fact_details"] == case["fact_details"]:
                        temp_dict = {
                            "ILOCaseNo": case["ILOCaseNo"],
                            "CourtName": case["CourtName"],
                            "JudgementDate": case["JudgementDate"],
                            "Petitioner": case["Petitioner"],
                            "Respondent": case["respondent"],
                            "BenchCoram": case["BenchCoram"],
                            "fact_details": case["fact_details"],
                            "similarity_score": fact["similarity_score"],
                            "rpc_content": case["rpc_content"],
                        }
                        output.append(temp_dict)
            return output

        except Exception as e:
            logger.error(f"Error while Searching for similar facts: {e}")
            raise ValueError("Error while Searching for similar facts")

    async def search_similar_facts_list(
        self,
        query_list: list[str],
        top_k: int = 3,
        mode_of_retrieval: str = "Facts",
    ) -> list[list[dict[str, Any]]]:
        """
        Searches for similar facts based on the given query.

        Args:
            query_list (list[str]): The list of search queries for which we extract precedent cases.
            top_k (int): The number of top results to return.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing similar facts and their details.
        """
        try:
            logger.debug(
                "Starting to embed the queries in query list, document summary"
            )
            query_embedding_list: list[list[float]] = [
                np.array(await self.embedder.embed_text(input_text=query), dtype=float)
                for query in query_list
            ]
            logger.debug("Retrieving all the facts for precedent cases")
            facts = await self.fetch_all_facts_and_embeddings(
                mode_of_retrieval=mode_of_retrieval
            )

            logger.debug("Computing cosing similarity")
            similarities = [
                [
                    {
                        "fact_details": fact["details"],
                        "similarity_score": self.cosine_similarity(
                            query_embedding, fact["embedding"]
                        ),
                    }
                    for fact in facts
                ]
                for query_embedding in query_embedding_list
            ]
            top_facts_list = [
                sorted(similarity, key=lambda x: x["similarity_score"], reverse=True)[
                    :top_k
                ]
                for similarity in similarities
            ]
            top_fact_details_lits = [
                [fact["fact_details"] for fact in top_facts]
                for top_facts in top_facts_list
            ]

            cases_and_rpcs = [
                await self.fetch_fact_and_rpc(
                    top_fact_details,
                    mode_of_retrieval=mode_of_retrieval,
                )
                for top_fact_details in top_fact_details_lits
            ]

            def __prepare_output(
                fact: dict[str, Any],
                case: dict[str, Any],
                temp_output: list[dict[str, Any]],
            ) -> None:
                """
                Helper function to prepare values for output dictionary
                """
                if fact["fact_details"] == case["fact_details"]:
                    temp_dict = {
                        "ILOCaseNo": case["ILOCaseNo"],
                        "CourtName": case["CourtName"],
                        "JudgementDate": case["JudgementDate"],
                        "Petitioner": case["Petitioner"],
                        "Respondent": case["respondent"],
                        "BenchCoram": case["BenchCoram"],
                        "fact_details": case["fact_details"],
                        "similarity_score": fact["similarity_score"],
                        "rpc_content": case["rpc_content"],
                    }
                    temp_output.append(temp_dict)

            output = []
            for i in range(len(query_list)):
                # Cater to this query
                temp_output = []
                for fact in top_facts_list[i]:
                    for case in cases_and_rpcs[i]:
                        __prepare_output(fact, case, temp_output)
                output.append(temp_output)
            return output

        except Exception as e:
            logger.error(f"Error while Searching for similar facts: {e}")
            raise ValueError("Error while Searching for similar facts")

    async def execute_query(
        self, query: str, params: dict[str, Any] = {}
    ) -> list[dict[str, Any]]:
        """
        Executes a query against the Neo4j database and returns the results.

        Args:
            query (str): The Cypher query to be executed.
            params (Dict[str, Any], optional): A dictionary of parameters to pass to the query.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries, where each dictionary represents a record
            returned by the query.
        """
        try:
            async with AsyncGraphDatabase.driver(
                self.uri, auth=(self.username, self.password)
            ) as driver:
                async with driver.session() as session:
                    result = await session.run(query, params)
                    return [dict(record) async for record in result]
        except Exception as e:
            raise ValueError(f"Error occurred during query execution: {e}")

    async def fetch_all_facts_and_embeddings(
        self, mode_of_retrieval: str = "Facts"
    ) -> list[dict[str, Any]]:
        """
        Fetches all fact embeddings from Neo4j.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing fact details and embeddings.
        """
        if mode_of_retrieval == "Facts":
            query = """MATCH (f:Facts) where f.embeddings is not null
            RETURN f.FactDetails AS details, f.embeddings AS embedding"""
        elif mode_of_retrieval == "HeadNote":
            query = """MATCH (h:HeadNote) where h.embeddings is not null
            RETURN h.content AS details, h.embeddings AS embedding"""
        elif mode_of_retrieval == "Extracted Case Records":
            query = """MATCH (h:extractedCaseRecord) where h.embeddings is not null
            RETURN h.content AS details, h.embeddings AS embedding"""
        results = await self.execute_query(query)
        return [
            {
                "details": record["details"],
                "embedding": np.array(record["embedding"], dtype=float),
            }
            for record in results
        ]

    async def fetch_fact_and_rpc(
        self,
        fact_details_list: list[str],
        mode_of_retrieval: str = "Facts",
    ) -> list[dict[str, str]]:
        """
        Fetches cases and RPC content for the given fact details.

        Args:
            fact_details_list (List[str]): A list of fact details to fetch cases and RPC content for.

        Returns:
            List[Dict[str, str]]: A list of dictionaries containing fact details and corresponding RPC content.
        """
        if mode_of_retrieval == "Facts":
            query = """
                MATCH (rpc:RPC)<-[:HAS_RPC]-(casenode:Case)-[:HAS_FACT]->(f:Facts)
                WHERE f.FactDetails IN $fact_details_list
                OPTIONAL MATCH (casenode)-[]->(court:Court)
                OPTIONAL MATCH (casenode)-[]->(petitioner:Petitioner)
                OPTIONAL MATCH (casenode)-[]->(respondent:Respondent)
                OPTIONAL MATCH (casenode)-[]->(benchcoram:BenchCoram)
                RETURN
                    casenode.ILOCaseNo as ILOCaseNo,
                    COALESCE(court.CourtName, NULL) as CourtName,
                    COALESCE(casenode.JudgmentDate, NULL) as JudgementDate,
                    COALESCE(petitioner.Name, NULL) as Petitioner,
                    COALESCE(respondent.Name, NULL) as respondent,
                    COALESCE(benchcoram.JudgeName, NULL) as BenchCoram,
                    f.FactDetails AS fact_details,
                    rpc.Content AS rpc_content
            """
        elif mode_of_retrieval == "HeadNote":
            query = """
                MATCH (rpc:RPC)<-[]-(casenode:Case)-[]->(h:HeadNote)
                WHERE h.content IN $fact_details_list
                OPTIONAL MATCH (casenode)-[]->(court:Court)
                OPTIONAL MATCH (casenode)-[]->(petitioner:Petitioner)
                OPTIONAL MATCH (casenode)-[]->(respondent:Respondent)
                OPTIONAL MATCH (casenode)-[]->(benchcoram:BenchCoram)
                RETURN
                    casenode.ILOCaseNo as ILOCaseNo,
                    COALESCE(court.CourtName, NULL) as CourtName,
                    COALESCE(casenode.JudgmentDate, NULL) as JudgementDate,
                    COALESCE(petitioner.Name, NULL) as Petitioner,
                    COALESCE(respondent.Name, NULL) as respondent,
                    COALESCE(benchcoram.JudgeName, NULL) as BenchCoram,
                    h.content AS fact_details,
                    rpc.Content AS rpc_content
            """
        elif mode_of_retrieval == "Extracted Case Records":
            query = """
                MATCH (casenode:Case)-[]->(h:extractedCaseRecord)
                WHERE h.content IN $fact_details_list
                OPTIONAL MATCH (casenode)-[]->(court:Court)
                OPTIONAL MATCH (casenode)-[]->(petitioner:Petitioner)
                OPTIONAL MATCH (casenode)-[]->(respondent:Respondent)
                OPTIONAL MATCH (casenode)-[]->(benchcoram:BenchCoram)
                RETURN
                    casenode.ILOCaseNo as ILOCaseNo,
                    COALESCE(court.CourtName, NULL) as CourtName,
                    COALESCE(casenode.JudgmentDate, NULL) as JudgementDate,
                    COALESCE(petitioner.Name, NULL) as Petitioner,
                    COALESCE(respondent.Name, NULL) as respondent,
                    COALESCE(benchcoram.JudgeName, NULL) as BenchCoram,
                    h.content AS fact_details,
                    h.analysis + " \n\nCourt Outcome: " + h.outcome AS rpc_content
            """

        return await self.execute_query(query, {"fact_details_list": fact_details_list})

    @staticmethod
    def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculates the cosine similarity between two vectors.

        Args:
            vec1 (np.ndarray): The first vector.
            vec2 (np.ndarray): The second vector.

        Returns:
            float: The cosine similarity between the two vectors.
        """
        dot_product = np.dot(vec1, vec2)
        norm_vec1 = np.linalg.norm(vec1)
        norm_vec2 = np.linalg.norm(vec2)
        return (
            0.0
            if norm_vec1 == 0 or norm_vec2 == 0
            else dot_product / (norm_vec1 * norm_vec2)
        )
