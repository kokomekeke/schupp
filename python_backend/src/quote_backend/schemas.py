# app/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from decimal import Decimal
from datetime import date


class QuoteItemIn(BaseModel):
    sku: Optional[str] = None
    name: str
    description: Optional[str] = ""
    qty: Decimal = Field(gt=0)
    unit: str = "db"
    unit_price_net: Decimal = Field(ge=0)
    vat_percent: int = Field(ge=0, le=27)


class CustomerIn(BaseModel):
    name: str
    company: Optional[str] = ""
    address: Optional[str] = ""
    email: Optional[str] = ""


class QuoteGenerateIn(BaseModel):
    language: Literal["hu", "en"] = "hu"
    currency: str = "HUF"
    customer: CustomerIn
    items: List[QuoteItemIn]
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    valid_until: Optional[date] = None
    tone: Literal["formal", "neutral", "friendly"] = "formal"
    notes: Optional[str] = ""


class QuoteItemOut(BaseModel):
    sku: Optional[str] = None
    name: str
    description: str
    qty: Decimal
    unit: str
    unit_price_net: Decimal
    vat_percent: int
    line_net: Decimal
    line_vat: Decimal
    line_gross: Decimal


class TotalsOut(BaseModel):
    net: Decimal
    vat: Decimal
    gross: Decimal
    currency: str


class QuoteOut(BaseModel):
    language: str
    customer: CustomerIn
    items: List[QuoteItemOut]
    totals: TotalsOut
    payment_terms: str
    delivery_time: str
    valid_until: Optional[date] = None
    notes: str


class QuoteGenerateOut(BaseModel):
    quote: QuoteOut
    cover_letter_markdown: str
    missing_fields: List[str] = []
    prompt_version: str
    llm_provider: str
