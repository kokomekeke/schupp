from sqlalchemy import Column, String, Numeric, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from quote_backend.db.models.base import Base


class MarketRate(Base):
    __tablename__ = "market_rate_items"
    __table_args__ = {"schema": "pricing"}

    id = Column(UUID(as_uuid=True), primary_key=True)
    category = Column(String, nullable=False)
    unit = Column(String, nullable=False)
    base_price = Column(Numeric, nullable=False)
    currency = Column(String)
    created_at = Column(DateTime, server_default=func.now())


class CompanyRateOverride(Base):
    __tablename__ = "company_rate_overrides"
    __table_args__ = {"schema": "pricing"}

    id = Column(UUID(as_uuid=True), primary_key=True)
    company_id = Column(UUID(as_uuid=True), nullable=False)
    market_rate_id = Column(UUID(as_uuid=True), nullable=False)
    custom_price = Column(Numeric, nullable=False)


class UserRateOverride(Base):
    __tablename__ = "user_rate_overrides"
    __table_args__ = {"schema": "pricing"}

    id = Column(UUID(as_uuid=True), primary_key=True)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    market_rate_id = Column(UUID(as_uuid=True), nullable=False)
    custom_price = Column(Numeric, nullable=False)


class QuoteProject(Base):
    __tablename__ = "quote_projects"
    __table_args__ = {"schema": "pricing"}

    id = Column(UUID(as_uuid=True), primary_key=True)
    user_id = Column(UUID(as_uuid=True))
    company_id = Column(UUID(as_uuid=True))
    name = Column(String)
    original_filename = Column(String)
    created_at = Column(DateTime, server_default=func.now())


class QuoteRun(Base):
    __tablename__ = "quote_runs"
    __table_args__ = {"schema": "pricing"}

    id = Column(UUID(as_uuid=True), primary_key=True)
    project_id = Column(UUID(as_uuid=True))
    llm_model = Column(String)
    prompt_version = Column(String)
    status = Column(String)
    total_price = Column(Numeric)
    currency = Column(String)
    created_at = Column(DateTime, server_default=func.now())


class QuoteLineItem(Base):
    __tablename__ = "quote_line_items"
    __table_args__ = {"schema": "pricing"}

    id = Column(UUID(as_uuid=True), primary_key=True)
    quote_run_id = Column(UUID(as_uuid=True))
    position_id = Column(String)
    description = Column(String)
    quantity = Column(Numeric)
    unit = Column(String)
    detected_category = Column(String)
    applied_rate_source = Column(String)
    applied_rate = Column(Numeric)
    line_total = Column(Numeric)
    created_at = Column(DateTime, server_default=func.now())