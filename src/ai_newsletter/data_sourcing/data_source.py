from abc import ABC, abstractmethod
import datetime

from ai_newsletter.models import Entry, SourceModel

class DataSource(ABC):
    def _init__(self, id: str, ref: str, source: str):
        self.id = id
        self.ref = ref
        self.source = source
        self.source_type = self.__class__.__name__

    @abstractmethod
    def get_entries(
        self, date_from: datetime.datetime, date_to: datetime.datetime
    ) -> list[Entry]:
        pass
