"""Typed SQLAlchemy ORM models for researchers and scientific experiments."""
from __future__ import annotations

from datetime import date

from sqlalchemy import CheckConstraint, Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Researcher(Base):
    __tablename__ = "researchers"
    __table_args__ = (CheckConstraint("length(trim(name)) > 0", name="ck_researcher_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    experiments: Mapped[list[Experiment]] = relationship(
        back_populates="researcher", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"Researcher(id={self.id}, name={self.name!r})"


class Experiment(Base):
    __tablename__ = "experiments"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_experiment_name"),
        CheckConstraint("length(trim(parameter)) > 0", name="ck_parameter"),
        CheckConstraint("result BETWEEN -1000000000000 AND 1000000000000", name="ck_result_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    researcher_id: Mapped[int] = mapped_column(
        ForeignKey("researchers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    parameter: Mapped[str] = mapped_column(String(80), nullable=False)
    result: Mapped[float] = mapped_column(Float, nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    # This column is added by the second Alembic migration.
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    researcher: Mapped[Researcher] = relationship(back_populates="experiments")

    def __repr__(self) -> str:
        return f"Experiment(id={self.id}, name={self.name!r}, result={self.result})"
