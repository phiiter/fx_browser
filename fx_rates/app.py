"""Single-page Streamlit interface for ECB daily FX rates."""

import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

from fx_rates import CURRENCIES
from fx_rates.database import DEFAULT_DATABASE, initialize_database
from fx_rates.sync import sync_rates

CURRENCY_OPTIONS = ("EUR", *CURRENCIES)


def load_rate_history() -> pd.DataFrame:
    with sqlite3.connect(DEFAULT_DATABASE) as connection:
        return pd.read_sql_query(
            """
            SELECT rate_date, quote_currency, rate
            FROM fact_daily_fx_rate
            ORDER BY rate_date
            """,
            connection,
            parse_dates=["rate_date"],
        )


def build_pair_history(
    rates: pd.DataFrame, base_currency: str, quote_currency: str
) -> pd.DataFrame:
    wide_rates = rates.pivot(index="rate_date", columns="quote_currency", values="rate")
    wide_rates["EUR"] = 1.0
    pair_rates = wide_rates[quote_currency] / wide_rates[base_currency]
    return pair_rates.dropna().rename("rate").reset_index()


st.set_page_config(page_title="FX Rates", page_icon="💱", layout="wide")
initialize_database(DEFAULT_DATABASE)

st.title("💱 FX Rates")
st.caption("Daily ECB reference rates. Non-EUR pairs are calculated via EUR.")

# Sync rates on app load
with st.spinner("Syncing rates from the ECB..."):  # shows a spinner while syncing rates
    sync_rates(DEFAULT_DATABASE)

rates = load_rate_history()

available_dates = rates["rate_date"].dt.date
first_date = available_dates.min()
last_date = available_dates.max()

selection_columns = st.columns(3)
base_currency = selection_columns[0].selectbox(
    "Base currency",
    CURRENCY_OPTIONS,
    index=0,
)
quote_options = tuple(
    currency for currency in CURRENCY_OPTIONS if currency != base_currency
)
default_quote = "NOK" if "NOK" in quote_options else quote_options[0]
quote_currency = selection_columns[1].selectbox(
    "Quote currency",
    quote_options,
    index=quote_options.index(default_quote),
)
selected_date = selection_columns[2].date_input(
    "Rate date",
    value=min(date.today(), last_date),
    min_value=first_date,
    max_value=date.today(),
)

pair_history = build_pair_history(rates, base_currency, quote_currency)
eligible_rates = pair_history[pair_history["rate_date"].dt.date <= selected_date]

st.subheader(f"{base_currency} → {quote_currency}")
if eligible_rates.empty:
    st.warning(
        f"No {base_currency}/{quote_currency} rate is available by {selected_date}."
    )
else:
    effective_rate = float(eligible_rates.iloc[-1]["rate"])
    effective_date = eligible_rates.iloc[-1]["rate_date"].date()
    rate_column, date_column = st.columns(2)
    rate_column.metric(
        f"1 {base_currency} in {quote_currency}",
        f"{effective_rate:.6f}",
    )
    date_column.caption(f"Rate as of {effective_date:%B %d, %Y}")
    if effective_date != selected_date:
        st.caption(
            f"No observation for {selected_date}; showing the latest prior rate."
        )

    st.subheader("Convert")
    direction = st.radio(
        "Convert from",
        (base_currency, quote_currency),
        horizontal=True,
    )
    target_currency = quote_currency if direction == base_currency else base_currency
    with st.form("currency_converter"):
        amount = st.number_input(
            f"Amount in {direction}",
            min_value=0.0,
            value=1.0,
            step=1.0,
            format="%.6f",
        )
        submitted = st.form_submit_button("Convert")

    if submitted:
        converted_amount = (
            amount * effective_rate
            if direction == base_currency
            else amount / effective_rate
        )
        st.session_state["converted_context"] = (
            target_currency,
            direction,
            effective_date,
            effective_rate,
        )
        st.session_state["converted_result_display"] = converted_amount

    conversion_context = (
        target_currency,
        direction,
        effective_date,
        effective_rate,
    )
    if st.session_state.get("converted_context") != conversion_context:
        st.session_state["converted_result_display"] = 0.0

    st.number_input(
        f"Amount in {target_currency}",
        disabled=True,
        format="%.6f",
        key="converted_result_display",
    )

st.subheader("Historical rate")
chart_data = pair_history.rename(columns={"rate_date": "Date"})
st.line_chart(
    chart_data,
    x="Date",
    y="rate",
    x_label="Date",
    y_label=f"{quote_currency} per {base_currency}",
)

# # Uncomment this if you want to show sync rates button in the app
# # it might not be necessary since rates are syncing automatically on app load
# if st.button("Sync rates", type="primary"):
#     try:
#         with st.spinner("Syncing rates from the ECB..."):
#             start_date, observations, written = sync_rates(DEFAULT_DATABASE)
#         st.success(
#             f"Loaded {written} observations from {start_date} through "
#             f"{max(item.rate_date for item in observations)}."
#         )
#     except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
#         st.error(f"Could not sync rates: {error}")
