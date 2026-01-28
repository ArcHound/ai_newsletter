#!/usr/bin/env python3

import os
import json
import csv
import logging
import sys
import time
import math
import datetime
import pprint
from functools import update_wrapper

import click
from dotenv import load_dotenv
import requests
import requests_cache

from ai_newsletter import logger_name
from ai_newsletter.clerk import Clerk
from ai_newsletter.reporter import Reporter
from ai_newsletter.models import (
    SubscriberModel,
    NewsletterModel,
    SourceTypes,
    SourceModel,
    SourceAssignmentModel,
    SubscriptionModel,
)
from ai_newsletter.ai.ai_client import AIClient
from ai_newsletter.ai.mistral_ai_client import MistralAIClient
from ai_newsletter.ai.simple_agent import SimpleAgent
from ai_newsletter.data_sourcing.rss import RSS
from ai_newsletter.distribution.mailjet import MailjetDistributor

requests_cache.install_cache(
    cache_name="ai_newsletter_requests_cache", backend="sqlite", expire_after=10800
)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()],
)
log = logging.getLogger(logger_name)

default_db = "sqlite:///ai_newsletter.sqlite3"

log_levels = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def log_decorator(f):
    @click.pass_context
    def new_func(ctx, *args, **kwargs):
        ctx.ensure_object(dict)
        if ctx.params.get("log_level", False):
            ctx.obj["log_level"] = ctx.params["log_level"]
        log.setLevel(log_levels[ctx.obj["log_level"]])
        r = ctx.invoke(f, *args, **kwargs)
        return r

    return update_wrapper(new_func, f)


def time_decorator(f):
    @click.pass_context
    def new_func(ctx, *args, **kwargs):
        t1 = time.perf_counter()
        try:
            log.info("Starting")
            r = ctx.invoke(f, *args, **kwargs)
            return r
        except Exception as e:
            raise e
        finally:
            log.info("Finishing")
            t2 = time.perf_counter()
            mins = math.floor(t2 - t1) // 60
            hours = mins // 60
            secs = (t2 - t1) - 60 * mins - 3600 * hours
            log.info(f"Execution in {hours:02d}:{mins:02d}:{secs:0.4f}")

    return update_wrapper(new_func, f)


@click.group()
@click.option(
    "--log-level",
    default="WARNING",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]),
    show_default=True,
    help="Set logging level.",
    envvar="LOG_LEVEL",
)
@click.option(
    "--db",
    default=default_db,
    type=click.Path(readable=True, writable=True, file_okay=True, dir_okay=False),
    show_default=True,
    help="Set database file.",
    envvar="DB",
)
@log_decorator
@click.pass_context
def cli(ctx, log_level, db):
    """Console script for ai_newsfeed."""
    ctx.ensure_object(dict)
    ctx.obj["db"] = db
    log.info(f"Using database {db}")
    ctx.obj["clerk"] = Clerk(ctx.obj["db"])
    pass


@cli.group()
@click.pass_context
def newsletter(ctx):
    """Newsletter commands"""
    pass


@newsletter.command(name="add")
@log_decorator
@time_decorator
@click.pass_context
def create_newsletter(
    ctx,
):
    """Add new newsletter"""
    log.info("Add new newsletter")
    clerk = ctx.obj["clerk"]
    label = click.prompt("Enter newsletter name", type=str)
    filter_instructions = click.edit("Enter instructions to filter articles")
    summary_instructions = click.edit("Enter instructions to summarize articles")
    n = NewsletterModel(label=label, filter_instructions=filter_instructions, summary_instructions=summary_instructions)
    clerk.add_newsletter(n)


@newsletter.command(name="list")
@log_decorator
@time_decorator
@click.pass_context
def list_newsletters(
    ctx,
):
    """List all newsletters"""
    log.info("List newsletters")
    clerk = ctx.obj["clerk"]
    newsletters = clerk.list_newsletters()
    for newsletter in newsletters:
        click.echo(f"{newsletter.id}: {newsletter.label}")


@newsletter.command(name="remove")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter id to remove (use list newsletters to see ids)",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def remove_newsletter(
    ctx,
    newsletter,
):
    """Remove newsletter"""
    log.info("Remove newsletter {n}")
    clerk = ctx.obj["clerk"]
    clerk.remove_newsletter(newsletter)


@cli.group()
@click.pass_context
def sources(ctx):
    """Sources commands"""
    pass


@sources.command(name="add")
@click.option(
    "-r",
    "--ref",
    help="Source reference (URL)",
    prompt="Source reference (URL)",
    type=str,
)
@click.option(
    "-n",
    "--name",
    help="Source name",
    prompt="Source name",
    type=str,
)
@click.option(
    "-t",
    "--source-type",
    help="Type of source",
    type=click.Choice(["RSS"]),
    prompt="Source type",
    default="RSS",
)
@log_decorator
@time_decorator
@click.pass_context
def add_source(
    ctx,
    ref,
    name,
    source_type,
):
    """Add source"""
    log.info("Add source")
    clerk = ctx.obj["clerk"]
    clerk.add_source_with_check(name, ref, source_type)


@sources.command(name="assign")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter id to add source to",
    prompt="Newsletter id to add source to",
    type=str,
)
@click.option(
    "-s",
    "--source",
    help="Source id to add to newsletter",
    prompt="Source id to add to newsletter",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def bind_source(
    ctx,
    newsletter,
    source,
):
    """Add source to newsletter"""
    log.info(f"Add source {source} to newsletter {newsletter}")
    clerk = ctx.obj["clerk"]
    clerk.assign_source(source, newsletter)


@sources.command(name="unassign")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter to remove sources from",
    prompt="Newsletter id",
    type=str,
)
@click.option(
    "-i",
    "--source-id",
    help="Source to remove",
    prompt="Source id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def unassign_source(
    ctx,
    newsletter,
    source_id,
):
    """Remove source from newsletter"""
    log.info(f"Remove source {source_id} from newsletter {newsletter}")
    clerk = ctx.obj["clerk"]
    clerk.unassign_source(source_id, newsletter)


@sources.command(name="list")
@log_decorator
@time_decorator
@click.pass_context
def list_sources(
    ctx,
):
    """List all sources"""
    log.info(f"List all sources")
    clerk = ctx.obj["clerk"]
    sources = clerk.list_sources()
    click.echo(pprint.pformat([{"id":s.id, "type":s.source_type, "name":s.name, "ref":s.ref} for s in sources]))


@sources.command(name="list-newsletter")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter to list sources of",
    prompt="Newsletter id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def list_sources_newsletter(
    ctx,
    newsletter,
):
    """List sources of newsletter"""
    log.info(f"List sources of newsletter {newsletter}")
    clerk = ctx.obj["clerk"]
    sources = clerk.get_sources_for_newsletter(newsletter)
    click.echo(pprint.pformat([{"id":s.id, "type":s.source_type, "name":s.name, "ref":s.ref} for s in sources]))


@cli.group()
@click.pass_context
def subscribers(ctx):
    """Subscriber commands"""
    pass


@subscribers.command(name="register")
@log_decorator
@time_decorator
@click.pass_context
def register(
    ctx,
):
    """Register new subscriber"""
    log.info("register sub")
    email = click.prompt("Enter email", type=str)
    name = click.prompt("Enter name", type=str)
    clerk = ctx.obj["clerk"]
    clerk.add_subscriber(SubscriberModel(email=email, name=name))


@subscribers.command(name="update")
@click.option(
    "-s",
    "--subscriber",
    help="Subscriber id to send to",
    prompt="Subscriber id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def register(
    ctx,
    subscriber,
):
    """Update subscriber profile"""
    log.info("update sub profile")
    clerk = ctx.obj["clerk"]
    if not clerk.get_subscriber_by_id(subscriber):
        click.echo(f"No subscriber with id {subscriber}")
    else:
        email = click.prompt("Enter email", type=str)
        name = click.prompt("Enter name", type=str)
        clerk = ctx.obj["clerk"]
        clerk.update_subscriber(subscriber, email, name)


@subscribers.command(name="unregister")
@click.option(
    "-s",
    "--subscriber",
    help="Subscriber id to send to",
    prompt="Subscriber id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def unregister(
    ctx,
    subscriber,
):
    """Remove subscriber"""
    log.info("delete sub")
    clerk = ctx.obj["clerk"]
    clerk.remove_subscriber(subscriber)


@subscribers.command(name="subscribe")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter id to pull from",
    prompt="Newsletter id",
    type=str,
)
@click.option(
    "-s",
    "--subscriber",
    help="Subscriber id to send to",
    prompt="Subscriber id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def subscribe(
    ctx,
    newsletter,
    subscriber,
):
    """Subscribe subscriber to newsletter"""
    log.info("sub")
    clerk = ctx.obj["clerk"]
    clerk.subscribe(subscriber, newsletter)


@subscribers.command(name="unsubscribe")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter id to pull from",
    prompt="Newsletter id",
    type=str,
)
@click.option(
    "-s",
    "--subscriber",
    help="Subscriber id to send to",
    prompt="Subscriber id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def unsubscribe(
    ctx,
    newsletter,
    subscriber,
):
    """Unsubscribe subscriber from newsletter"""
    log.info("unsub")
    clerk = ctx.obj["clerk"]
    clerk.unsubscribe(subscriber, newsletter)


@subscribers.command(name="list")
@log_decorator
@time_decorator
@click.pass_context
def list_subscribers(
    ctx,
):
    """List subs"""
    log.info("list subs")
    clerk = ctx.obj["clerk"]
    subscribers = clerk.list_subscribers()
    for s in subscribers:
        click.echo(f"{s.id}: {s.name} <{s.email}>")


@subscribers.command(name="list-newsletter")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter id to pull from",
    prompt="Newsletter id",
    type=str,
)
@log_decorator
@time_decorator
@click.pass_context
def list_subscribers(
    ctx,
    newsletter,
):
    """List subs"""
    log.info("list subs")
    clerk = ctx.obj["clerk"]
    subscribers = clerk.list_subscribers_for_newsletter(newsletter)
    for s in subscribers:
        click.echo(f"{s.id}: {s.name} <{s.email}>")


@cli.group()
@click.pass_context
def report(ctx):
    """Report commands"""
    pass


@report.command(name="daily")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter to pull from",
    prompt="Newsletter id",
    type=str,
)
@click.option(
    "-d",
    "--date",
    help="Day to pull from",
    type=click.DateTime(formats=["%Y-%m-%d"]),
    default=datetime.datetime.now().date().strftime("%Y-%m-%d"),
)
@log_decorator
@time_decorator
@click.pass_context
def get_daily(
    ctx,
    newsletter,
    date,
):
    """Get daily newsletter"""
    log.info("get daily")
    mistral_key = os.environ.get("MISTRAL_AI_KEY",None)
    if mistral_key is None:
        raise ValueError("Mistral AI key not found - set the MISTRAL_AI_KEY environment variable")
    mailjet_key = os.environ.get("MAILJET_API_KEY",None)
    if mailjet_key is None:
        raise ValueError("Mailjet API key not found - set the MAILJET_API_KEY environment variable")
    mailjet_secret = os.environ.get("MAILJET_SECRET_KEY",None)
    if mailjet_secret is None:
        raise ValueError("Mailjet secret key not found - set the MAILJET_SECRET_KEY environment variable")

    clerk = ctx.obj["clerk"]
    reporter = Reporter(clerk)
    reporter.init_newsletter(newsletter)

    small_client = MistralAIClient(mistral_key, chat_model="mistral-small-latest")
    big_client = MistralAIClient(mistral_key, chat_model="mistral-large-latest")
    agent = SimpleAgent(small_ai_client=small_client, big_ai_client=big_client)
    reporter.assign_agent(agent)

    issue = reporter.get_daily(date)
    distributor = MailjetDistributor(mailjet_key, mailjet_secret)
    subscribers = clerk.list_subscribers_for_newsletter(newsletter)
    distributor.send_newsletter(issue, subscribers)
    click.echo(issue.content)

@report.command(name="weekly")
@click.option(
    "-n",
    "--newsletter",
    help="Newsletter id to pull from",
    prompt="Newsletter id",
    type=str,
)
@click.option(
    "-d",
    "--date",
    help="Get news from date and 7 days back",
    type=click.DateTime(formats=["%Y-%m-%d"]),
    default=datetime.datetime.now().date().strftime("%Y-%m-%d"),
)
@log_decorator
@time_decorator
@click.pass_context
def get_weekly(
    ctx,
    newsletter,
    date,
):
    """Get weekly newsletter"""
    log.info("get weekly")
    mistral_key = os.environ.get("MISTRAL_AI_KEY",None)
    if mistral_key is None:
        raise ValueError("Mistral AI key not found - set the MISTRAL_AI_KEY environment variable")
    mailjet_key = os.environ.get("MAILJET_API_KEY",None)
    if mailjet_key is None:
        raise ValueError("Mailjet API key not found - set the MAILJET_API_KEY environment variable")
    mailjet_secret = os.environ.get("MAILJET_SECRET_KEY",None)
    if mailjet_secret is None:
        raise ValueError("Mailjet secret key not found - set the MAILJET_SECRET_KEY environment variable")

    clerk = ctx.obj["clerk"]
    reporter = Reporter(clerk)
    reporter.init_newsletter(newsletter)

    small_client = MistralAIClient(mistral_key, chat_model="mistral-small-latest")
    big_client = MistralAIClient(mistral_key, chat_model="mistral-large-latest")
    agent = SimpleAgent(small_ai_client=small_client, big_ai_client=big_client)
    reporter.assign_agent(agent)

    issue = reporter.get_weekly(date)
    distributor = MailjetDistributor(mailjet_key, mailjet_secret)
    subscribers = clerk.list_subscribers_for_newsletter(newsletter)
    distributor.send_newsletter(issue, subscribers)
    click.echo(issue.content)


if __name__ == "__main__":
    cli.add_command(newsletter)
    cli()
