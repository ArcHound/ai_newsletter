from abc import ABC, abstractmethod
from ai_newsletter.models import Entry

class Agent(ABC):
    
    @abstractmethod
    def filter(self, entries: list[Entry], instructions: str) -> list[Entry]:
        raise NotImplementedError("filter method not implemented")

    @abstractmethod
    def compile(self, entries: list[Entry], instructions: str) -> str:
        raise NotImplementedError("compile method not implemented")
