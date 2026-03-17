"""
The sole purpose of this module is to define
an endpoint that just pings our neo4j instance
"""

from fastapi import APIRouter, HTTPException
from typing import Any
from src.modules.retrieve_neo4j import Neo4jAgent

from neo4j.exceptions import ServiceUnavailable, SessionExpired


router = APIRouter(tags=["Ping DataBase"])


@router.get("/ping_db")
async def ping_neo4j() -> dict[str, Any]:
    """
    Sends simple request to neo4j to check if it is sleeping
    or online, also keeps it awake by sending periodic
    pings
    """
    try:

        dummy_query = """
        MATCH (casenode:Case)
        RETURN casenode
        LIMIT 1
        """

        neo4j_agent = Neo4jAgent()

        output = await neo4j_agent.query_neo4j(query=dummy_query)

        import logging

        logging.info(output)

        return {
            "status": "Success",
            "message": "Successful output",
        }

    except (ServiceUnavailable, SessionExpired) as e:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "error",
                "message": "Database service is unavailable. The instance might be sleeping.",
                "error": str(e),
            },
        )
    except Exception as e:
        # Handle any other unexpected errors
        raise HTTPException(
            status_code=500,
            detail={
                "status": "error",
                "message": "An unexpected error occurred",
                "error": str(e),
            },
        )
