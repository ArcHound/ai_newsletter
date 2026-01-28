from ai_newsletter.ai.agent import Agent
from ai_newsletter.ai.ai_client import AIClient
from ai_newsletter.models import Entry
from ai_newsletter import logger_name

import time
import logging
log = logging.getLogger(logger_name)

filter_prompt = """Your task is to decide if the entry below is relevant to include in a newsletter with the following description. First, the description of the newsletter:

{instructions}

This is the entry to evaluate:

{entry}

Please respond with only "USE" or "DISCARD" to indicate if the entry should be included in the newsletter.
"""

separator = "------------------------------------------"

compile_prompt = """Your task is to summarize the articles below into a newsletter document. Answer only with the newsletter contents, don't add anything else. The articles are separated by {separator}. Always use links that are included when referring to articles. Here are additional instructions for the newsletter: 

{instructions}

Here are the entries to pull from:

"""

cutoff = 128000

class SimpleAgent(Agent):
    def __init__(self, small_ai_client, big_ai_client):
        self.small_client = small_ai_client
        self.big_client = big_ai_client

    def filter(self, entries: list[Entry], instructions:str) -> list[Entry]:
        good_entries = list()
        for entry in entries:
            time.sleep(1)
            prompt = filter_prompt.format(instructions=instructions, entry=entry.content)
            relevant = self.small_client.single_chat(prompt[:cutoff])
            log.debug(entry.title)
            if "USE" in relevant:
                log.debug("Relevant")
                new_content = self.small_client.single_chat(f"Summarize the following article: {entry.content[:cutoff]}. Answer only with the summary, don't add anything else.")
                new_entry = Entry(
                    title=entry.title, 
                    source=entry.source,
                    source_ref=entry.source_ref,
                    content=new_content,
                    date=entry.date
                )
                good_entries.append(new_entry)
        return good_entries

    def compile(self, entries: list[Entry], instructions:str) -> str:
        full_prompt = compile_prompt.format(separator=separator, instructions=instructions)
        for entry in entries:
            full_prompt += "\n{separator}\n"
            full_prompt += f"Link: {entry.source_ref}\n"
            full_prompt += entry.content
        return self.big_client.single_chat(full_prompt)
