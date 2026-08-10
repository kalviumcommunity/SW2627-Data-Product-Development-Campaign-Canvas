from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

root_dir = str(Path(__file__).resolve().parents[2])
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from src.components.navbar import render_navbar
from src.components.sidebar import render_sidebar
from src.utils.campaigns import (
    add_marketing_dimensions,
    build_campaign_recommendations,
    export_campaign_recommendations_csv,
    fmt_currency,
    load_campaign_data,
)
from src.utils.clerk_auth import require_authentication
from src.utils.load_css import load_css

st.set_page_config(page_title="Optimization — CampaignCanvas", page_icon=":material/tune:", layout="wide")
load_css()
require_authentication()


def main() -> None:
    render_sidebar("optimization")
    render_navbar("Optimization")

    st.markdown(
        """
        <div class="glass-card" style="margin-bottom: 1rem;">
            <div style="font-size: 0.75rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted-foreground);">CampaignCanvas</div>
            <div style="font-family: var(--font-display); font-size: 1.5rem; font-weight: 700;">Optimization</div>
            <div style="font-size: 0.9rem; color: var(--muted-foreground); margin-top: 0.3rem;">
                Convert activation visibility into budget and channel decisions.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    frame, _ = load_campaign_data()
    if frame.empty:
        st.info("No data available for optimization decisions.")
        return

    frame = add_marketing_dimensions(frame)
    recs = build_campaign_recommendations(frame)
    if not recs:
        st.info("No campaign-level recommendations can be generated from the current data.")
        return

    rec_df = pd.DataFrame(recs)
    low = rec_df[rec_df["is_low_activation"]].copy()

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Campaigns Reviewed", len(rec_df))
    with c2:
        st.metric("Low Activation", len(low))
    with c3:
        recovered = float(low["estimated_recovery_or_shift"].sum()) if not low.empty else 0.0
        st.metric("Budget Risk", fmt_currency(recovered))

    with st.container(border=True):
        st.markdown(
            "<div style='font-family: var(--font-display); font-size: 1.05rem; font-weight: 700; color: var(--foreground); margin-bottom: 0.4rem;'>Optimization decisions</div>",
            unsafe_allow_html=True,
        )

        table = rec_df[
            ["campaign_id", "campaign_name", "ad_platform", "spend_usd", "signups", "activations_7d", "activation_rate", "recommended_action", "risk_level"]
        ].copy()
        table["activation_rate"] = table["activation_rate"].map(lambda x: f"{x * 100:.2f}%")
        table["spend_usd"] = table["spend_usd"].map(fmt_currency)
        table = table.rename(
            columns={
                "campaign_id": "Campaign ID",
                "campaign_name": "Campaign",
                "ad_platform": "Platform",
                "spend_usd": "Spend",
                "signups": "Signups",
                "activations_7d": "Activations",
                "activation_rate": "Activation rate",
                "recommended_action": "Decision",
                "risk_level": "Risk",
            }
        )
        st.dataframe(table, use_container_width=True, hide_index=True)

        csv_payload = export_campaign_recommendations_csv(rec_df)
        st.download_button(
            label="Download recommendations CSV",
            data=csv_payload,
            file_name="campaign_recommendations.csv",
            mime="text/csv",
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
