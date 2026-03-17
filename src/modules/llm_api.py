"""
This module defines APIs for execution
"""

from abc import ABC, abstractmethod
from src.configurations import config
from functools import lru_cache
from fastapi import HTTPException
from typing import Any

from openai import AsyncOpenAI


@lru_cache
def get_openai_settings() -> config.OpenAISettings:
    """
    Retrieves settings for OpenAI model
    """
    return config.OpenAISettings()


@lru_cache
def get_4o_openai_settings() -> config.OpenAISettings4o:
    """
    Retrieves settings for OpenAI 4o model
    """
    return config.OpenAISettings4o()


class BaseEmbedder(ABC):
    """
    Base class for embedding models
    """

    @abstractmethod
    async def embed_text(self, input_text: str) -> list[float]:
        pass


class OpenAIEmbedder(BaseEmbedder):
    """
    Embedding model provided by OpenAI
    """

    def __init__(self):
        self.settings = get_openai_settings()
        self.client = AsyncOpenAI(api_key=self.settings.API_KEY)

    async def embed_text(self, input_text: str) -> list[float]:
        """
        Returns vector embedding of the input text

        Parameters:
            input_text (str): the text that requires embedding

        Returns (list[float]): Vector embeddings for the input text
        """

        embedding = await self.client.embeddings.create(
            input=input_text,
            model=self.settings.EMBEDDINGS_MODEL_NAME,
        )

        return embedding.data[0].embedding


class AIModel(ABC):
    """Abstract Class for Models"""

    @abstractmethod
    async def generate_output(
        self, system_prompt: str, prompt: str, temperature: float, **kwargs
    ) -> dict[str, Any]:
        pass


def object_to_dict(obj: Any) -> Any:
    """
    Converts an object to a dictionary recursively, handling lists and objects with '__dict__' attribute.
    """
    if isinstance(obj, list):
        return [object_to_dict(item) for item in obj]
    elif hasattr(obj, "__dict__"):
        return {key: object_to_dict(value) for key, value in obj.__dict__.items()}
    else:
        return obj


class OpenAIModel(AIModel):
    """
    OpenAI class to generate output given input prompt
    """

    def __init__(self) -> None:
        """
        Initialises settings for OpenAI and sets up the client
        """
        self.settings = get_openai_settings()
        self.async_client = AsyncOpenAI(api_key=self.settings.API_KEY)

    async def generate_output(
        self, system_prompt: str, prompt: str, temperature: float = 0.0, **kwargs
    ) -> dict[str, Any]:
        """
        Asynchronously wait for response for input prompt

        Parameters:
            system_prompt (str): System instructions
            prompt (str): User query
            temperature (float): Default = 0.0, sets the randomness of the output
            **kwargs: For inputs specific to model functionality

        Returns (str): response of OpenAI API endpoint
        """
        try:
            if "response_model" not in kwargs:
                # Means we require to call OpenAI regularly
                response = await self.async_client.chat.completions.create(
                    model=self.settings.MODEL_NAME,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=temperature,
                )
                return {"response": response.choices[0].message.content}

            else:
                # Means we require structured output
                response = await self.async_client.beta.chat.completions.parse(
                    model=self.settings.MODEL_NAME,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0,
                    response_format=kwargs["response_model"],
                )
                response = response.choices[0].message.parsed

                if response:
                    response_output = object_to_dict(response)
                    return response_output

                raise HTTPException(
                    status_code=500,
                    detail="Unable to correctly parse the response",
                )

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"An error occured while processing your request to OpenAI API {e}",
            )


class GPT4oModel(object):
    """
    GPT-4o model to generate output given input prompt
    """

    def __init__(self) -> None:
        self.settings = get_4o_openai_settings()
        self.async_client = AsyncOpenAI(api_key=self.settings.API_KEY)

    async def generate_output(
        self, system_prompt: str, prompt: str, temperature: float = 0.0, **kwargs
    ) -> dict[str, Any]:
        """
        Asynchronously wait for response for input prompt

        Parameters:
            system_prompt (str): System instructions
            prompt (str): User query
            temperature (float): Default = 0.0, sets the randomness of the output
            **kwargs: For inputs specific to model functionality

        Returns (str): response of OpenAI API endpoint
        """
        try:
            if "response_model" not in kwargs:
                # Means we require to call OpenAI regularly
                response = await self.async_client.chat.completions.create(
                    model=self.settings.MODEL_NAME_4o,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=temperature,
                )
                return {"response": response.choices[0].message.content}

            else:
                # Means we require structured output
                response = await self.async_client.beta.chat.completions.parse(
                    model=self.settings.MODEL_NAME_4o,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0,
                    response_format=kwargs["response_model"],
                )
                response = response.choices[0].message.parsed

                if response:
                    response_output = object_to_dict(response)
                    return response_output

                raise HTTPException(
                    status_code=500,
                    detail="Unable to correctly parse the response",
                )

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"An error occured while processing your request to OpenAI API {e}",
            )
