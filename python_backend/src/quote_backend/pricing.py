# app/pricing.py
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Tuple
from .schemas import QuoteItemIn, QuoteItemOut, TotalsOut
# from src.quote_backend.schemas import QuoteItemIn, QuoteItemOut, TotalsOut

Q = Decimal("0.01")


def money(x: Decimal) -> Decimal:
    return x.quantize(Q, rounding=ROUND_HALF_UP)


def compute_lines(items: List[QuoteItemIn], discount_percent: Decimal, currency: str):
    # Alap megközelítés: kedvezmény arányosan a nettó sorokra
    lines_net = []
    for it in items:
        line_net = it.qty * it.unit_price_net
        lines_net.append(line_net)

    total_net_before = sum(lines_net, Decimal("0"))
    discount_factor = (Decimal("100") - discount_percent) / Decimal("100") if total_net_before > 0 else Decimal("1")

    out_items: List[QuoteItemOut] = []
    total_net = Decimal("0")
    total_vat = Decimal("0")

    for it, ln in zip(items, lines_net):
        net = money(ln * discount_factor)
        vat = money(net * Decimal(it.vat_percent) / Decimal("100"))
        gross = money(net + vat)

        out_items.append(QuoteItemOut(
            sku=it.sku,
            name=it.name,
            description=it.description or "",
            qty=it.qty,
            unit=it.unit,
            unit_price_net=money(it.unit_price_net),
            vat_percent=it.vat_percent,
            line_net=net,
            line_vat=vat,
            line_gross=gross
        ))
        total_net += net
        total_vat += vat

    totals = TotalsOut(
        net=money(total_net),
        vat=money(total_vat),
        gross=money(total_net + total_vat),
        currency=currency
    )
    return out_items, totals

