import json
from pathlib import Path
import streamlit as st
import pandas as pd
from PIL import Image
from fpdf import FPDF
import tempfile
import plotly.graph_objects as go


# ---------------------------------------------------
# Base Paths
# ---------------------------------------------------
BASE_DIR = Path(__file__).parent.parent
BRANDS_DIR = BASE_DIR / "analysis"

st.set_page_config(layout="wide")

# ---------------------------------------------------
# Helper
# ---------------------------------------------------
def load_json(path):
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ---------------------------------------------------
# Header
# ---------------------------------------------------
st.title("👗 Fashion Visual Intelligence Dashboard")
st.caption("Confidence-weighted persona profiling • Brand consistency • Image-level validation")

brands = [d.name for d in BRANDS_DIR.iterdir() if d.is_dir()]

if not brands:
    st.error("No brand analysis found. Run the pipeline first.")
    st.stop()

# ---------------------------------------------------
# View Mode
# ---------------------------------------------------
view_mode = st.radio(
    "Select View Mode",
    ["📊 Single Brand View", "🏆 Brand Comparison View"]
)

# ===================================================
# BRAND COMPARISON VIEW
# ===================================================
if view_mode == "🏆 Brand Comparison View":

    st.subheader("🏆 Brand Comparison Overview")

    comparison_data = []

    for brand in brands:
        avg_file = BRANDS_DIR / brand / "average_profile.json"
        data = load_json(avg_file)

        if data:
            comparison_data.append({
                "Brand": brand,
                "Accepted Images": data.get("image_stats", {}).get("accepted_images", 0),
                "Consistency (%)": data.get("visual_consistency_score", 0)
            })

    st.dataframe(pd.DataFrame(comparison_data), use_container_width=True)

    st.subheader("📈 Consistency Ranking")

    sorted_brands = sorted(
        comparison_data,
        key=lambda x: x["Consistency (%)"],
        reverse=True
    )

    for idx, row in enumerate(sorted_brands, start=1):
        st.write(f"{idx}. {row['Brand']} — {row['Consistency (%)']}%")

    st.divider()
    st.subheader("🕸️ Multi-Dimensional Brand Radar Comparison")

    radar_metrics = [
        "hair_color",
        "age_range",
        "skin_tone",
        "dress_style",
        "body_type"
    ]

    fig = go.Figure()

    for brand in brands:

        avg_file = BRANDS_DIR / brand / "average_profile.json"
        data = load_json(avg_file)

        if not data:
            continue

        avg_profile = data.get("average_profile", {})
        consistency = data.get("visual_consistency_score", 0)

        values = []

        for metric in radar_metrics:
            if metric in avg_profile:
                values.append(avg_profile[metric]["dominance_percent"])
            else:
                values.append(0)

        # Add consistency as last dimension
        values.append(consistency)

        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=[
                    "Hair Dominance",
                    "Age Dominance",
                    "Skin Tone Dominance",
                    "Dress Style Dominance",
                    "Body Type Dominance",
                    "Consistency"
                ],
            fill='toself',
            name=brand,
            

        ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )),
        showlegend=True
    )

    st.plotly_chart(fig, use_container_width=True)
    

# ===================================================
# SINGLE BRAND VIEW
# ===================================================
else:

    selected_brand = st.selectbox("Select Brand", brands)

    BRAND_ANALYSIS_DIR = BRANDS_DIR / selected_brand
    AVG_FILE = BRAND_ANALYSIS_DIR / "average_profile.json"
    FILTER_FILE = BRAND_ANALYSIS_DIR / "step_01_face_filter.json"
    FLATTENED_FILE = BRAND_ANALYSIS_DIR / "flattened_attributes.json"
    RAW_DIR = BASE_DIR / "data/images" / selected_brand

    average_data = load_json(AVG_FILE)
    filter_data = load_json(FILTER_FILE)
    flattened_data = load_json(FLATTENED_FILE)

    if not average_data:
        st.error("No analysis data found for this brand.")
        st.stop()

    # -----------------------------
    # Image Stats
    # -----------------------------
    stats = average_data.get("image_stats", {})

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Images", stats.get("total_images", 0))
    col2.metric("Accepted", stats.get("accepted_images", 0))
    col3.metric("Rejected", stats.get("rejected_images", 0))

    st.divider()

    # -----------------------------
    # Consistency
    # -----------------------------
    st.subheader("🎯 Visual Consistency")

    consistency_score = average_data.get("visual_consistency_score", 0)

    if consistency_score >= 75:
        label = "High Brand Cohesion"
    elif consistency_score >= 55:
        label = "Moderate Cohesion"
    else:
        label = "High Visual Diversity"

    st.metric("Consistency Score", f"{consistency_score}%")
    st.write(f"**Interpretation:** {label}")

    st.divider()

    # -----------------------------
    # How Average Is Calculated
    # -----------------------------
    with st.expander("ℹ️ How 'Average' Is Determined"):
        st.write("""
        • Attributes are aggregated using confidence-weighted frequencies.
        • Each attribute is weighted by model confidence.
        • If dominance ≥ 45%, attribute is marked as **Dominant**.
        • Otherwise, it is labeled as **Diverse**.
        """)

    # -----------------------------
    # Weighted Persona Profile
    # -----------------------------
    st.subheader("📊 Weighted Persona Profile")

    avg_profile = average_data.get("average_profile", {})
    distribution = average_data.get("attribute_distribution", {})

    for attribute, info in avg_profile.items():

        col1, col2 = st.columns([1, 2])

        value = info["value"]
        dominance = info["dominance_percent"]
        status = info["status"]

        label = attribute.replace("_", " ").title()

        if status == "dominant":
            col1.metric(label, f"{value} ({dominance}%)")
        else:
            col1.metric(label, f"Diverse (Max {dominance}%)")

        if attribute in distribution:
            df = pd.DataFrame(
                list(distribution[attribute].items()),
                columns=["Value", "Percent"]
            )
            col2.bar_chart(df.set_index("Value"))

        st.divider()

    # -----------------------------
    # Persona Summary
    # -----------------------------
    st.subheader("🧠 Persona Summary")

    summary_parts = [
        f"{info['value']} {attr.replace('_', ' ')}"
        for attr, info in avg_profile.items()
        if info["status"] == "dominant"
    ]

    persona_text = ", ".join(summary_parts)

    st.write(
        f"The dominant persona for **{selected_brand}** reflects: "
        f"{persona_text}. "
        f"Overall consistency: **{consistency_score}%**."
    )

    st.divider()

    # -----------------------------
    # Interactive Image + Attribute View
    # -----------------------------
    st.subheader("🖼️ Image-Level Attribute Inspection")

    accepted = [x for x in filter_data if x.get("keep_image")]

    if accepted:
        image_names = [x["image"] for x in accepted]
        selected_image = st.selectbox("Select Image", image_names)

        col1, col2 = st.columns([1, 1])

        img_path = RAW_DIR / selected_image
        if img_path.exists():
            col1.image(Image.open(img_path), width="stretch")

        selected_row = next(
            (item for item in flattened_data if item["image"] == selected_image),
            None
        )

        if selected_row:
            df_attr = pd.DataFrame(
                list(selected_row.items()),
                columns=["Attribute", "Value"]
            )
            col2.dataframe(df_attr, use_container_width=True)

    st.divider()

    # -----------------------------
    # Download Section
    # -----------------------------
    st.subheader("📥 Download Reports")

    if flattened_data:
        df_full = pd.DataFrame(flattened_data)
        csv_data = df_full.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="⬇️ Download Full Extraction (CSV)",
            data=csv_data,
            file_name=f"{selected_brand}_full_extraction.csv",
            mime="text/csv",
        )

    avg_json = json.dumps(average_data, indent=2)

    st.download_button(
        label="⬇️ Download Brand Summary (JSON)",
        data=avg_json,
        file_name=f"{selected_brand}_summary.json",
        mime="application/json",
    )

    # -----------------------------
    # PDF Export
    # -----------------------------
    if st.button("📄 Download PDF Report"):

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)

        pdf.cell(200, 10, txt=f"{selected_brand} Brand Report", ln=True)
        pdf.cell(200, 10, txt=f"Consistency: {consistency_score}%", ln=True)

        pdf.ln(5)
        pdf.cell(200, 10, txt="Dominant Attributes:", ln=True)

        for attr, info in avg_profile.items():
            pdf.cell(
                200, 10,
                txt=f"{attr}: {info['value']} ({info['dominance_percent']}%)",
                ln=True
            )

        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        pdf.output(temp_file.name)

        with open(temp_file.name, "rb") as f:
            st.download_button(
                label="Click to Download PDF",
                data=f,
                file_name=f"{selected_brand}_analysis.pdf",
                mime="application/pdf"
            )

st.caption("Structured fashion intelligence engine • Confidence-weighted aggregation • Retail persona analytics")
