from abc import ABC, abstractmethod
from ai_newsletter.models import Issue, SubscriberModel

class Distributor(ABC):

    @abstractmethod
    def send_newsletter(self, newsletter:Issue, subscribers: list[SubscriberModel]):
        raise NotImplementedError("Subclasses must implement this method")
