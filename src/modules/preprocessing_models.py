"""
This module provides PDF text extraction and local file-based storage
for the open-source version of LKG Pilot.

Azure Document Intelligence, Pinecone, and Azure Blob Storage have been
removed. This version uses pytesseract for OCR and a local JSON file store.
"""

import pytesseract
from pdf2image import convert_from_bytes
from abc import ABC, abstractmethod
from io import BytesIO
from PIL import Image
from typing import Any
from src.helper.helper import get_logger, suppress_logging

import json
import os

logger = get_logger(name=__name__)


# ========================================================
#            1. PDF Text Extraction
# ========================================================


class base_image_extractor(ABC):
    """
    Base class for extracting text from scanned PDFs.
    """

    @abstractmethod
    async def extract_images(self, pdf_file: bytes, **kwargs) -> str:
        pass


class simple_image_extract(base_image_extractor):
    """
    Extracts text from PDF pages using pdf2image + pytesseract OCR.
    """

    def __init__(self, dpi: int = 300) -> None:
        self.dpi = dpi

    async def extract_images(self, pdf_file: bytes, **kwargs) -> str:
        """
        Convert each PDF page to an image, then OCR to extract text.

        Args:
            pdf_file: PDF file content in bytes.

        Returns:
            Concatenated text from all pages.
        """
        logger.info("Starting to convert PDF file to pages")
        try:
            pages = convert_from_bytes(pdf_file=pdf_file, dpi=self.dpi)
        except Exception as e:
            logger.error(e)
            raise ValueError("Error extracting images from PDF") from e

        logger.info("Converted PDF file to pages")
        list_text = []

        for i, page in enumerate(pages):
            img_byte_arr = BytesIO()
            page.save(img_byte_arr, format="PNG")
            img_byte_arr = img_byte_arr.getvalue()

            text = pytesseract.image_to_string(Image.open(BytesIO(img_byte_arr)))
            logger.info(f"Converted to text for page {i}/{len(pages)}")
            list_text.append(text)

        return "\n\n".join(list_text)


# ========================================================
#            2. Local File-Based Storage
# ========================================================


class BaseUploader(ABC):
    """Base class for uploading/storing data."""

    @abstractmethod
    async def upload_data(self, data: str, **kwargs) -> None:
        pass


class BaseRetriever(ABC):
    """Base class for retrieving data."""

    @abstractmethod
    async def retrieve_data(self, query: str, **kwargs) -> None:
        pass


class LocalFileDatabase(BaseUploader, BaseRetriever):
    """
    Simple local file-based storage that replaces Azure Blob Storage.

    Data is stored as JSON files under a configurable directory.
    This is suitable for research and development purposes.
    """

    def __init__(self, storage_dir: str = "./data/blob_store") -> None:
        self._storage_dir = storage_dir
        os.makedirs(self._storage_dir, exist_ok=True)

    def _get_file_path(self, blob_name: str) -> str:
        """Converts a blob name to a local file path."""
        safe_name = blob_name.replace("/", "__")
        return os.path.join(self._storage_dir, safe_name)

    async def upload_data(self, data: str, **kwargs) -> None:
        """
        Writes data to a local file.

        Kwargs:
            blob_name (str): Identifier for the stored data.
        """
        file_path = self._get_file_path(kwargs["blob_name"])
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(data)

    async def retrieve_data(self, query: str, **kwargs) -> str:
        """
        Reads data from a local file.

        Args:
            query: The blob name / identifier.
        """
        file_path = self._get_file_path(query)
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    async def blob_exists(self, blob_name: str) -> bool:
        """Check if a blob (local file) exists."""
        return os.path.exists(self._get_file_path(blob_name))


# Alias for backward compatibility with internal imports
BlobDatabase = LocalFileDatabase
