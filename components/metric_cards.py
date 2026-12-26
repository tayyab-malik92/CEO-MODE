"""Financial metric cards and before/after comparisons."""
from __future__ import annotations

from typing import Optional

import streamlit as st

from components.styles import C, esc, html_block, icon
from engine import financial_model as fm
from engine.simulation import CompanyState


def metric_card(label: str, value: str, delta: Optional[str] = None, direction: str = "flat",
                accent: str = C["primary"], icon_name: Optional[str] = None) -> str:
    ic = icon(icon_name, 14, C["muted"]) if icon_name else ""
    d = f'<div class="delta {direction}">{esc(delta)}</div>' if delta else '<div class="delta flat">&nbsp;</div>'
    return (f'<div class="cm-metric" style="--accent:{accent}"><div class="lbl">{ic}{esc(label)}</div>'
            f'<div class="val">{esc(value)}</div>{d}</div>')


def metric_row(cards: list[str]) -> None:
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        with col:
            html_block(card)


def _delta(cur: float, prev: Optional[float], money: bool = False, good_up: bool = True, suffix: str = ""):
    if prev is None:
        return None, "flat"
    diff = cur - prev
    if abs(diff) < 1e-9:
        return "no change", "flat"
    txt = (f"{'+' if diff > 0 else '-'}${abs(diff):,.0f}" if money else f"{diff:+,.0f}{suffix}") + " vs last month"
    good = (diff > 0) == good_up
    return txt, "up" if good else "down"


def company_metrics(s: CompanyState, prev: Optional[CompanyState]) -> None:
    p = prev
    burn = s.net_burn
    rw = s.runway
    rw_accent = C["secondary"] if rw is None or rw >= 6 else (C["highlight"] if rw >= 3 else C["danger"])
    row1 = [
        metric_card("Cash balance", fm.money(s.cash), *_delta(s.cash, p.cash if p else None, True), C["secondary"], "landmark"),
        metric_card("Monthly revenue", fm.money(s.revenue), *_delta(s.revenue, p.revenue if p else None, True),
                    C["primary"], "trending-up"),
        metric_card("Monthly expenses", fm.money(s.expenses),
                    *_delta(s.expenses, p.expenses if p else None, True, good_up=False), C["highlight"], "file-text"),
        metric_card("Net burn / month", fm.money(burn) if burn > 0 else f"+{fm.money(-burn)} profit",
                    *_delta(burn, p.net_burn if p else None, True, good_up=False),
                    C["danger"] if burn > 0 else C["secondary"], "activity"),
    ]
    row2 = [
        metric_card("Runway", s.runway_label, f"Status: {s.status}", "flat", rw_accent, "shield"),
        metric_card("Employees", f"{s.employees}", f"Capacity {s.capacity} customers", "flat", C["primary"], "users"),
        metric_card("Customers", f"{s.customers:,}", *_delta(s.customers, p.customers if p else None),
                    C["secondary"], "target"),
        metric_card("Company health", f"{s.health:.0f}/100", *_delta(s.health, p.health if p else None, suffix=" pts"),
                    C["secondary"] if s.health >= 65 else (C["highlight"] if s.health >= 45 else C["danger"]), "heart"),
    ]
    metric_row(row1)
    st.write("")
    metric_row(row2)


def before_after(before: CompanyState, after: CompanyState) -> None:
    rows = [
        ("Cash", before.cash, after.cash, True, True),
        ("Monthly revenue", before.revenue, after.revenue, True, True),
        ("Monthly expenses", before.expenses, after.expenses, True, False),
        ("Customers", before.customers, after.customers, False, True),
        ("Employees", before.employees, after.employees, False, True),
        ("Morale", before.morale, after.morale, False, True),
        ("Product quality", before.quality, after.quality, False, True),
        ("Company health", before.health, after.health, False, True),
    ]
    body = ""
    for label, b, a, money, good_up in rows:
        diff = a - b
        cls = "flat" if abs(diff) < 0.05 else ("up" if (diff > 0) == good_up else "down")
        fmt = (lambda v: fm.money(v)) if money else (lambda v: f"{v:,.0f}")
        dtxt = "—" if cls == "flat" else ((f"{'+' if diff > 0 else '-'}${abs(diff):,.0f}") if money else f"{diff:+,.0f}")
        body += (f"<tr><td>{label}</td><td class='num'>{fmt(b)}</td><td class='num'>{fmt(a)}</td>"
                 f"<td class='num {cls}'>{dtxt}</td></tr>")
    body += (f"<tr><td>Runway</td><td class='num'>{esc(before.runway_label)}</td>"
             f"<td class='num'>{esc(after.runway_label)}</td><td class='num flat'>{esc(after.status)}</td></tr>")
    html_block(f"""<div class="cm-card"><table class="cm-table"><thead><tr><th>Metric</th><th style="text-align:right">Before
      (month {before.month})</th><th style="text-align:right">After (month {after.month})</th><th style="text-align:right">
      Change</th></tr></thead><tbody>{body}</tbody></table></div>""")


def progress_bar(value: float, color: str = C["primary"]) -> str:
    pct = max(0.0, min(1.0, value)) * 100
    return f'<div class="cm-bar"><span style="width:{pct:.0f}%;background:{color}"></span></div>'
