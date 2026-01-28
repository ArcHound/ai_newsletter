from abc import ABC, abstractmethod


class AIClient(ABC):
    # probably could split these into interfaces by capability, but this is fine for now

    @abstractmethod
    def embed_single(self, text: str):
        raise NotImplementedError("Abstract class")

    @abstractmethod
    def embed_batch(self, texts: list[str]):
        raise NotImplementedError("Abstract class")

    @abstractmethod
    def chat(self, message: str):
        raise NotImplementedError("Abstract class")

    @abstractmethod
    def single_chat(self, message: str):
        raise NotImplementedError("Abstract class")
