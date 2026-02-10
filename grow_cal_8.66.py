import streamlit as st
import pandas as pd
import math

# --- CONFIG & STYLING ---
st.set_page_config(page_title="GrowMaster Pro v10", page_icon="🌿", layout="centered")
st.markdown("""
    <style>
    .stApp { background-color: #0e1117; color: #e0e0e0; }
    div.stButton > button:first-child { 
        background-color: #00E676; color: black; font-weight: 800; 
        border-radius: 12px; height: 3.5em; width: 100%; border: none;
    }
    div[data-testid="stMetric"] { 
        background-color: #1f2937; border-radius: 10px; padding: 10px; border: 1px solid #333; 
    }
    </style>
""", unsafe_allow_html=True)

# --- SESSION STATE ---
if 'devices' not in st.session_state:
    st.session_state.devices = [
        {"name": "Main LED", "watts": 480, "phase": "Both", "veg_h": 18.0, "flo_h": 12.0, "duty": 100},
        {"name": "Inline Fan", "watts": 45, "phase": "Both", "veg_h": 24.0, "flo_h": 24.0, "duty": 100},
        {"name": "Clip Fans", "watts": 30, "phase": "Both", "veg_h": 24.0, "flo_h": 24.0, "duty": 100}
    ]

# --- DATABASES ---
PRESETS = {
    "LED Light": 480, "Inline Fan 4in": 30, "Inline Fan 6in": 60,
    "Humidifier": 40, "Dehumidifier (Sm)": 280, "Dehumidifier (Lg)": 600,
    "AC Unit": 1000, "Heater": 750, "Cure Fridge": 150
}

TENT_DB = {
    "2x2x4 (Compact)": (2, 2, 4), 
    "2x2x5 (Tall Compact)": (2, 2, 5),
    "2x4x5 (Closet)": (2, 4, 5), 
    "3x3x6 (Standard)": (3, 3, 6),
    "3x3x7 (Tall)": (3, 3, 7),
    "4x4x6.5 (Standard)": (4, 4, 6.5), 
    "4x4x8 (Tall)": (4, 4, 8),
    "5x5x8 (Gorilla)": (5, 5, 8), 
    "4x8x6.5 (Wide)": (4, 8, 6.5),
    "Custom": (0, 0, 0)
}

LIGHT_DB = {
    "100W (Quantum Board)": 100,
    "240W (Quantum Board)": 240,
    "300W (Bar Style)": 300,
    "480W (Bar Style)": 480,
    "650W (Commercial Bar)": 650,
    "720W (Commercial Bar)": 720,
    "1000W (CO2 Spec)": 1000,
    "Custom": 0
}

POT_DB = {
    "1 Gallon (Nursery)": 1.0,
    "2 Gallon (Coco Auto)": 2.0,
    "3 Gallon (Fabric Standard)": 3.0,
    "5 Gallon (Soil Standard)": 5.0,
    "7 Gallon (Large)": 7.0,
    "10 Gallon (Living Soil)": 10.0,
    "Custom": 0
}

# --- TABS ---
t_yield, t_energy, t_rosin, t_plan = st.tabs(["📊 Yield", "⚡ Energy", "🍯 Rosin", "🎯 Plan"])

# ==========================================
# TAB 1: YIELD (REALITY CHECK)
# ==========================================
with t_yield:
    st.caption("Yield Engine with Physical Boundary Logic")
    
    c1, c2 = st.columns(2)
    with c1:
        # Light Select
        l_name = st.selectbox("Grow Light", list(LIGHT_DB.keys()), index=3)
        if l_name == "Custom": watts = st.number_input("Custom Watts", 480)
        else: watts = LIGHT_DB[l_name]
        
        # Tent Select
        t_name = st.selectbox("Tent Size", list(TENT_DB.keys()), index=5)
        if t_name == "Custom":
            t_w = st.number_input("Width (ft)", 4.0)
            t_d = st.number_input("Depth (ft)", 4.0)
            t_h = st.number_input("Height (ft)", 6.5)
        else:
            t_w, t_d, t_h = TENT_DB[t_name]
            # st.caption(f"Dims: {t_w}'W x {t_d}'D x {t_h}'H")
            
    with c2:
        plants = st.number_input("Plant Count", value=4, min_value=1)
        
        # Pot Select
        p_name = st.selectbox("Pot Size", list(POT_DB.keys()), index=3)
        if p_name == "Custom": pots = st.number_input("Custom Gallons", 5.0)
        else: pots = POT_DB[p_name]

    # --- REALITY CHECK ENGINE ---
    area_sqft = t_w * t_d
    
    # Approx diameter of fabric pot in feet (1gal ~ 0.5ft, 5gal ~ 1ft, 10gal ~ 1.3ft)
    # Formula: sqrt(gallons) * 0.45 approx width in feet
    pot_width_ft = math.sqrt(pots) * 0.45
    pot_area_sqft = (pot_width_ft ** 2) * 1.2 # Box buffer
    total_pot_footprint = pot_area_sqft * plants
    
    # 1. Check if pots fit on floor
    pots_fit = True
    if total_pot_footprint > area_sqft:
        st.error(f"🚨 PHYSICAL ERROR: {plants} x {pots}gal pots will not fit on the floor of a {t_name} tent.")
        pots_fit = False
    
    # 2. Check crowding (Canopy)
    # Assume a plant needs 2x its pot width for canopy
    plant_canopy_sqft = (pot_width_ft * 2.5) ** 2 
    total_canopy_needed = plant_canopy_sqft * plants
    is_crowded = False
    if total_canopy_needed > area_sqft * 1.5: # Allow some overlap
        st.warning(f"⚠️ CROWDING WARNING: {plants} plants in this tent will be extremely crowded. Risk of mold/mildew.")
        is_crowded = True

    # --- YIELD CALCULATION (If fits) ---
    if pots_fit:
        with st.expander("🧬 Advanced Modifiers", expanded=False):
            col_a, col_b = st.columns(2)
            is_auto = col_a.checkbox("Autoflower", value=False)
            is_hydro = col_a.checkbox("Hydro/DWC")
            is_co2 = col_b.checkbox("CO2 Injection")
            is_scrog = col_b.checkbox("SCROG Net")

        # 1. Light Limit
        lim_light = watts * 2.2 * (1.25 if is_co2 else 1.0)
        
        # 2. Space Limit
        lim_space = area_sqft * 65.0 * (1.15 if is_scrog else 1.0)
        
        # 3. Root Limit
        root_eff = 1.5 if is_hydro else 1.0
        plant_cap = 450 if is_auto else 1200
        lim_root = min(40 + (pots * 45 * root_eff), plant_cap) * plants
        
        # 4. Height Limit
        usable_h = max(1, t_h - 2.5)
        lim_height = (usable_h * 125) * (area_sqft / 4)

        final_yield = min(lim_light, lim_space, lim_root, lim_height)
        st.session_state.yield_g = final_yield 

        if is_crowded: final_yield *= 0.85 # Penalty for overcrowding

        st.divider()
        m1, m2 = st.columns(2)
        m1.metric("Predicted Yield", f"{final_yield:.0f} g", f"{final_yield/28.35:.1f} oz")
        m2.metric("Efficiency", f"{final_yield/watts:.2f} g/w")
        
        st.bar_chart(pd.DataFrame({
            "Limit Factor": ["Light Power", "Floor Area", "Root Mass", "Vert Height"],
            "Max Grams": [lim_light, lim_space, lim_root, lim_height]
        }), x="Limit Factor", y="Max Grams", color="#00E676")

# ==========================================
# TAB 2: ENERGY (UNCHANGED LOGIC)
# ==========================================
with t_energy:
    st.caption("Granular Power Calculator")
    c_r, c_v, c_f = st.columns([2, 1, 1])
    rate = c_r.number_input("$/kWh Cost", value=0.14, format="%.3f")
    days_v = c_v.number_input("Veg Days", 30)
    days_f = c_f.number_input("Flo Days", 65)

    with st.expander("➕ Add Equipment", expanded=False):
        c_new, c_btn = st.columns([3, 1])
        new_item = c_new.selectbox("Device Type", list(PRESETS.keys()))
        if c_btn.button("Add"):
            is_light = "Light" in new_item
            st.session_state.devices.append({
                "name": new_item, "watts": PRESETS[new_item], "phase": "Both", 
                "veg_h": 18.0 if is_light else 24.0, "flo_h": 12.0 if is_light else 24.0, "duty": 100
            })
            st.rerun()

    total_kwh_cycle = 0
    st.write("---")
    for i, d in enumerate(st.session_state.devices):
        c_head, c_del = st.columns([5, 1])
        with c_head:
            with st.expander(f"**{d['name']}** ({d['watts']}W)", expanded=False):
                d['watts'] = st.number_input(f"Watts", value=d['watts'], key=f"w_{i}")
                d['phase'] = st.radio("Phase", ["Both", "Veg Only", "Flower Only"], index=0, horizontal=True, key=f"p_{i}")
                c_h1, c_h2 = st.columns(2)
                d['veg_h'] = c_h1.slider("Veg Hrs", 0.0, 24.0, d['veg_h'], key=f"vh_{i}") if d['phase'] != "Flower Only" else 0
                d['flo_h'] = c_h2.slider("Flo Hrs", 0.0, 24.0, d['flo_h'], key=f"fh_{i}") if d['phase'] != "Veg Only" else 0
                d['duty'] = st.slider("Duty %", 1, 100, d['duty'], key=f"dt_{i}")

        if c_del.button("❌", key=f"del_{i}"): 
            st.session_state.devices.pop(i)
            st.rerun()
        
        kwh_v = (d['watts'] * d['veg_h'] * (d['duty']/100)) / 1000
        kwh_f = (d['watts'] * d['flo_h'] * (d['duty']/100)) / 1000
        total_kwh_cycle += (kwh_v * days_v) + (kwh_f * days_f)

    cycle_cost = total_kwh_cycle * rate
    avg_daily = cycle_cost / (days_v + days_f) if (days_v+days_f) > 0 else 0
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Daily", f"${avg_daily:.2f}")
    c2.metric("Monthly", f"${avg_daily*30:.2f}")
    c3.metric("Total", f"${cycle_cost:.0f}")

# ==========================================
# TAB 3: ROSIN (CLEAN)
# ==========================================
with t_rosin:
    st.caption("Solventless Extraction")
    in_g = st.number_input("Flower Input (g)", value=float(st.session_state.get('yield_g', 100)))
    method = st.radio("Method", ["Flower Rosin (Squish)", "Hash Rosin (Wash)"])
    
    st.divider()
    if method == "Flower Rosin (Squish)":
        ret = st.slider("Return %", 10, 35, 25)
        out = in_g * (ret/100)
        st.metric("Flower Rosin Output", f"{out:.1f} g")
    else:
        c_w, c_p = st.columns(2)
        wash = c_w.slider("Wash Yield %", 1.0, 10.0, 4.0)
        press = c_p.slider("Press Yield %", 50, 90, 80)
        hash_g = in_g * (wash/100)
        rosin_g = hash_g * (press/100)
        c_w.metric("Bubble Hash", f"{hash_g:.1f} g")
        c_p.metric("Live Rosin", f"{rosin_g:.1f} g")

# ==========================================
# TAB 4: PLAN (MAX DETAIL)
# ==========================================
with t_plan:
    st.caption("Detailed Grow Recipes")
    target_oz = st.number_input("Target Harvest (oz)", value=5.0)
    target_g = target_oz * 28.35
    
    req_watts = target_g / 1.5
    req_sqft = target_g / 45.0
    
    st.divider()
    
    # --- RECIPE 1: AUTO SPEED RUN ---
    with st.expander("🏎️ Autoflower Speed Run (Fastest)", expanded=True):
        st.info(f"**Target:** {target_oz} oz in ~75 Days")
        c1, c2 = st.columns(2)
        rec_w = math.ceil((req_watts)/50)*50
        rec_area = math.ceil(req_sqft * 1.0)
        dim = math.ceil(math.sqrt(rec_area))
        plant_c = math.ceil(rec_area / 2)
        
        c1.write(f"**Tent:** {dim}x{dim}x5+")
        c1.write(f"**Light:** {rec_w}W LED")
        c1.write(f"**Plants:** {plant_c} Autos")
        c1.write(f"**Pots:** 3 Gallon")
        c2.write("**Medium:** Coco Coir")
        c2.write("**Tech:** LST Only")
        c2.write("**Env:** 78°F / 50% RH")

    # --- RECIPE 2: PHOTO STANDARD ---
    with st.expander("⚖️ Photoperiod Standard (Easiest)", expanded=True):
        st.info(f"**Target:** {target_oz} oz in ~110 Days")
        c1, c2 = st.columns(2)
        rec_w = math.ceil((req_watts)/50)*50
        rec_area = math.ceil(req_sqft * 1.1)
        dim = math.ceil(math.sqrt(rec_area))
        plant_c = math.ceil(rec_area / 4)
        if plant_c < 1: plant_c = 1
        
        c1.write(f"**Tent:** {dim}x{dim}x6.5+")
        c1.write(f"**Light:** {rec_w}W LED")
        c1.write(f"**Plants:** {plant_c} Photos")
        c1.write(f"**Pots:** 5 Gallon")
        c2.write("**Medium:** Organic Soil")
        c2.write("**Tech:** Topping + Trellis")
        c2.write("**Env:** 75°F / 50% RH")

    # --- RECIPE 3: SCROG MASTER ---
    with st.expander("👑 SCROG Master (Max Yield)", expanded=True):
        st.info(f"**Target:** {target_oz} oz in ~130 Days")
        c1, c2 = st.columns(2)
        rec_w = math.ceil((req_watts)/50)*50
        rec_area = math.ceil(req_sqft * 0.9)
        dim = math.ceil(math.sqrt(rec_area))
        plant_c = math.ceil(rec_area / 6)
        if plant_c < 1: plant_c = 1
        
        c1.write(f"**Tent:** {dim}x{dim}x6.5+")
        c1.write(f"**Light:** {rec_w}W LED + CO2")
        c1.write(f"**Plants:** {plant_c} Photos")
        c1.write(f"**Pots:** 10+ Gallon")
        c2.write("**Medium:** DWC or Living Soil")
        c2.write("**Tech:** Double Scrog")
        c2.write("**Env:** 82°F / 60% RH")