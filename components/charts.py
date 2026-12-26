"""Plotly charts built only from stored simulation_states records."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.styles import C


def _layout(fig: go.Figure, title: str, height: int = 260, money: bool = False) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=C["muted"]), x=0.01, y=0.95),
        height=height, margin=dict(l=8, r=8, t=40, b=8), paper_bgcolor=C["card"], plot_bgcolor=C["card"],
        font=dict(family="Inter, sans-serif", color=C["muted"], size=11), hovermode="x unified",
        legend=dict(orientation="h", y=1.12, x=1, xanchor="right", font=dict(size=11)),
        xaxis=dict(gridcolor=C["border"], zeroline=False, title=None, dtick=1, tickprefix="M"),
        yaxis=dict(gridcolor=C["border"], zeroline=False, title=None, tickprefix="$" if money else "",
                   separatethousands=True),
    )
    return fig


def history_frame(history: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(history)
    if df.empty:
        return df
    return df.drop_duplicates(subset=["month"], keep="last")


def _render(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, key=key, config={"displayModeBar": False}, theme=None)


def cash_chart(df: pd.DataFrame, key: str = "cash") -> None:
    fig = go.Figure(go.Scatter(x=df["month"], y=df["cash"], mode="lines+markers", name="Cash",
                               line=dict(color=C["secondary"], width=2.5), fill="tozeroy",
                               fillcolor="rgba(34,211,166,.10)", marker=dict(size=7)))
    _render(_layout(fig, "Cash balance", money=True), key)


def revenue_expense_chart(df: pd.DataFrame, key: str = "revexp") -> None:
    fig = go.Figure([
        go.Bar(x=df["month"], y=df["revenue"], name="Revenue", marker_color=C["primary"]),
        go.Bar(x=df["month"], y=df["expenses"], name="Expenses", marker_color=C["highlight"], opacity=.85),
    ])
    fig.update_layout(barmode="group", bargap=.35)
    _render(_layout(fig, "Revenue vs expenses (monthly)", money=True), key)


def customers_chart(df: pd.DataFrame, key: str = "cust") -> None:
    fig = go.Figure(go.Scatter(x=df["month"], y=df["customers"], mode="lines+markers", name="Customers",
                               line=dict(color=C["primary"], width=2.5), marker=dict(size=7)))
    _render(_layout(fig, "Customer base"), key)


def health_chart(df: pd.DataFrame, key: str = "health") -> None:
    fig = go.Figure([
        go.Scatter(x=df["month"], y=df["health"], mode="lines+markers", name="Health",
                   line=dict(color=C["secondary"], width=2.5)),
        go.Scatter(x=df["month"], y=df["morale"], mode="lines", name="Morale", line=dict(color=C["highlight"], dash="dot")),
        go.Scatter(x=df["month"], y=df["risk"], mode="lines", name="Risk", line=dict(color=C["danger"], dash="dot")),
    ])
    fig = _layout(fig, "Health, morale & risk")
    fig.update_yaxes(range=[0, 100])
    _render(fig, key)


def radar(scores: dict[str, float], key: str = "radar") -> None:
    labels = list(scores) + [list(scores)[0]]
    vals = list(scores.values()) + [list(scores.values())[0]]
    fig = go.Figure(go.Scatterpolar(r=vals, theta=labels, fill="toself", line=dict(color=C["primary"], width=2),
                                    fillcolor="rgba(139,92,246,.25)", name="CEO"))
    fig.update_layout(
        height=340, margin=dict(l=40, r=40, t=20, b=20), paper_bgcolor=C["card"], showlegend=False,
        font=dict(family="Inter, sans-serif", color=C["muted"], size=11),
        polar=dict(bgcolor=C["card"], radialaxis=dict(range=[0, 100], gridcolor=C["border"], showticklabels=False),
                   angularaxis=dict(gridcolor=C["border"])))
    _render(fig, key)
