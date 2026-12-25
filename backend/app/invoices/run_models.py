import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, text_enum
from app.extraction.types import Confidence, FieldName, Method


class RunState(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Run(Base):
    """One pass of the pipeline over an invoice. Reading it again creates a new run."""

    __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invoices.id", ondelete="CASCADE"), index=True
    )
    state: Mapped[RunState] = mapped_column(text_enum(RunState, "state"), default=RunState.RUNNING)
    failure_reason: Mapped[str | None]
    # Which tools, model and prompt produced the result, so it can be explained later.
    versions: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WordRow(Base):
    """A word read on a page. Positions go from 0 to 1, starting at the top left."""

    __tablename__ = "words"
    __table_args__ = (
        CheckConstraint(
            "0 <= x0 AND x0 <= x1 AND x1 <= 1 AND 0 <= y0 AND y0 <= y1 AND y1 <= 1",
            name="inside_page",
        ),
    )

    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("runs.id", ondelete="CASCADE"), primary_key=True
    )
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    page: Mapped[int]
    text: Mapped[str]
    x0: Mapped[float]
    y0: Mapped[float]
    x1: Mapped[float]
    y1: Mapped[float]
    score: Mapped[float]


class SuggestionRow(Base):
    """A possible value for a field, with the words it came from."""

    __tablename__ = "suggestions"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), index=True)
    field: Mapped[FieldName] = mapped_column(text_enum(FieldName, "field"))
    value: Mapped[str]
    method: Mapped[Method] = mapped_column(text_enum(Method, "method"))
    word_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))


class FieldValueRow(Base):
    """The value chosen for a field. A value that was not found is empty, never zero."""

    __tablename__ = "field_values"
    __table_args__ = (
        CheckConstraint("(value IS NULL) = (confidence = 'unknown')", name="unknown_is_empty"),
        CheckConstraint("value <> ''", name="not_blank"),
    )

    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("runs.id", ondelete="CASCADE"), primary_key=True
    )
    field: Mapped[FieldName] = mapped_column(text_enum(FieldName, "field"), primary_key=True)
    value: Mapped[str | None]
    confidence: Mapped[Confidence] = mapped_column(text_enum(Confidence, "confidence"))
    reason: Mapped[str]
    word_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))
