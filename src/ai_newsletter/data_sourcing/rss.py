import datetime

import feedparser
import requests
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

from ai_newsletter.data_sourcing.data_source import DataSource
from ai_newsletter.models import Entry

import logging
from ai_newsletter import logger_name

log = logging.getLogger(logger_name)

def parse_date(date):
    done = False
    entry_date = None
    try:
        entry_date = datetime.datetime.strptime(date, "%a, %d %b %Y %H:%M:%S %z").astimezone(datetime.timezone.utc)
        done = True
    except:
        pass
    if done:
        return entry_date
    try:
        entry_date = datetime.datetime.strptime(date, "%a, %d %b %Y %H:%M:%S %Z").astimezone(datetime.timezone.utc)
        done = True
    except:
        pass
    if done:
        return entry_date
    try:
        entry_date = datetime.datetime.strptime(date, "%a, %d %b %Y %H:%M:%S").astimezone(datetime.timezone.utc)
        done = True
    except:
        pass
    if done:
        return entry_date
    return datetime.datetime.strptime('01 Jan 1970 00:00:00', '%d %b %Y %H:%M:%S').astimezone(datetime.timezone.utc)


class RSS(DataSource):
    def __init__(self, name, ref):
        self.ref = ref
        self.name = name

    def try_content(self, link, description):
        try:
            log.debug(f"Getting {link}")
            response = requests.get(link)
            log.debug(response.status_code)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                return MarkdownConverter().convert_soup(soup)
            else:
                return description
        except Exception as e:
            log.error(f"Error fetching content: {e}")
            return description

    def get_entries(
        self, date_from: datetime.datetime, date_to: datetime.datetime
    ) -> list[Entry]:
        # Implement RSS data fetching logic here
        log.info(f"Checking feed {self.ref}")
        feed = feedparser.parse(self.ref)
        entries = list()
        for entry in feed.entries:
            entry_date = parse_date(entry.published)
            # entry_date =datetime.datetime.strptime(entry.published, "%a, %d %b %Y %H:%M:%S %z").astimezone(datetime.timezone.utc)
            if date_from.astimezone(datetime.timezone.utc) <= entry_date and date_to.astimezone(datetime.timezone.utc) >= entry_date:
                log.debug(f"Entry: {entry.link} at {entry_date}")
                log.debug(f"From: {date_from.astimezone(datetime.timezone.utc)}")
                log.debug(f"To: {date_to.astimezone(datetime.timezone.utc)}")
                content = self.try_content(entry.link, entry.get("description", ""))     
                new_e = Entry(title=entry.title, source=self.name, source_ref=entry.link, date=entry_date, content=content, tags=[])
                entries.append(new_e)
        # log.debug(entries)
        return entries
