import time
from pathlib import Path

import numpy as np
from mistralai import Mistral
from tqdm import tqdm

import logging

from ai_newsletter import logger_name

log = logging.getLogger(logger_name)

from ai_newsletter.ai.ai_client import AIClient


class MistralAIClient(AIClient):
    def __init__(
        self,
        api_key,
        chat_model="mistral-large-latest",
        embedding_model="mistral-embed",
        ocr_model="mistral-ocr-latest",
        api_wait_s=1.8,
        split_chunks=100,
    ):
        self.api_key = api_key
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self.ocr_model = ocr_model
        self.api_wait_s = api_wait_s
        self.split_chunks = split_chunks
        self.client = Mistral(api_key=api_key)

    def embed_single(self, text: str) -> np.array:
        time.sleep(self.api_wait_s)
        res = self.client.embeddings.create(model=self.embedding_model, inputs=[text])
        return np.array([res.data[0].embedding])

    def embed_batch(self, texts: list[str]) -> list[np.array]:
        embeds = list()
        chunks = [
            texts[i : i + self.split_chunks]
            for i in range(0, len(texts), self.split_chunks)
        ]
        for chunk in tqdm(chunks):
            time.sleep(self.api_wait_s)
            res = self.client.embeddings.create(
                model=self.embedding_model,
                inputs=chunk,
            )
            embeds += [np.array(x.embedding) for x in res.data]
        return embeds

    def single_chat(self, message: str) -> str:
        messages = [{"role": "user", "content": message}]
        time.sleep(self.api_wait_s)
        chat_response = self.client.chat.complete(
            model=self.chat_model, messages=messages
        )
        return chat_response.choices[0].message.content

    def chat(self, message: str) -> str:
        messages = [{"role": "user", "content": message}]
        time.sleep(self.api_wait_s)
        chat_response = self.client.chat.complete(
            model=self.chat_model, messages=messages
        )
        return chat_response.choices[0].message.content

    def ocr(self, document: Path, filename: str) -> dict:
        uploaded_pdf = self.client.files.upload(
            file={
                "file_name": filename,
                "content": open(document, "rb"),
            },
            purpose="ocr",
        )
        time.sleep(self.api_wait_s)
        signed_url = self.client.files.get_signed_url(file_id=uploaded_pdf.id)
        # just to be sure
        time.sleep(self.api_wait_s)
        ocr_response = self.client.ocr.process(
            model=self.ocr_model,
            document={
                "type": "document_url",
                "document_url": signed_url.url,
            },
        )
        time.sleep(self.api_wait_s)
        # I should probably define a better format to return. Oh well, this I don't want as a required functionality of the client yet.
        return ocr_response
