import streamlit as st
import pandas as pd


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="SmartFreight AI",
    page_icon="🚚",
    layout="wide"
)


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

shipments = pd.read_csv("data/shipments.csv")
carriers = pd.read_csv("data/carrier_rates.csv")


# --------------------------------------------------
# 3. TITLE
# --------------------------------------------------

st.title("🚚 SmartFreight AI")
st.write("Intelligent Carrier Recommendation System")


# --------------------------------------------------
# 4. DISPLAY DATA
# --------------------------------------------------

with st.expander("View Shipment Dataset"):
    st.dataframe(shipments, use_container_width=True)

with st.expander("View Carrier Dataset"):
    st.dataframe(carriers, use_container_width=True)


# --------------------------------------------------
# 5. SELECT SHIPMENT
# --------------------------------------------------

shipment_id = st.selectbox(
    "Select a Shipment",
    shipments["shipment_id"].tolist()
)


# Get selected shipment
selected_shipment = shipments[
    shipments["shipment_id"] == shipment_id
].iloc[0]


# --------------------------------------------------
# 6. EXTRACT SHIPMENT DETAILS
# --------------------------------------------------

origin = str(selected_shipment["origin"])
destination = str(selected_shipment["destination"])
weight = float(selected_shipment["weight_kg"])
required_days = float(
    selected_shipment["required_delivery_days"]
)

default_carrier = str(
    selected_shipment["default_carrier"]
)


# --------------------------------------------------
# 7. DISPLAY SELECTED SHIPMENT
# --------------------------------------------------

st.subheader("📦 Selected Shipment")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Shipment", shipment_id)

with col2:
    st.metric("Route", f"{origin} → {destination}")

with col3:
    st.metric("Weight", f"{weight:.0f} kg")

with col4:
    st.metric("Required Delivery", f"{required_days:g} days")


# --------------------------------------------------
# 8. FIND CARRIERS FOR SAME ROUTE
# --------------------------------------------------

matching_carriers = carriers[
    (carriers["origin"] == origin) &
    (carriers["destination"] == destination)
].copy()


st.subheader("🚚 Available Carriers")

if matching_carriers.empty:

    st.error(
        "No carriers are available for this route."
    )

    st.stop()

else:

    st.dataframe(
        matching_carriers,
        use_container_width=True
    )


# --------------------------------------------------
# 9. HARD RULE 1 — DELIVERY TIME
# --------------------------------------------------

eligible_carriers = matching_carriers[
    matching_carriers["transit_days"] <= required_days
].copy()


# --------------------------------------------------
# 10. HARD RULE 2 — CAPACITY
# --------------------------------------------------

eligible_carriers = eligible_carriers[
    eligible_carriers["max_weight_kg"] >= weight
].copy()


# --------------------------------------------------
# 11. CHECK IF ANY CARRIER IS ELIGIBLE
# --------------------------------------------------

if eligible_carriers.empty:

    st.warning(
        "⚠️ No carrier satisfies the delivery-time "
        "and capacity requirements."
    )

    st.stop()


# --------------------------------------------------
# 12. CALCULATE FREIGHT COST
# --------------------------------------------------

eligible_carriers["freight_cost"] = (
    eligible_carriers["cost_per_kg"] * weight
)


# --------------------------------------------------
# 13. COST SCORE
# Lower cost = Better score
# --------------------------------------------------

min_cost = eligible_carriers["cost_per_kg"].min()
max_cost = eligible_carriers["cost_per_kg"].max()

if max_cost == min_cost:

    eligible_carriers["cost_score"] = 100

else:

    eligible_carriers["cost_score"] = (
        (max_cost - eligible_carriers["cost_per_kg"])
        / (max_cost - min_cost)
    ) * 100


# --------------------------------------------------
# 14. TRANSIT SCORE
# Lower transit time = Better score
# --------------------------------------------------

min_transit = eligible_carriers["transit_days"].min()
max_transit = eligible_carriers["transit_days"].max()

if max_transit == min_transit:

    eligible_carriers["transit_score"] = 100

else:

    eligible_carriers["transit_score"] = (
        (max_transit - eligible_carriers["transit_days"])
        / (max_transit - min_transit)
    ) * 100


# --------------------------------------------------
# 15. RELIABILITY SCORE
# Higher reliability = Better score
# --------------------------------------------------

eligible_carriers["reliability_score"] = (
    eligible_carriers["reliability_percent"]
)


# --------------------------------------------------
# 16. FINAL DECISION SCORE
# --------------------------------------------------

eligible_carriers["final_score"] = (

    0.40 * eligible_carriers["cost_score"]

    + 0.30 * eligible_carriers["transit_score"]

    + 0.30 * eligible_carriers["reliability_score"]
)


# --------------------------------------------------
# 17. SORT CARRIERS
# --------------------------------------------------

eligible_carriers = eligible_carriers.sort_values(
    "final_score",
    ascending=False
).reset_index(drop=True)


# --------------------------------------------------
# 18. DISPLAY ELIGIBLE CARRIERS
# --------------------------------------------------

st.subheader("📊 Carrier Ranking")

display_columns = [
    "carrier",
    "cost_per_kg",
    "freight_cost",
    "transit_days",
    "reliability_percent",
    "cost_score",
    "transit_score",
    "reliability_score",
    "final_score"
]

st.dataframe(
    eligible_carriers[display_columns].round(2),
    use_container_width=True
)


# --------------------------------------------------
# 19. GET BEST CARRIER
# --------------------------------------------------

best_carrier = eligible_carriers.iloc[0]

recommended_carrier = best_carrier["carrier"]

recommended_cost = best_carrier["freight_cost"]

recommended_transit = best_carrier["transit_days"]

recommended_reliability = (
    best_carrier["reliability_percent"]
)

final_score = best_carrier["final_score"]


# --------------------------------------------------
# 20. FIND DEFAULT CARRIER
# --------------------------------------------------

default_data = carriers[
    (carriers["carrier"] == default_carrier) &
    (carriers["origin"] == origin) &
    (carriers["destination"] == destination)
]


if default_data.empty:

    default_cost = 0

else:

    default_cost_per_kg = (
        default_data.iloc[0]["cost_per_kg"]
    )

    default_cost = default_cost_per_kg * weight


# --------------------------------------------------
# 21. CALCULATE SAVINGS
# --------------------------------------------------

savings = default_cost - recommended_cost


if default_cost > 0:

    savings_percent = (
        savings / default_cost
    ) * 100

else:

    savings_percent = 0


# --------------------------------------------------
# 22. RECOMMENDATION
# --------------------------------------------------

st.subheader("🏆 AI Recommendation")

st.success(
    f"Recommended Carrier: {recommended_carrier}"
)


# --------------------------------------------------
# 23. RECOMMENDATION DETAILS
# --------------------------------------------------

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Freight Cost",
        f"₹{recommended_cost:,.2f}"
    )

with col2:

    st.metric(
        "Transit Time",
        f"{recommended_transit:g} days"
    )

with col3:

    st.metric(
        "Reliability",
        f"{recommended_reliability:.1f}%"
    )

with col4:

    st.metric(
        "Decision Score",
        f"{final_score:.2f}"
    )


# --------------------------------------------------
# 24. SAVINGS
# --------------------------------------------------

st.subheader("💰 Business Impact")

if savings > 0:

    st.metric(
        "Potential Savings",
        f"₹{savings:,.2f}",
        f"{savings_percent:.1f}%"
    )

elif savings < 0:

    st.warning(
        f"The recommended carrier costs "
        f"₹{abs(savings):,.2f} more than the "
        f"default carrier, but provides a better "
        f"overall service score."
    )

else:

    st.info(
        "The recommended carrier has the same "
        "cost as the default carrier."
    )


# --------------------------------------------------
# 25. DECISION EXPLANATION
# --------------------------------------------------

st.subheader("💡 Why was this carrier selected?")

st.write(
    f"""
**{recommended_carrier}** was selected because it satisfies
the required delivery time and shipment capacity constraints.

The carrier achieved a final decision score of
**{final_score:.2f}/100**, based on:

- **Cost:** 40%
- **Transit time:** 30%
- **Reliability:** 30%

The recommended freight cost is
**₹{recommended_cost:,.2f}** for this shipment,
with an expected transit time of
**{recommended_transit:g} days** and reliability of
**{recommended_reliability:.1f}%**.
"""
)