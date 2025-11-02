import streamlit as st
import pandas as pd
import plotly.express as px
from database import load_data

# Page configuration
st.set_page_config(
    page_title="Metropeak Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

st.markdown('<p class="main-header">Metropeak Housing Dashboard</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Comprehensive Real Estate Data Analytics</p>', unsafe_allow_html=True)

REQUIRED_COLUMNS = [
    "listing_price", "bedrooms", "bathrooms", "house_size_sqft", "lot_size_acres",
    "property_status", "street_address", "city_name", "state_code", "postal_code", "broker_name"
]

@st.cache_data
def get_data():
    df = load_data(source="database", table_name="metropeak_real_estate")
    if df is None:
        st.error("Failed to load data from database!")
        st.stop()

    # Coerce numeric columns
    num_cols = ["listing_price", "bedrooms", "bathrooms", "house_size_sqft", "lot_size_acres"]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    
    cat_cols = [
        "broker_name", "property_status", "street_address",
        "city_name", "state_code", "postal_code"
    ]
    for col in cat_cols:
        if col in df.columns:
            # normalize to string dtype; preserve NA
            df[col] = df[col].astype("string")


    for col in ["broker_name", "postal_code"]:
        if col in df.columns:
            df[col] = df[col].str.replace(r"\.0$", "", regex=True)


    for col in ["bedrooms", "bathrooms"]:
        if col in df.columns:
            df[col] = df[col].round().astype("Int64")

    return df


data = get_data()
st.sidebar.header("Filter Options")

def safe_min_max(series: pd.Series, default_min=0, default_max=0):
    s = series.dropna()
    if s.empty:
        return default_min, default_max
    return int(s.min()), int(s.max())

# Price range
min_val, max_val = safe_min_max(data["listing_price"], 0, 0)
min_price, max_price = st.sidebar.slider(
    "Select Price Range ($)",
    min_val, max_val, (min_val, max_val),
    format="$%d"
)

# Bedrooms
bed_options = sorted(data["bedrooms"].dropna().unique().tolist())
selected_beds = st.sidebar.multiselect(
    "Select Number of Bedrooms",
    options=bed_options,
    default=bed_options if bed_options else []
)

# Bathrooms
bath_options = sorted(data["bathrooms"].dropna().unique().tolist())
selected_baths = st.sidebar.multiselect(
    "Select Number of Bathrooms",
    options=bath_options,
    default=bath_options if bath_options else []
)

# States
state_options = sorted([str(x) for x in data["state_code"].dropna().unique().tolist()])
selected_states = st.sidebar.multiselect(
    "Select State(s)",
    options=state_options,
    default=(state_options[:5] if len(state_options) > 5 else state_options)
)

# Status
status_options = sorted([str(x) for x in data["property_status"].dropna().unique().tolist()])
selected_status = st.sidebar.multiselect(
    "Select Status",
    options=status_options,
    default=status_options
)

# Apply filters (guard against empty selections: if empty, allow all)
beds_filter = data["bedrooms"].isin(selected_beds) if selected_beds else True
baths_filter = data["bathrooms"].isin(selected_baths) if selected_baths else True
states_filter = data["state_code"].isin(selected_states) if selected_states else True
status_filter = data["property_status"].isin(selected_status) if selected_status else True

filtered_data = data[
    (data["listing_price"] >= min_price) &
    (data["listing_price"] <= max_price) &
    beds_filter & baths_filter & states_filter & status_filter
].copy()


# Key Metrics
st.header("Key Metrics")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("Total Properties", f"{len(filtered_data):,}")

with col2:
    st.metric("Average Price", f"${filtered_data['listing_price'].mean():,.0f}" if not filtered_data.empty else "$0")

with col3:
    st.metric("Median Price", f"${filtered_data['listing_price'].median():,.0f}" if not filtered_data.empty else "$0")

with col4:
    st.metric("Avg House Size", f"{filtered_data['house_size_sqft'].mean():,.0f} sqft" if not filtered_data.empty else "0 sqft")

with col5:
    st.metric("Avg Lot Size", f"{filtered_data['lot_size_acres'].mean():.2f} acres" if not filtered_data.empty else "0.00 acres")

st.markdown("---")


# Charts (Row 1)
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Properties by State")
    state_counts = filtered_data["state_code"].value_counts().reset_index()
    state_counts.columns = ["State", "Count"]
    fig1 = px.bar(
        state_counts.head(10),
        x="State",
        y="Count",
        color="Count",
        color_continuous_scale="Blues",
        labels={"Count": "Number of Properties"},
        title="Top 10 States by Property Count"
    )
    fig1.update_layout(showlegend=False)
    st.plotly_chart(fig1, use_container_width=True)

with col_right:
    st.subheader("Average Price by State")
    avg_price_state = (
        filtered_data.groupby("state_code")["listing_price"]
        .mean()
        .reset_index()
        .sort_values("listing_price", ascending=False)
    )
    avg_price_state.columns = ["State", "Average Price"]
    fig2 = px.bar(
        avg_price_state.head(10),
        x="State",
        y="Average Price",
        color="Average Price",
        color_continuous_scale="Greens",
        labels={"Average Price": "Average Price ($)"},
        title="Top 10 States by Average Price"
    )
    fig2.update_layout(showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)


# Charts (Row 2)
col_left2, col_right2 = st.columns(2)

with col_left2:
    st.subheader("Property Status Distribution")
    status_counts = filtered_data["property_status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    fig3 = px.pie(
        status_counts,
        values="Count",
        names="Status",
        title="Distribution by Property Status",
        hole=0.4
    )
    st.plotly_chart(fig3, use_container_width=True)

with col_right2:
    st.subheader("Price Distribution")
    fig4 = px.histogram(
        filtered_data,
        x="listing_price",
        nbins=50,
        title="Price Distribution",
        labels={"listing_price": "Price ($)", "count": "Frequency"},
        color_discrete_sequence=["#636EFA"]
    )
    fig4.update_layout(showlegend=False)
    st.plotly_chart(fig4, use_container_width=True)


# Charts (Row 3)
col_left3, col_right3 = st.columns(2)

with col_left3:
    st.subheader("Price by Bedrooms")
    bed_price = (
        filtered_data.groupby("bedrooms")["listing_price"]
        .mean()
        .reset_index()
        .sort_values("bedrooms")
    )
    bed_price.columns = ["Bedrooms", "Average Price"]
    fig5 = px.line(
        bed_price,
        x="Bedrooms",
        y="Average Price",
        markers=True,
        title="Average Price by Number of Bedrooms",
        labels={"Average Price": "Average Price ($)"}
    )
    st.plotly_chart(fig5, use_container_width=True)

with col_right3:
    st.subheader("Price by Bathrooms")
    bath_price = (
        filtered_data.groupby("bathrooms")["listing_price"]
        .mean()
        .reset_index()
        .sort_values("bathrooms")
    )
    bath_price.columns = ["Bathrooms", "Average Price"]
    fig6 = px.line(
        bath_price,
        x="Bathrooms",
        y="Average Price",
        markers=True,
        title="Average Price by Number of Bathrooms",
        labels={"Average Price": "Average Price ($)"},
        color_discrete_sequence=["#EF553B"]
    )
    st.plotly_chart(fig6, use_container_width=True)


# Price per Square Foot
st.subheader("Price per Square Foot Analysis")

den = filtered_data["house_size_sqft"].replace({0: pd.NA})
filtered_data["price_per_sqft"] = filtered_data["listing_price"] / den
avg_price_per_sqft_state = (
    filtered_data.groupby("state_code")["price_per_sqft"]
    .mean()
    .reset_index()
    .sort_values("price_per_sqft", ascending=False)
)
avg_price_per_sqft_state.columns = ["State", "Price per SqFt"]

fig7 = px.bar(
    avg_price_per_sqft_state.head(15),
    x="State",
    y="Price per SqFt",
    color="Price per SqFt",
    color_continuous_scale="Reds",
    title="Top 15 States by Price per Square Foot",
    labels={"Price per SqFt": "Price per Square Foot ($)"}
)
fig7.update_layout(showlegend=False)
st.plotly_chart(fig7, use_container_width=True)


# Top Brokers
st.subheader("Top Real Estate Brokers")
broker_stats = (
    filtered_data.groupby("broker_name")
    .agg({"listing_price": ["count", "mean", "sum"]})
    .reset_index()
)
broker_stats.columns = ["Broker", "Properties Listed", "Average Price", "Total Value"]
broker_stats = broker_stats.sort_values("Properties Listed", ascending=False).head(10)

col_broker1, col_broker2 = st.columns(2)

with col_broker1:
    fig8 = px.bar(
        broker_stats,
        x="Broker",
        y="Properties Listed",
        title="Top 10 Brokers by Properties Listed",
        color="Properties Listed",
        color_continuous_scale="Purples"
    )
    fig8.update_xaxes(tickangle=45)
    st.plotly_chart(fig8, use_container_width=True)

with col_broker2:
    fig9 = px.bar(
        broker_stats,
        x="Broker",
        y="Total Value",
        title="Top 10 Brokers by Total Portfolio Value",
        color="Total Value",
        color_continuous_scale="Oranges"
    )
    fig9.update_xaxes(tickangle=45)
    st.plotly_chart(fig9, use_container_width=True)


# Search
st.markdown("---")
st.header("Detailed Property Data")

search_term = st.text_input("Search by City or Street", "")
if search_term:
    filtered_data = filtered_data[
        filtered_data["city_name"].str.contains(search_term, case=False, na=False) |
        filtered_data["street_address"].str.contains(search_term, case=False, na=False)
    ].copy()

display_data = filtered_data[[
    "street_address", "city_name", "state_code", "listing_price",
    "bedrooms", "bathrooms", "house_size_sqft", "lot_size_acres",
    "property_status", "broker_name"
]].copy()

display_data["listing_price"] = display_data["listing_price"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) else "")
display_data["house_size_sqft"] = display_data["house_size_sqft"].apply(lambda x: f"{x:,.0f} sqft" if pd.notna(x) else "")
display_data["lot_size_acres"] = display_data["lot_size_acres"].apply(lambda x: f"{x:.2f} acres" if pd.notna(x) else "")

st.dataframe(display_data, use_container_width=True, height=400)


# Download & Summary
st.download_button(
    label="Download Filtered Data as CSV",
    data=filtered_data.to_csv(index=False).encode("utf-8"),
    file_name="metropeak_filtered_data.csv",
    mime="text/csv"
)

with st.expander("View Summary Statistics"):
    st.write(filtered_data.describe(include="all"))