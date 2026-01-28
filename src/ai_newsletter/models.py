import dataclasses
from sqlalchemy import Column, Integer, String, ForeignKey, Table
from sqlalchemy.types import Text
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase


class Base(DeclarativeBase):
    pass


class SubscriberModel(Base):
    __tablename__ = "subscribers"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    def __repr__(self):
        return f"SubscriberModel(id={self.id}, email={self.email}, name={self.name})"


class NewsletterModel(Base):
    __tablename__ = "newsletters"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    filter_instructions: Mapped[str] = mapped_column(Text, nullable=False)
    summary_instructions: Mapped[str] = mapped_column(Text, nullable=False)

    def __repr__(self):
        return f"NewsletterModel(id={self.id}, label={self.label}, instructions={self.instructions})"


class SourceTypes(Base):
    __tablename__ = "source_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_type: Mapped[str] = mapped_column(String(255), nullable=False)


class SourceModel(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    ref: Mapped[str] = mapped_column(String(512), nullable=False)
    source_type: Mapped[int] = mapped_column(ForeignKey("source_types.id"))

    def __repr__(self):
        return f"SourceModel(id={self.id}, source={self.source}, source_type={self.source_type})"


class SourceAssignmentModel(Base):
    __tablename__ = "source_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"))
    newsletter_id: Mapped[int] = mapped_column(
        ForeignKey("newsletters.id", ondelete="CASCADE")
    )

    def __repr__(self):
        return f"SourceAssignmentModel(id={self.id}, source_id={self.source_id}, newsletter_id={self.newsletter_id})"


class SubscriptionModel(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscriber_id: Mapped[int] = mapped_column(
        ForeignKey("subscribers.id", ondelete="CASCADE")
    )
    newsletter_id: Mapped[int] = mapped_column(
        ForeignKey("newsletters.id", ondelete="CASCADE")
    )

    def __repr__(self):
        return f"SubscriptionModel(id={self.id}, subscriber_id={self.subscriber_id}, newsletter_id={self.newsletter_id})"


@dataclasses.dataclass
class Entry:
    title: str
    source: str
    source_ref: str
    date: str
    content: str
    tags: list[str]=dataclasses.field(default_factory=list)

    def __str__(self):
        return f"{self.title} ({self.date})"

@dataclasses.dataclass
class Issue:
    newsletter_name: str
    title: str
    content: str
