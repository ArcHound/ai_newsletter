import datetime
import logging
from ai_newsletter import logger_name
log = logging.getLogger(logger_name)

from ai_newsletter.data_sourcing.source_factory import deserialize_source
from ai_newsletter.models import NewsletterModel, Issue
from ai_newsletter.clerk import Clerk 
from ai_newsletter.ai.agent import Agent

additional_instructions_template = """
This is the {timing} issue of a newsletter called {name}. Today is {date}. Be sure to include these facts in the report.
"""

class Reporter:
    
    def __init__(self, clerk: Clerk, agent=None):
        self.clerk = clerk
        self.agent = agent

    def init_newsletter(self, id: str):
        self.newsletter = self.clerk.get_newsletter_by_id(id)
        self.sources = [deserialize_source(source) for source in self.clerk.get_sources_for_newsletter(id)]

    def assign_agent(self, agent: Agent):
        self.agent = agent

    def compile_report(self, datefrom: datetime.datetime, dateto: datetime.datetime, additional_instructions: str):
        log.info(f"Compiling report from {datefrom} to {dateto}")
        all_entries = list()
        min_datefrom = datetime.datetime.combine(datefrom.date(), datetime.time.min)
        max_dateto = datetime.datetime.combine(dateto.date(), datetime.time.max)
        log.info("Processing sources")
        for source in self.sources:
            all_entries.extend(source.get_entries(min_datefrom, max_dateto))
        log.info("Filtering entries")
        relevant_entries = self.agent.filter(all_entries, self.newsletter.filter_instructions)
        log.info("Compiling report")
        return self.agent.compile(relevant_entries, additional_instructions+self.newsletter.summary_instructions)

    def get_daily(self, date: datetime.datetime):
        log.info(f"Creating daily report for newsletter {self.newsletter.label}")
        additional_instructions = additional_instructions_template.format(timing="daily", name=self.newsletter.label, date=date.strftime("%Y-%m-%d"))
        content = self.compile_report(date - datetime.timedelta(days=1), date, additional_instructions)
        title = f"{self.newsletter.label} - daily {date.strftime('%Y-%m-%d')}"
        issue = Issue(title=title, content=content, newsletter_name=self.newsletter.label)
        return issue

    def get_weekly(self, date: datetime.datetime):
        log.info(f"Creating weekly report for newsletter {self.newsletter.label}")
        additional_instructions = additional_instructions_template.format(timing="weekly", name=self.newsletter.label, date=date.strftime("%Y-%m-%d"))
        content = self.compile_report(date - datetime.timedelta(days=7), date, additional_instructions)
        title = f"{self.newsletter.label} - weekly {date.strftime('%Y-%m-%d')}"
        issue = Issue(title=title, content=content, newsletter_name=self.newsletter.label)
        return issue
