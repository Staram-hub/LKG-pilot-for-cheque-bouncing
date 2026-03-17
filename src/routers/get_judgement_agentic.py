"""
This module features new judgement workflow according v2.0
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Any

from src.modules.agentic_2.runner_2 import (
    RunnerComplaintFile,
    RunnerCrossExaminerProcess,
    RunnerAccusedFile,
    RunnerArgumentsProcess,
    RunnerResolutionEvidence,
)
from src.modules.agentic_2.judgement_runner import (
    RunnerJudgementFile,
    UploadMitigatingDocument,
)
from src.modules.llm_api import OpenAIModel
from uuid import uuid4
import logging
from src.helper.helper import get_logger

logger = get_logger(name=__name__, level=logging.DEBUG)


router = APIRouter(tags=["Get Agentic Judgement"])


@router.post("/upload_complaint_file")
async def upload_file(
    chat_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    Upload a file for agentic judgement processing.

    Args:
        type_of_file (str): The type of file being uploaded.
        chat_id (str): The chat ID for the session.
        file (UploadFile): The file to be processed.

    Returns:
        dict[str, Any]: The response from the judgement process.

    Raises:
        HTTPException: If an error occurs during processing.
    """
    try:
        if chat_id == "":
            chat_id = str(uuid4())
        # Step 0: Read the file
        content = await file.read()

        # Step 1: Run the Complaint File Process
        runner = RunnerComplaintFile(model=OpenAIModel(), state_id=chat_id)
        response = await runner.run(document_text=content)
        logger.info("Complaint File Process Completed Successfully")

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cross_examination_file")
async def cross_examination_process(
    type_of_file: str = Form(...),
    chat_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    This function is responsible for cross examination process
    of existing file
    """
    try:
        if chat_id == None or chat_id == "":
            raise ValueError(f"Empty Chat Id: {chat_id}")
        if type_of_file not in ["Complainant", "Accused"]:
            raise ValueError(
                f"""
                Invalid cross examination process received: {type_of_file}\n
                Should be either "Complainant" or "Accused"
                """
            )

        # Step 0: Read the file
        logger.info("Starting the Cross Examination Process, reading file")
        content = await file.read()

        # Step 1: Start Cross Examination process
        runner = RunnerCrossExaminerProcess(model=OpenAIModel(), state_id=chat_id)
        response = await runner.run(
            document_text=content,
            type_of_examination=type_of_file,
        )

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload_accused_file")
async def upload_file_accused(
    chat_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    This endpoint handles accused facts file pipeline

    Args:
        chat_id (str): The chat ID for the session.
        file (UploadFile): The file to be processed.

    Returns:
        dict[str, Any]: The response from the judgement process.

    Raises:
        HTTPException: If an error occurs during processing.
    """
    try:
        if chat_id == None or chat_id == "":
            # Chat id cannot be none or empty
            raise ValueError(f"Empty Chat Id: {chat_id}")

        # Step 0: Read the file
        content = await file.read()

        # Step 1: Run the Complaint File Process
        runner = RunnerAccusedFile(model=OpenAIModel(), state_id=chat_id)
        response = await runner.run(document_text=content)
        logger.info("Complaint File Process Completed Successfully")

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload_arguments_file")
async def upload_file_arguments(
    party: str = Form(...),
    chat_id: str = Form(...),
    mode_of_retrieval: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    This endpoint handles arguments file pipeline for both Complaninant and Accused

    Args:
        party (str): String that indicates if this argument file belongs to 'Complainant' or 'Accused'
        chat_id (str): The chat ID for the session.
        file (UploadFile): The file to be processed.

    Returns:
        dict[str, Any]: The response from the arguments process.

    Raises:
        HTTPException: If an error occurs during arguments processing.
    """
    try:
        if chat_id == None or chat_id == "":
            # Chat id cannot be none or empty
            raise ValueError(f"Empty Chat Id: {chat_id}")

        if party not in ["Complainant", "Accused"]:
            raise ValueError(
                f"Invalid party parameter: {party}. Should be either 'Complainant' or 'Accused'"
            )
        if mode_of_retrieval not in ["Facts", "HeadNote", "Extracted Case Records"]:
            raise HTTPException(
                status_code=400,
                detail=f"""
                mode of retrieval is set to {mode_of_retrieval}, should be either 'Facts',
                'HeadNote' or 'Extracted Case Records'
                """,
            )

        # Step 0: Read the file
        content = await file.read()

        # Step 1: Run the Complaint File Process
        runner = RunnerArgumentsProcess(
            model=OpenAIModel(),
            state_id=chat_id,
        )
        response = await runner.run(
            document_text=content,
            party=party,
            mode_of_retrieval=mode_of_retrieval,
        )
        logger.info("Arguments File Process Completed Successfully")
        current_case_state: str = response.get("case_state", "convict")

        resolution_runner = RunnerResolutionEvidence(
            model=OpenAIModel(),
            state_id=chat_id,
        )

        resolution_response: dict[str, Any] = await resolution_runner.run(
            response.get("case_data", {})
        )
        if (
            current_case_state == "convict"
            and resolution_response.get("case_state", "convict") == "acquit"
        ):
            current_case_state = "acquit"

        return {
            **{key: response[key] for key in response.keys() if key != "case_data"},
            **resolution_response,
            "current_case_state": current_case_state,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/draft_judgement")
async def draft_judgement_endpoint(
    chat_id: str = Form(...),
    case_state: str = Form(...),
) -> dict[str, Any]:
    """
    This is endpoint for generating a draft judgement

    Args:
        chat_id (str): The chat ID for the session.
        case_state (str): State of the case, should be 'convict' (default) or 'acquit'

    Returns:
        dict[str, Any]: The judgement along with sentence for convicted

    Raises:
        HTTPException: If an error occurs during arguments processing.
    """
    try:
        if chat_id == None or chat_id == "":
            # Chat id cannot be none or empty
            raise ValueError(f"Empty Chat Id: {chat_id}")

        if case_state not in ["convict", "acquit"]:
            # raise error stating the case state should be the above
            raise ValueError(
                f"""The state of the case should either be 'convict' or 'acquit'.
            But it is set as {case_state}"""
            )

        judgement_runner = RunnerJudgementFile(
            model=OpenAIModel(),
            state_id=chat_id,
        )
        response = await judgement_runner.run(case_state=case_state)

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload_mitigating_document")
async def upload_mitigating_document(
    chat_id: str = Form(...),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    This is endpoint for uploading mitigating document

    Args:
        chat_id (str): The chat ID for the session.
        file (UploadFile): The file to be processed.

    Returns:
        dict[str, Any]: Success status of the uploading of the file

    Raises:
        HTTPException: If an error occurs during uploading process
    """
    try:
        if chat_id == None or chat_id == "":
            # Chat id cannot be none or empty
            raise ValueError(f"Empty Chat Id: {chat_id}")

        # Step 0: Read the file
        content = await file.read()

        runner = UploadMitigatingDocument(
            model=OpenAIModel(),
            state_id=chat_id,
        )

        response = await runner.upload_mitigating_document(document_text=content)

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
