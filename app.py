from pathlib import Path

import pandas as pd
import streamlit as st

CSV_PATH = Path(__file__).parent / "coffee_shop_reviews.csv"

RATING_COLS = ["overall_rating", "coffee_quality", "service_quality", "atmosphere", "value_score"]
SCORE_WEIGHTS = {"overall_rating": 0.4, "coffee_quality": 0.3, "service_quality": 0.15, "atmosphere": 0.15}

st.set_page_config(
    page_title="Greenfield Assignment - Coffeshop dashboard",
    page_icon="☕",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(circle at 12% 18%, rgba(111,78,55,0.10) 0, rgba(111,78,55,0) 35%),
            radial-gradient(circle at 88% 82%, rgba(111,78,55,0.08) 0, rgba(111,78,55,0) 40%),
            #FAF3E7;
    }
    h1, h2, h3 { color: #4B2E2A; letter-spacing: 0.3px; }
    .coffee-banner {
        background: linear-gradient(135deg, #4B2E2A 0%, #6F4E37 55%, #A1745A 100%);
        color: #FBE9D0;
        padding: 22px 28px;
        border-radius: 14px;
        margin-bottom: 18px;
        box-shadow: 0 4px 14px rgba(75,46,42,0.18);
    }
    .coffee-banner h1 { color: #FBE9D0 !important; margin: 0; font-size: 1.9rem; }
    .coffee-banner p { color: #F0DCC0; margin: 6px 0 0 0; font-size: 0.95rem; }
    div[data-testid="stMetric"] {
        background-color: #FFF6E8;
        border: 1px solid #E0CBA8;
        border-radius: 10px;
        padding: 12px 14px;
    }
    section[data-testid="stSidebar"] {
        background-color: #EDDCC2;
        border-right: 1px solid #C9B79A;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; }
    .stTabs [data-baseweb="tab"] {
        background-color: #EFE0CA;
        border-radius: 8px 8px 0 0;
        padding: 8px 16px;
        color: #4B2E2A;
    }
    .stTabs [aria-selected="true"] {
        background-color: #6F4E37 !important;
        color: #FBE9D0 !important;
    }
    </style>
    <div class="coffee-banner">
        <h1>Greenfield Assignment - Coffeshop dashboard</h1>
        <p>Brewed insights across every shop in the dataset.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)


def suggest(row: pd.Series, ranks: dict[str, pd.Series]) -> str:
    """Return a short, opinionated recommendation for a shop based on its metric profile."""
    notes: list[str] = []
    score = row["score"]
    if score >= 4.4:
        headline = "Top pick"
    elif score >= 4.2:
        headline = "Solid choice"
    elif score >= 4.0:
        headline = "Decent option"
    else:
        headline = "Skip unless nearby"
    strengths = []
    weaknesses = []
    for label, col in [("coffee", "coffee_quality"), ("service", "service_quality"),
                       ("atmosphere", "atmosphere"), ("value", "value_score")]:
        if row[col] >= 4.3:
            strengths.append(label)
        elif row[col] < 3.5:
            weaknesses.append(label)
    if strengths:
        notes.append("strong " + ", ".join(strengths))
    if weaknesses:
        notes.append("weak " + ", ".join(weaknesses))
    if row["wait_time_minutes"] >= 10:
        notes.append(f"long waits (~{row['wait_time_minutes']:.0f} min)")
    elif row["wait_time_minutes"] <= 5:
        notes.append("quick service")
    if row["avg_price"] <= ranks["price_p25"]:
        notes.append("budget-friendly")
    elif row["avg_price"] >= ranks["price_p75"]:
        notes.append("pricier than most")
    detail = "; ".join(notes) if notes else "balanced across all metrics"
    return f"{headline} - {detail}."


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    summary = df.groupby("shop_name").agg(
        reviews=("review_id", "count"),
        overall_rating=("overall_rating", "mean"),
        coffee_quality=("coffee_quality", "mean"),
        service_quality=("service_quality", "mean"),
        atmosphere=("atmosphere", "mean"),
        value_score=("value_score", "mean"),
        avg_price=("avg_price", "mean"),
        wait_time_minutes=("wait_time_minutes", "mean"),
    ).reset_index()
    summary["score"] = sum(summary[col] * weight for col, weight in SCORE_WEIGHTS.items()).round(2)
    for col in RATING_COLS + ["avg_price", "wait_time_minutes"]:
        summary[col] = summary[col].round(2)
    ranks = {
        "price_p25": summary["avg_price"].quantile(0.25),
        "price_p75": summary["avg_price"].quantile(0.75),
    }
    summary["suggestion"] = summary.apply(lambda r: suggest(r, ranks), axis=1)
    return summary.sort_values("score", ascending=False).reset_index(drop=True)


base_df = load_data()

if "extra_reviews" not in st.session_state:
    st.session_state.extra_reviews = pd.DataFrame(columns=base_df.columns)

combined = pd.concat([base_df, st.session_state.extra_reviews], ignore_index=True)
shops = aggregate(combined)

st.sidebar.header("Filters")
min_rating = st.sidebar.slider("Minimum overall rating", 0.0, 5.0, 0.0, 0.1)
filtered = shops[shops["overall_rating"] >= min_rating].reset_index(drop=True)
st.sidebar.caption(f"Showing **{len(filtered)}** of {len(shops)} shops")
st.sidebar.markdown(
    "**Score formula**\n\n"
    "`0.40 × overall + 0.30 × coffee + 0.15 × service + 0.15 × atmosphere`"
)

tab_overview, tab_details, tab_compare, tab_add = st.tabs(
    ["Overview", "Details", "Compare", "Add Review"]
)

with tab_overview:
    st.subheader("All shops, ranked by score")
    if filtered.empty:
        st.info("No shops match the current filter. Lower the minimum rating in the sidebar.")
    else:
        top3 = filtered.head(3)
        cols = st.columns(len(top3))
        for col, (_, row) in zip(cols, top3.iterrows()):
            col.metric(
                label=row["shop_name"],
                value=f"{row['score']:.2f}",
                delta=f"{int(row['reviews'])} reviews",
            )
        display_cols = [
            "shop_name", "score", "overall_rating", "coffee_quality",
            "service_quality", "atmosphere", "value_score",
            "avg_price", "wait_time_minutes", "reviews", "suggestion",
        ]
        st.dataframe(
            filtered[display_cols],
            use_container_width=True,
            hide_index=True,
            column_config={
                "score": st.column_config.NumberColumn("Score (/5)", format="%.2f"),
                "suggestion": st.column_config.TextColumn("Recommendation", width="large"),
            },
        )

with tab_details:
    st.subheader("Shop details")
    if filtered.empty:
        st.info("No shops match the current filter.")
    else:
        shop_name = st.selectbox("Pick a shop", filtered["shop_name"].tolist())
        row = filtered[filtered["shop_name"] == shop_name].iloc[0]
        shop_reviews = combined[combined["shop_name"] == shop_name]

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Score", f"{row['score']:.2f}")
        m2.metric("Overall", f"{row['overall_rating']:.2f}")
        m3.metric("Coffee", f"{row['coffee_quality']:.2f}")
        m4.metric("Service", f"{row['service_quality']:.2f}")
        m5.metric("Atmosphere", f"{row['atmosphere']:.2f}")

        m6, m7, m8, m9 = st.columns(4)
        m6.metric("Value", f"{row['value_score']:.2f}")
        m7.metric("Avg price", f"${row['avg_price']:.2f}")
        m8.metric("Avg wait", f"{row['wait_time_minutes']:.1f} min")
        m9.metric("Reviews", int(row["reviews"]))

        first = shop_reviews.iloc[0] if not shop_reviews.empty else None
        if first is not None:
            address = first.get("address", "")
            neighborhood = first.get("neighborhood", "")
            city = first.get("city", "")
            st.caption(f"{address} - {neighborhood}, {city}")

        st.info(f"**Recommendation:** {row['suggestion']}")

        st.markdown("**Recent reviews**")
        recent = shop_reviews.dropna(subset=["review_text"]).sort_values(
            "review_date", ascending=False
        ).head(5)
        if recent.empty:
            st.write("No review text available.")
        else:
            for _, r in recent.iterrows():
                st.markdown(
                    f"- *{r['review_date']}* - rating **{r['overall_rating']}** - {r['review_text']}"
                )

with tab_compare:
    st.subheader("Compare shops")
    if filtered.empty:
        st.info("No shops match the current filter.")
    else:
        default = filtered["shop_name"].head(min(3, len(filtered))).tolist()
        picked = st.multiselect(
            "Pick shops to compare",
            filtered["shop_name"].tolist(),
            default=default,
        )
        if not picked:
            st.info("Select at least one shop above.")
        elif len(picked) < 2:
            st.info("Pick at least two shops to highlight the better values side by side.")
        else:
            comp_metrics = [
                ("Score (/5)", "score", "max", "{:.2f}"),
                ("Overall rating", "overall_rating", "max", "{:.2f}"),
                ("Coffee quality", "coffee_quality", "max", "{:.2f}"),
                ("Service quality", "service_quality", "max", "{:.2f}"),
                ("Atmosphere", "atmosphere", "max", "{:.2f}"),
                ("Value score", "value_score", "max", "{:.2f}"),
                ("Avg price", "avg_price", "min", "${:.2f}"),
                ("Wait time", "wait_time_minutes", "min", "{:.1f} min"),
                ("Reviews", "reviews", "max", "{:.0f}"),
            ]
            sub = filtered[filtered["shop_name"].isin(picked)].set_index("shop_name")
            sub = sub.loc[picked]  # preserve user's selection order

            comp = pd.DataFrame(
                {label: sub[col] for label, col, _, _ in comp_metrics}
            ).T
            comp.index.name = "Metric"
            comp.columns.name = None

            directions = {label: direction for label, _, direction, _ in comp_metrics}
            formats = {label: fmt for label, _, _, fmt in comp_metrics}

            def highlight_winner(row: pd.Series) -> list[str]:
                direction = directions[row.name]
                winner_val = row.max() if direction == "max" else row.min()
                return [
                    "background-color: #D4A574; color: #3E2723; font-weight: 700"
                    if v == winner_val else ""
                    for v in row
                ]

            wins: dict[str, int] = {name: 0 for name in picked}
            for label, col, direction, _ in comp_metrics:
                vals = sub[col]
                target = vals.max() if direction == "max" else vals.min()
                for name, v in vals.items():
                    if v == target:
                        wins[name] += 1

            cards = st.columns(len(picked))
            top = max(wins.values())
            for col_box, name in zip(cards, picked):
                col_box.metric(
                    label=name,
                    value=f"{wins[name]} / {len(comp_metrics)}",
                    delta="Best in class" if wins[name] == top else None,
                    help="Number of metrics this shop wins (ties counted for both).",
                )

            styled = (
                comp.style
                .apply(highlight_winner, axis=1)
                .format(lambda v, fmt=None: v, na_rep="-")
            )
            for label, _, _, fmt in comp_metrics:
                styled = styled.format(fmt.format, subset=pd.IndexSlice[[label], :])
            st.dataframe(styled, use_container_width=True)
            st.caption(
                "Caramel-highlighted cells mark the better value in each row. "
                "Higher is better for ratings/score; lower is better for price and wait time."
            )

with tab_add:
    st.subheader("Add a new review")
    st.caption(
        "Pick an existing shop or add a brand-new one. New reviews live in this session "
        "(they update the dashboard but are not written back to the CSV)."
    )
    existing = sorted(combined["shop_name"].dropna().unique().tolist())
    with st.form("add_review_form", clear_on_submit=True):
        col_a, col_b = st.columns(2)
        with col_a:
            mode = st.radio("Shop", ["Existing shop", "New shop"], horizontal=True)
            if mode == "Existing shop":
                shop_input = st.selectbox("Existing shop", existing)
                new_address = ""
                new_city = ""
                new_neighborhood = ""
            else:
                shop_input = st.text_input("New shop name", placeholder="e.g. Test Cafe")
                new_address = st.text_input("Address", "")
                new_city = st.text_input("City", "")
                new_neighborhood = st.text_input("Neighborhood", "")
        with col_b:
            overall = st.slider("Overall rating", 1.0, 5.0, 4.0, 0.1)
            coffee = st.slider("Coffee quality", 1.0, 5.0, 4.0, 0.1)
            service = st.slider("Service quality", 1.0, 5.0, 4.0, 0.1)
            atmosphere = st.slider("Atmosphere", 1.0, 5.0, 4.0, 0.1)
            value = st.slider("Value score", 1.0, 5.0, 3.0, 0.1)
        review_text = st.text_area("Review text (optional)", "")
        submitted = st.form_submit_button("Add review")

    if submitted:
        if not shop_input or not str(shop_input).strip():
            st.error("Please provide a shop name.")
        else:
            existing_row = combined[combined["shop_name"] == shop_input].head(1)
            if not existing_row.empty:
                template = existing_row.iloc[0].to_dict()
            else:
                template = {col: None for col in base_df.columns}
                template["address"] = new_address
                template["city"] = new_city
                template["neighborhood"] = new_neighborhood
            next_id = int(pd.to_numeric(combined["review_id"], errors="coerce").max() or 0) + 1
            template.update({
                "review_id": next_id,
                "shop_name": shop_input,
                "review_date": pd.Timestamp.today().strftime("%Y-%m-%d"),
                "reviewer_id": "USER",
                "overall_rating": overall,
                "coffee_quality": coffee,
                "service_quality": service,
                "atmosphere": atmosphere,
                "value_score": value,
                "review_text": review_text or "",
            })
            new_row = pd.DataFrame([template], columns=base_df.columns)
            st.session_state.extra_reviews = pd.concat(
                [st.session_state.extra_reviews, new_row], ignore_index=True
            )
            st.success(f"Added review for {shop_input}.")
            st.rerun()

    if not st.session_state.extra_reviews.empty:
        st.markdown("**Reviews added this session**")
        st.dataframe(
            st.session_state.extra_reviews[
                ["shop_name", "review_date", "overall_rating",
                 "coffee_quality", "service_quality", "atmosphere", "value_score"]
            ],
            use_container_width=True,
            hide_index=True,
        )
