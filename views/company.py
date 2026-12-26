"""My Company: identity, unit economics and assumptions."""
from __future__ import annotations

import streamlit as st

from components.metric_cards import metric_card, metric_row
from components.styles import C, disclaimer, esc, html_block, page_header, section
from engine import assumptions as A
from engine import financial_model as fm


def render(bundle: dict) -> None:
    c, s = bundle["company"], bundle["state"]
    page_header("My Company", c["name"], f"{c['industry']} · Founded {c['created_at'][:10]} · CEO {c['ceo_name']}")
    html_block(f'<div class="cm-card" style="margin-bottom:1rem"><div class="cm-eyebrow">What we do</div>'
               f'<div style="margin-top:.3rem">{esc(c["description"])}</div><div class="cm-eyebrow" style="margin-top:.8rem">'
               f'Strategy</div><div style="margin-top:.3rem">{esc(c["strategy"])}</div></div>')
    section("Operations", "building")
    metric_row([
        metric_card("Employees", str(s.employees), f"Capacity {s.capacity} customers", "flat", C["primary"], "users"),
        metric_card("Team load", f"{s.load:.0%}", "over capacity" if s.load > 1 else "within capacity",
                    "down" if s.load > 1 else "up", C["highlight"], "activity"),
        metric_card("Morale", f"{s.morale:.0f}/100", None, "flat", C["highlight"], "heart"),
        metric_card("Product quality", f"{s.quality:.0f}/100", None, "flat", C["secondary"], "cpu"),
    ])
    st.write("")
    section("Unit economics", "landmark")
    ltv = fm.lifetime_value(s.arpc, s.churn_rate)
    metric_row([
        metric_card("Revenue / customer", fm.money(s.arpc) + "/mo", f"List price {fm.money(A.LIST_PRICE)}", "flat",
                    C["primary"], "target"),
        metric_card("Monthly churn", f"{s.churn_rate:.1%}", "base before market pressure", "flat", C["danger"], "trending-up"),
        metric_card("Customer lifetime value", fm.money(ltv), "revenue/customer ÷ churn", "flat", C["secondary"], "award"),
        metric_card("Base acquisition cost", fm.money(A.BASE_CAC), "before market pressure", "flat", C["highlight"], "megaphone"),
    ])
    if s.pending:
        section("Delayed effects in progress", "zap")
        for p in s.pending:
            st.info(f"{p.label}: churn {p.churn_delta:+.1%}, quality {p.quality_delta:+.0f} (lands in month {p.month})")
    section("Simulation assumptions", "settings")
    rows = "".join(f"<tr><td>{esc(k)}</td><td class='num'>{esc(v)}</td></tr>" for k, v in [
        ("Revenue", "Customers × revenue per customer"), ("Net burn", "Monthly expenses − revenue"),
        ("Runway", "Cash ÷ positive net burn (cash-flow positive if burn ≤ 0)"),
        ("Customers per employee (capacity)", A.CUSTOMERS_PER_EMPLOYEE),
        ("Cost per additional employee", f"{fm.money(A.COST_PER_EMPLOYEE)}/month"),
        ("Marketing efficient spend", f"{fm.money(A.MARKETING_EFFICIENT_SPEND)} (60% efficiency above)"),
        ("Product investment benefit", "Partly delayed by one month"),
        ("Maximum cost cut", f"{A.COST_CUT_MAX_SHARE:.0%} of monthly expenses"),
    ])
    html_block(f'<div class="cm-card"><table class="cm-table"><tbody>{rows}</tbody></table></div>')
    disclaimer()
