import pandas as pd

from src.utils.campaigns import (
    build_campaign_recommendations,
    export_campaign_recommendations_csv,
    fmt_currency,
    fmt_num,
    fmt_pct,
)


def test_formatters_handle_missing_values_safely():
    """Formatting helpers should not crash when the UI passes missing values."""
    assert fmt_currency(None) == "$0.00"
    assert fmt_currency(float("nan")) == "$0.00"
    assert fmt_num(pd.NA) == "0"
    assert fmt_pct(float("nan")) == "0.0%"


def test_build_campaign_recommendations_identifies_low_activation_campaigns():
    """The optimization engine should convert campaign activation data into budget decisions."""
    df = pd.DataFrame(
        [
            {
                "campaign_id": "c_google_brand",
                "campaign_name": "Search - Brand",
                "spend_usd": 1000,
                "clicks": 100,
                "impressions": 1000,
                "signups": 40,
                "activations_7d": 1,
                "ad_platform": "google_ads",
                "date": "2026-01-01",
            },
            {
                "campaign_id": "c_meta_prospect",
                "campaign_name": "Paid Social - Prospecting",
                "spend_usd": 1000,
                "clicks": 100,
                "impressions": 1000,
                "signups": 40,
                "activations_7d": 12,
                "ad_platform": "meta_ads",
                "date": "2026-01-01",
            },
        ]
    )

    recommendations = build_campaign_recommendations(df)

    assert isinstance(recommendations, list)
    assert len(recommendations) >= 2

    low_campaign = next(item for item in recommendations if item["campaign_id"] == "c_google_brand")
    assert low_campaign["activation_rate"] < 0.10
    assert low_campaign["recommended_action"] == "Reduce spend by 25%"
    assert low_campaign["is_low_activation"] is True

    high_campaign = next(item for item in recommendations if item["campaign_id"] == "c_meta_prospect")
    assert high_campaign["activation_rate"] >= 0.10
    assert high_campaign["recommended_action"] == "Scale budget"
    assert high_campaign["is_low_activation"] is False


def test_export_campaign_recommendations_csv_returns_downloadable_bytes():
    """Recommendations should be serializable to a CSV artifact for leadership export."""
    frame = pd.DataFrame(
        [
            {
                "campaign_id": "c_google_brand",
                "campaign_name": "Search - Brand",
                "spend_usd": 1000,
                "signups": 40,
                "activations_7d": 1,
                "ad_platform": "google_ads",
                "date": "2026-01-01",
            }
        ]
    )

    recommendations = build_campaign_recommendations(frame)
    csv_bytes = export_campaign_recommendations_csv(recommendations)

    assert isinstance(csv_bytes, bytes)
    assert csv_bytes.startswith(b"campaign_id")
    assert b"recommended_action" in csv_bytes
    assert b"Reduce spend by 25%" in csv_bytes
