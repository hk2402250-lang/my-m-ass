import math
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Offline Building Estimator & Construction AI",
    page_icon="🏗️",
    layout="wide",
)

# --- OFFLINE CONSTRUCTION KNOWLEDGE BASE ---
CONSTRUCTION_KB = {
    "concrete mix": (
        "**Standard Concrete Mix Ratios (Cement : Sand : Aggregate):**\n"
        "- **M10 (1:3:6):** Levelling courses, non-structural PCC beds.\n"
        "- **M15 (1:2:4):** Plain cement concrete, pathways, light foundations.\n"
        "- **M20 (1:1.5:3):** Standard RCC slabs, beams, columns, and residential footings.\n"
        "- **M25 (1:1:2):** Heavy-load columns, commercial slabs, and water-retaining structures.\n"
        "- *Dry-to-wet volume factor:* Multiply wet concrete volume by **1.54** to get dry material volume."
    ),
    "curing": (
        "**Recommended Curing Durations:**\n"
        "- **Ordinary Portland Cement (OPC):** Minimum **7 to 10 days** (14 days in hot/dry weather).\n"
        "- **Blended Cement (PPC / Slag):** Minimum **10 to 14 days**.\n"
        "- **Brick Masonry & Plaster:** Keep damp for at least **7 days** starting 24 hours after application."
    ),
    "brick": (
        "**Brick Masonry Thumb Rules (Standard 9\" x 4.5\" x 3\" / Modular Bricks):**\n"
        "- **9-inch (230 mm) Wall:** ~13.5 standard bricks per cubic foot (or ~500 bricks per cubic meter).\n"
        "- **4.5-inch (115 mm) Partition Wall:** ~6.5 bricks per sq. ft.\n"
        "- **Mortar Ratio:** Use **1:6** (Cement:Sand) for 9\" load-bearing/external walls and **1:4** for 4.5\" partition walls.\n"
        "- Always add **5% wastage** for brick breakage on site."
    ),
    "steel": (
        "**Reinforcement Steel Thumb Rules (kg per cubic meter of concrete):**\n"
        "- **Footing / Foundation:** 75 – 90 kg/m³\n"
        "- **RCC Slab:** 80 – 100 kg/m³ (approx. 0.8% – 1.0% of concrete volume)\n"
        "- **Beams:** 120 – 160 kg/m³\n"
        "- **Columns:** 160 – 240 kg/m³\n"
        "- *Unit weight formula:* $W = \\frac{D^2}{162}$ kg/m (where $D$ is bar diameter in mm)."
    ),
    "plaster": (
        "**Plastering Guidelines:**\n"
        "- **Internal Wall Plaster:** 12 mm thickness, **1:5** or **1:6** cement-sand mortar.\n"
        "- **External Wall Plaster:** 15 mm – 20 mm thickness, **1:4** cement-sand mortar for weather resistance.\n"
        "- **Ceiling Plaster:** 6 mm – 10 mm thickness, **1:3** or **1:4** mortar.\n"
        "- Multiply wet plaster volume by **1.33** for dry mortar volume."
    ),
    "foundation": (
        "**Foundation & Excavation Basics:**\n"
        "- **Minimum Depth:** At least **3 ft to 4 ft (0.9 m – 1.2 m)** below natural ground level for single/two-story residential buildings on firm soil.\n"
        "- **PCC Bed:** Lay a 3\" to 6\" (75–150 mm) lean concrete (1:4:8 or 1:3:6) bed before placing footing steel.\n"
        "- **DPC (Damp Proof Course):** Provide a 1.5\"–2\" (40–50 mm) concrete layer (1:1.5:3) with waterproofing compound at plinth level."
    ),
}


def offline_assistant_reply(prompt: str) -> str:
    q = prompt.lower().strip()
    matches = []

    if any(k in q for k in ["mix", "ratio", "m20", "m15", "m25", "concrete"]):
        matches.append(CONSTRUCTION_KB["concrete mix"])
    if any(k in q for k in ["cure", "curing", "water", "days"]):
        matches.append(CONSTRUCTION_KB["curing"])
    if any(k in q for k in ["brick", "masonry", "wall", "block"]):
        matches.append(CONSTRUCTION_KB["brick"])
    if any(k in q for k in ["steel", "rebar", "rod", "saria", "bar", "reinforcement"]):
        matches.append(CONSTRUCTION_KB["steel"])
    if any(k in q for k in ["plaster", "render", "finish"]):
        matches.append(CONSTRUCTION_KB["plaster"])
    if any(k in q for k in ["foundation", "footing", "excavation", "dpc", "plinth"]):
        matches.append(CONSTRUCTION_KB["foundation"])

    if matches:
        return "\n\n---\n\n".join(matches)

    return (
        "I am running in **100% Offline Mode** using built-in civil engineering rules. "
        "Try asking about:\n"
        "- **Concrete mix ratios** (M15, M20, M25)\n"
        "- **Brickwork & mortar** calculations\n"
        "- **Steel reinforcement** weight & thumb rules\n"
        "- **Plastering** thickness & ratios\n"
        "- **Curing times** or **Foundation & DPC** specs"
    )


def calculate_estimate(
    length_ft: float,
    width_ft: float,
    height_ft: float,
    wall_thickness_in: float,
    slab_thickness_in: float,
    deduction_pct: float,
    concrete_grade: str,
    rates: dict,
):
    # Convert feet to cubic feet / cubic meters
    FT3_TO_M3 = 0.0283168
    CEMENT_BAG_M3 = 0.0347  # 50 kg bag volume

    # 1. Wall Masonry Volume (Perimeter * Height * Thickness)
    perimeter_ft = 2 * (length_ft + width_ft)
    wall_thickness_ft = wall_thickness_in / 12.0
    gross_wall_ft3 = perimeter_ft * height_ft * wall_thickness_ft
    net_wall_ft3 = gross_wall_ft3 * (1.0 - deduction_pct / 100.0)
    net_wall_m3 = net_wall_ft3 * FT3_TO_M3

    # Bricks (approx. 500 bricks per m3 + 5% wastage)
    bricks_qty = math.ceil(net_wall_m3 * 500 * 1.05)

    # Brickwork Mortar (25% of masonry volume * 1.33 dry factor, 1:6 ratio)
    dry_mortar_m3 = net_wall_m3 * 0.25 * 1.33
    mortar_cement_bags = (dry_mortar_m3 * (1 / 7)) / CEMENT_BAG_M3
    mortar_sand_ft3 = (dry_mortar_m3 * (6 / 7)) / FT3_TO_M3

    # 2. RCC Roof Slab Concrete Volume
    slab_area_ft2 = length_ft * width_ft
    slab_thickness_ft = slab_thickness_in / 12.0
    slab_wet_ft3 = slab_area_ft2 * slab_thickness_ft
    slab_wet_m3 = slab_wet_ft3 * FT3_TO_M3
    slab_dry_m3 = slab_wet_m3 * 1.54

    grade_ratios = {
        "M15 (1:2:4)": (1, 2, 4),
        "M20 (1:1.5:3)": (1, 1.5, 3),
        "M25 (1:1:2)": (1, 1, 2),
    }
    c_part, s_part, a_part = grade_ratios[concrete_grade]
    total_parts = c_part + s_part + a_part

    slab_cement_bags = (slab_dry_m3 * (c_part / total_parts)) / CEMENT_BAG_M3
    slab_sand_ft3 = (slab_dry_m3 * (s_part / total_parts)) / FT3_TO_M3
    slab_agg_ft3 = (slab_dry_m3 * (a_part / total_parts)) / FT3_TO_M3

    # 3. Steel Reinforcement (~90 kg per m3 of RCC)
    steel_kg = math.ceil(slab_wet_m3 * 90)

    # 4. Internal + External Plaster (12mm = 0.012m thickness, 1:5 ratio)
    net_wall_m2 = (perimeter_ft * height_ft * (1.0 - deduction_pct / 100.0)) * 0.092903
    total_plaster_m2 = net_wall_m2 * 2  # Both sides
    plaster_dry_m3 = total_plaster_m2 * 0.012 * 1.33
    plaster_cement_bags = (plaster_dry_m3 * (1 / 6)) / CEMENT_BAG_M3
    plaster_sand_ft3 = (plaster_dry_m3 * (5 / 6)) / FT3_TO_M3

    # Totals
    total_cement_bags = math.ceil(mortar_cement_bags + slab_cement_bags + plaster_cement_bags)
    total_sand_ft3 = math.ceil(mortar_sand_ft3 + slab_sand_ft3 + plaster_sand_ft3)
    total_agg_ft3 = math.ceil(slab_agg_ft3)

    boq_rows = [
        {
            "Item": "Clay Bricks (with 5% wastage)",
            "Quantity": bricks_qty,
            "Unit": "Nos",
            "Unit Rate": rates["brick"],
            "Total Cost": round(bricks_qty * rates["brick"], 2),
        },
        {
            "Item": "OPC/PPC Cement (50 kg bags)",
            "Quantity": total_cement_bags,
            "Unit": "Bags",
            "Unit Rate": rates["cement"],
            "Total Cost": round(total_cement_bags * rates["cement"], 2),
        },
        {
            "Item": "Fine Aggregate (Sand)",
            "Quantity": total_sand_ft3,
            "Unit": "cu.ft",
            "Unit Rate": rates["sand"],
            "Total Cost": round(total_sand_ft3 * rates["sand"], 2),
        },
        {
            "Item": "Coarse Aggregate (Crush/Gravel)",
            "Quantity": total_agg_ft3,
            "Unit": "cu.ft",
            "Unit Rate": rates["aggregate"],
            "Total Cost": round(total_agg_ft3 * rates["aggregate"], 2),
        },
        {
            "Item": "Deformed Steel Rebar",
            "Quantity": steel_kg,
            "Unit": "kg",
            "Unit Rate": rates["steel"],
            "Total Cost": round(steel_kg * rates["steel"], 2),
        },
    ]

    df = pd.DataFrame(boq_rows)
    material_total = df["Total Cost"].sum()
    labor_total = round(slab_area_ft2 * rates["labor_sqft"], 2)
    grand_total = round(material_total + labor_total, 2)

    summary = {
        "covered_area_ft2": round(slab_area_ft2, 2),
        "net_wall_m3": round(net_wall_m3, 2),
        "slab_wet_m3": round(slab_wet_m3, 2),
        "material_total": material_total,
        "labor_total": labor_total,
        "grand_total": grand_total,
    }
    return df, summary


# --- UI LAYOUT ---
st.title("🏗️ Offline Building Estimator & Construction Helper")
st.caption("100% Offline • Zero API Keys Required • Quantity Takeoff, BOQ & Site Guide")

with st.sidebar:
    st.header("💰 Local Material & Labor Rates")
    currency = st.text_input("Currency Symbol", value="PKR")
    rate_brick = st.number_input("Rate per Brick", min_value=0.0, value=18.0, step=1.0)
    rate_cement = st.number_input("Rate per Cement Bag (50 kg)", min_value=0.0, value=1450.0, step=50.0)
    rate_sand = st.number_input("Rate per cu.ft Sand", min_value=0.0, value=65.0, step=5.0)
    rate_agg = st.number_input("Rate per cu.ft Crush/Aggregate", min_value=0.0, value=110.0, step=5.0)
    rate_steel = st.number_input("Rate per kg Steel", min_value=0.0, value=260.0, step=5.0)
    rate_labor = st.number_input("Labor Rate per sq.ft Covered Area", min_value=0.0, value=450.0, step=25.0)

tab_est, tab_chat = st.tabs(["📐 Building & BOQ Estimator", "👷 Offline Construction AI Helper"])

with tab_est:
    st.subheader("1. Enter Structure Dimensions")
    c1, c2, c3 = st.columns(3)
    with c1:
        length_ft = st.number_input("Length (ft)", min_value=1.0, value=30.0, step=1.0)
        width_ft = st.number_input("Width (ft)", min_value=1.0, value=25.0, step=1.0)
    with c2:
        height_ft = st.number_input("Wall Height (ft)", min_value=1.0, value=11.0, step=0.5)
        wall_thickness_in = st.selectbox("Wall Thickness (inches)", options=[4.5, 9.0, 13.5], index=1)
    with c3:
        slab_thickness_in = st.number_input("RCC Slab Thickness (inches)", min_value=3.0, value=6.0, step=0.5)
        deduction_pct = st.slider("Doors & Windows Opening Deduction (%)", min_value=0, max_value=40, value=15)
        concrete_grade = st.selectbox("Concrete Mix Grade", options=["M15 (1:2:4)", "M20 (1:1.5:3)", "M25 (1:1:2)"], index=1)

    rates = {
        "brick": rate_brick,
        "cement": rate_cement,
        "sand": rate_sand,
        "aggregate": rate_agg,
        "steel": rate_steel,
        "labor_sqft": rate_labor,
    }

    boq_df, summary = calculate_estimate(
        length_ft,
        width_ft,
        height_ft,
        wall_thickness_in,
        slab_thickness_in,
        deduction_pct,
        concrete_grade,
        rates,
    )

    st.divider()
    st.subheader("2. Estimation Overview & Cost Summary")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Covered Area", f"{summary['covered_area_ft2']:,.0f} sq.ft")
    m2.metric("Material Cost", f"{currency} {summary['material_total']:,.0f}")
    m3.metric("Estimated Labor", f"{currency} {summary['labor_total']:,.0f}")
    m4.metric("Grand Total Estimate", f"{currency} {summary['grand_total']:,.0f}")

    st.subheader("3. Bill of Quantities (BOQ)")
    st.dataframe(boq_df, use_container_width=True, hide_index=True)

    csv_data = boq_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download BOQ as CSV",
        data=csv_data,
        file_name="building_boq_estimate.csv",
        mime="text/csv",
    )

with tab_chat:
    st.subheader("Ask Construction & Site Engineering Questions (Offline)")
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Ask me about **concrete mix ratios**, **curing times**, **brickwork quantities**, **steel thumb rules**, **plastering**, or **foundations**.",
            }
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_q = st.chat_input("e.g., What mix ratio is used for an RCC slab and how many days to cure?")
    if user_q:
        st.session_state.messages.append({"role": "user", "content": user_q})
        with st.chat_message("user"):
            st.markdown(user_q)

        reply = offline_assistant_reply(user_q)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)