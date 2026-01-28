import markdown
from mailjet_rest import Client

from ai_newsletter.distribution.distributor import Distributor
from ai_newsletter import logger_name
from ai_newsletter.models import Issue, SubscriberModel

import logging

log = logging.getLogger(logger_name)

class MailjetDistributor(Distributor):

    def __init__(self, mailjet_api_key, mailjet_secret_key, email_from="news@miloslavhomer.cz"):
        self.client = Client(auth=(mailjet_api_key, mailjet_secret_key), version='v3.1')
        self.email_from = email_from

    def prepare_email(self, content):
        return markdown.markdown(content)

    def send_email(self, email, subscriber):
        email_to_send = email.copy()
        email_to_send["To"] = [{"Email": subscriber.email, "Name": subscriber.name}]
        result = self.client.send.create(data={"Messages":[email_to_send]})
        log.info(result.json())

    def send_newsletter(self, issue: Issue, subscribers:list[SubscriberModel]):
        email_content = self.prepare_email(issue.content)
        email = {
            "From": {
                "Email": self.email_from,
                "Name": issue.newsletter_name,
            },
            "Subject": issue.title,
            "TextPart": issue.content,
            "HTMLPart": email_content,
        }
        for subscriber in subscribers:
            self.send_email(email, subscriber)
