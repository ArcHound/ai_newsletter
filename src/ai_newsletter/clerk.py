import logging

from ai_newsletter import logger_name

log = logging.getLogger(logger_name)

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from functools import wraps

from ai_newsletter.models import (
    NewsletterModel,
    SourceModel,
    SourceTypes,
    SourceAssignmentModel,
    SubscriberModel,
    SubscriptionModel,
)
from ai_newsletter.models import Base


class Clerk:
    def __init__(self, db_path="sqlite:///db.sqlite3"):
        self.engine = create_engine(db_path)

    def get_engine(self):
        return self.engine

    def create_tables(self):
        Base.metadata.create_all(self.engine)

    def get_session(self):
        return Session(self.engine)

    # -----------------------------------
    # Newsletter CRUD
    # -----------------------------------
    def add_newsletter(self, newsletter):
        with self.get_session() as session:
            session.add(newsletter)
            session.commit()

    def list_newsletters(self):
        with self.get_session() as session:
            return session.query(NewsletterModel).all()

    def get_newsletter_by_id(self, newsletter_id):
        with self.get_session() as session:
            return session.query(NewsletterModel).filter_by(id=newsletter_id).first()

    def remove_newsletter(self, newsletter_id):
        newsletter = self.get_newsletter(newsletter_id)
        if newsletter is not None:
            with self.get_session() as session:
                session.delete(newsletter)
                session.commit()

    # -----------------------------------
    # Source CRUD
    # -----------------------------------
    def check_source_type(self, source_type):
        with self.get_session() as session:
            check = (
                session.query(SourceTypes).filter_by(source_type=source_type).first()
            )
        return check is not None

    def get_source_by_id(self, source_id):
        with self.get_session() as session:
            return session.query(SourceModel).filter_by(id=source_id).first()

    def list_sources(self):
        with self.get_session() as session:
            return session.query(SourceModel).all()

    def add_source(self, source):
        with self.get_session() as session:
            session.add(source)
            session.commit()

    def add_source_with_check(self, name, ref, source_type):
        if not self.check_source_type(source_type):
            raise ValueError(f"Invalid source type: {source_type}")
        self.add_source(SourceModel(name=name, ref=ref, source_type=source_type))

    def delete_source(self, source):
        with self.get_session() as session:
            session.delete(source)
            session.commit()

    # -----------------------------------
    # Source <-> Newsletter CRUD
    # -----------------------------------
    def get_sources_for_newsletter(self, newsletter_id):
        with self.get_session() as session:
            newsletter = (
                session.query(NewsletterModel).filter_by(id=newsletter_id).first()
            )
            if newsletter is None:
                raise ValueError(f"Invalid newsletter id {newsletter_id}")
            # join SourceModel and SourceAssignmentModel on source_id
            return (
                session.query(SourceModel)
                .join(SourceAssignmentModel)
                .filter(SourceAssignmentModel.newsletter_id == newsletter.id)
                .all()
            )

    def assign_source(self, source_id, newsletter_id):
        source_assignment = SourceAssignmentModel(
            source_id=source_id, newsletter_id=newsletter_id
        )
        with self.get_session() as session:
            source = session.query(SourceModel).filter_by(id=source_id).first()
            if source is None:
                raise ValueError(f"Invalid source id {source_id}")
            newsletter = (
                session.query(NewsletterModel).filter_by(id=newsletter_id).first()
            )
            if newsletter is None:
                raise ValueError(f"Invalid newsletter id {newsletter_id}")
            old_assignment = (
                session.query(SourceAssignmentModel)
                .filter_by(source_id=source_assignment.source_id)
                .filter_by(newsletter_id=source_assignment.newsletter_id)
                .first()
            )
            if old_assignment:
                return
            else:
                session.add(source_assignment)
                session.commit()

    def unassign_source(self, source_id, newsletter_id):
        with self.get_session() as session:
            source = session.query(SourceModel).filter_by(id=source_id).first()
            if source is None:
                raise ValueError(f"Invalid source id {source_id}")
            newsletter = (
                session.query(NewsletterModel).filter_by(id=newsletter_id).first()
            )
            if newsletter is None:
                raise ValueError(f"Invalid newsletter id {newsletter_id}")
            source_assignment = (
                session.query(SourceAssignmentModel)
                .filter_by(source_id=source_id, newsletter_id=newsletter_id)
                .first()
            )
            if source_assignment is not None:
                session.delete(source_assignment)
                session.commit()

    # -----------------------------------
    # Subscriber CRUD
    # -----------------------------------

    def add_subscriber(self, subscriber):
        with self.get_session() as session:
            session.add(subscriber)
            session.commit()

    def get_subscriber_by_id(self, subscriber_id):
        with self.get_session() as session:
            return session.query(SubscriberModel).filter_by(id=subscriber_id).first()

    def update_subscriber(self, subscriber_id, email, name):
        with self.get_session() as session:
            subscriber = (
                session.query(SubscriberModel).filter_by(id=subscriber_id).first()
            )
            subscriber.email = email
            subscriber.name = name
            session.commit()

    def remove_subscriber(self, subscriber_id):
        with self.get_session() as session:
            subscriber = (
                session.query(SubscriberModel).filter_by(id=subscriber_id).first()
            )
            if subscriber is None:
                raise ValueError(f"Invalid subscriber id {subscriber_id}")
            else:
                session.delete(subscriber)
                session.commit()

    def list_subscribers(self):
        with self.get_session() as session:
            return session.query(SubscriberModel).all()

    # -----------------------------------
    # Subscriber <-> Newsletter CRUD
    # -----------------------------------

    def subscribe(self, subscriber_id, newsletter_id):
        with self.get_session() as session:
            subscriber = (
                session.query(SubscriberModel).filter_by(id=subscriber_id).first()
            )
            if subscriber is None:
                raise ValueError(f"Invalid subscriber id {subscriber_id}")
            newsletter = (
                session.query(NewsletterModel).filter_by(id=newsletter_id).first()
            )
            if newsletter is None:
                raise ValueError(f"Invalid newsletter id {newsletter_id}")
            # check if subscription already exists
            subscription = (
                session.query(SubscriptionModel)
                .filter_by(subscriber_id=subscriber.id, newsletter_id=newsletter.id)
                .first()
            )
            if subscription:
                # already subscribed, nothing to do
                return
            else:
                subscription = SubscriptionModel(
                    subscriber_id=subscriber.id, newsletter_id=newsletter.id
                )
                session.add(subscription)
                session.commit()

    def unsubscribe(self, subscriber_id, newsletter_id):
        with self.get_session() as session:
            subscriber = (
                session.query(SubscriberModel).filter_by(id=subscriber_id).first()
            )
            if subscriber_id is None:
                raise ValueError(f"Invalid subscriber id {subscriber_id}")
            newsletter = (
                session.query(NewsletterModel).filter_by(id=newsletter_id).first()
            )
            if newsletter_id is None:
                raise ValueError(f"Invalid newsletter id {newsletter_id}")
            subscription = (
                session.query(SubscriptionModel)
                .filter_by(subscriber_id=subscriber.id, newsletter_id=newsletter.id)
                .first()
            )
            if subscription:
                session.delete(subscription)
                session.commit()

    def list_subscribers_for_newsletter(self, newsletter_id):
        with self.get_session() as session:
            newsletter = (
                session.query(NewsletterModel).filter_by(id=newsletter_id).first()
            )
            if newsletter is None:
                raise ValueError(f"Invalid newsletter id {newsletter_id}")
            return (
                session.query(SubscriberModel)
                .join(SubscriptionModel)
                .filter(SubscriptionModel.newsletter_id == newsletter.id)
                .all()
            )
