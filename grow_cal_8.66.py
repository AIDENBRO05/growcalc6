import streamlit as st
import pandas as pd
import math

# --- CONFIG & STYLING ---
st.set_page_config(page_title="GrowMaster Pro v9", page_icon="🌿", layout="centered")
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

# --- DATA ---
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

# --- TABS ---
t_yield, t_energy, t_rosin, t_plan = st.tabs(["📊 Yield", "⚡ Energy", "🍯 Rosin", "🎯 Plan"])

# ==========================================
# TAB 1: YIELD (STACKED BONUSES)
# ==========================================
with t_yield:
    st.caption("Yield Engine: Base + Technique Bonuses")
    
    c1, c2 = st.columns(2)
    with c1:
        watts = st.number_input("Light True Watts (W)", value=480, step=50)
        t_name = st.selectbox("Tent Size", list(TENT_DB.keys()), index=5)
        if t_name == "Custom":
            t_w = st.number_input("Width (ft)", 4.0)
            t_d = st.number_input("Depth (ft)", 4.0)
            t_h = st.number_input("Height (ft)", 6.5)
        else:
            t_w, t_d, t_h = TENT_DB[t_name]
            st.caption(f"Dims: {t_w}'W x {t_d}'D x {t_h}'H")
            
    with c2:
        plants = st.number_input("Plant Count", value=4)
        pots = st.number_input("Pot Size (Gal)", value=5.0)

    # Technique Toggles
    st.write("**Technique Modifiers:**")
    col_a, col_b = st.columns(2)
    is_auto = col_a.checkbox("Autoflower", value=False, help="Faster finish, slightly lower max yield per plant.")
    is_hydro = col_a.checkbox("Hydro/DWC", help="+20% Root Efficiency")
    is_co2 = col_b.checkbox("CO2 Injection", help="+25% Photosynthesis Limit")
    is_scrog = col_b.checkbox("SCROG Net", help="+15% Canopy Efficiency")

    # --- NEW YIELD FORMULA ---
    # We calculate the "Efficiency Rate" (g/watt) based on incidentals
    
    # 1. Base Efficiency (Standard LED, Soil, Photo)
    base_eff = 1.2 
    
    # 2. Additive Bonuses
    bonus_co2 = 0.35 if is_co2 else 0.0
    bonus_hydro = 0.25 if is_hydro else 0.0
    bonus_scrog = 0.20 if is_scrog else 0.0
    
    # Genetics Modifier
    # Autos are faster but often yield slightly less per day of light in total mass max
    genetics_mod = 0.90 if is_auto else 1.0 
    
    total_eff = (base_eff + bonus_co2 + bonus_hydro + bonus_scrog) * genetics_mod
    
    # 3. Calculate Potentials
    potential_yield = watts * total_eff
    
    # 4. Apply Physical Limits (The "Reality Check")
    area = t_w * t_d
    
    # Limit A: Space Saturation (Can't fit infinite weed in 4x4)
    # CO2 and Scrog allow you to pack more into the same space
    density_cap = 60.0 # g/sqft base
    if is_co2: density_cap += 15
    if is_scrog: density_cap += 10
    limit_space = area * density_cap
    
    # Limit B: Root Mass (Can't grow tree in shot glass)
    # Hydro roots are worth 1.5x soil roots
    root_val = 1.5 if is_hydro else 1.0
    plant_cap = 450 if is_auto else 1200
    limit_root = min(40 + (pots * 45 * root_val), plant_cap) * plants
    
    # Limit C: Height
    usable_h = max(1, t_h - 2.5)
    limit_height = (usable_h * 125) * (area / 4) # approx 125g per vertical ft per 4sqft

    # Final Yield
    final_yield = min(potential_yield, limit_space, limit_root, limit_height)
    st.session_state.yield_g = final_yield 

    st.divider()
    
    # Visual Breakdown of the Formula
    st.subheader("Yield Formula Breakdown")
    col_res1, col_res2 = st.columns(2)
    
    base_g = watts * 1.2 * genetics_mod
    add_co2_g = (watts * 0.35 * genetics_mod) if is_co2 else 0
    add_hydro_g = (watts * 0.25 * genetics_mod) if is_hydro else 0
    add_scrog_g = (watts * 0.20 * genetics_mod) if is_scrog else 0
    
    # Adjust proportionally if we hit a limit
    scaling = final_yield / potential_yield
    
    df_chart = pd.DataFrame({
        "Source": ["Base Wattage", "CO2 Bonus", "Hydro Bonus", "Scrog Bonus"],
        "Grams": [base_g * scaling, add_co2_g * scaling, add_hydro_g * scaling, add_scrog_g * scaling]
    })
    
    col_res1.metric("Predicted Yield", f"{final_yield:.0f} g", f"{final_yield/28.35:.1f} oz")
    col_res1.caption(f"Effective Efficiency: {final_yield/watts:.2f} g/w")
    
    with col_res2:
        st.bar_chart(df_chart, x="Source", y="Grams", color="#00E676")
        
    if final_yield == limit_space: st.warning("⚠️ Limiting Factor: TENT SIZE")
    elif final_yield == limit_root: st.warning("⚠️ Limiting Factor: ROOT MASS (Pot Size/Count)")
    elif final_yield == limit_height: st.warning("⚠️ Limiting Factor: VERTICAL HEIGHT")

# ==========================================
# TAB 2: ENERGY (UNCHANGED)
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
# TAB 3: ROSIN (UI CLEANUP)
# ==========================================
with t_rosin:
    st.caption("Solventless Extraction")
    in_g = st.number_input("Flower Input (g)", value=float(st.session_state.get('yield_g', 100)))
    
    # Clean UI as requested
    method = st.radio("Extraction Method", ["Flower Rosin", "Live Hash Rosin"])
    
    st.divider()
    if method == "Flower Rosin":
        ret = st.slider("Expected Return %", 10, 35, 25)
        out = in_g * (ret/100)
        st.metric("Flower Rosin Output", f"{out:.1f} g")
        st.caption("Assumption: Cured Flower pressed at 180-200°F")
    else:
        c_w, c_p = st.columns(2)
        wash = c_w.slider("Wash Yield %", 1.0, 10.0, 4.0, help="Biomass to Hash")
        press = c_p.slider("Press Yield %", 50, 90, 80, help="Hash to Rosin")
        
        hash_g = in_g * (wash/100)
        rosin_g = hash_g * (press/100)
        
        c_w.metric("Bubble Hash", f"{hash_g:.1f} g")
        c_p.metric("Live Rosin", f"{rosin_g:.1f} g")
        st.caption("Assumption: Fresh Frozen (WPFF) washed, freeze dried, pressed.")

# ==========================================
# TAB 4: PLAN (MAX DETAIL)
# ==========================================
with t_plan:
    st.caption("Detailed Grow Recipes")
    
    target_oz = st.number_input("Target Harvest (oz)", value=5.0)
    target_g = target_oz * 28.35
    
    # Requirements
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
        plant_c = math.ceil(rec_area / 2) # 2sqft per auto
        
        c1.write(f"**Tent:** {dim}x{dim}x5+")
        c1.write(f"**Light:** {rec_w}W LED (20/4 Schedule)")
        c1.write(f"**Plants:** {plant_c} Autoflowers")
        c1.write(f"**Pots:** 3 Gallon Fabric")
        
        c2.write("**Medium:** Coco Coir (High freq fertigation)")
        c2.write("**Training:** LST only (No topping)")
        c2.write("**Env:** 78°F / 50% RH")
        c2.write("**Timeline:** Seed to Harvest 70-80 days")

    # --- RECIPE 2: PHOTO STANDARD ---
    with st.expander("⚖️ Photoperiod Standard (Easiest)", expanded=True):
        st.info(f"**Target:** {target_oz} oz in ~110 Days")
        c1, c2 = st.columns(2)
        
        rec_w = math.ceil((req_watts)/50)*50
        rec_area = math.ceil(req_sqft * 1.1)
        dim = math.ceil(math.sqrt(rec_area))
        plant_c = math.ceil(rec_area / 4) # 4sqft per plant
        if plant_c < 1: plant_c = 1
        
        c1.write(f"**Tent:** {dim}x{dim}x6.5+")
        c1.write(f"**Light:** {rec_w}W LED (18/6 -> 12/12)")
        c1.write(f"**Plants:** {plant_c} Photos")
        c1.write(f"**Pots:** 5-7 Gallon Soil")
        
        c2.write("**Medium:** Organic Soil (Water only)")
        c2.write("**Training:** Topping + Trellis")
        c2.write("**Env:** 75°F / 45-55% RH")
        c2.write("**Timeline:** 4w Veg + 9w Flower")

    # --- RECIPE 3: SCROG MASTER ---
    with st.expander("👑 SCROG Master (Max Yield)", expanded=True):
        st.info(f"**Target:** {target_oz} oz in ~130 Days")
        c1, c2 = st.columns(2)
        
        # Scrog is highly efficient space-wise but needs time
        rec_w = math.ceil((req_watts)/50)*50
        rec_area = math.ceil(req_sqft * 0.9) # Efficient
        dim = math.ceil(math.sqrt(rec_area))
        plant_c = math.ceil(rec_area / 6) # 6sqft per plant (Large)
        if plant_c < 1: plant_c = 1
        
        c1.write(f"**Tent:** {dim}x{dim}x6.5+")
        c1.write(f"**Light:** {rec_w}W LED + CO2")
        c1.write(f"**Plants:** {plant_c} Photos")
        c1.write(f"**Pots:** 10+ Gallon or DWC")
        
        c2.write("**Medium:** DWC or Living Soil")
        c2.write("**Training:** Double Scrog Net + Lollipopping")
        c2.write("**Env:** 82°F / 60% RH (VPD focus)")
        c2.write("**Timeline:** 8w Veg + 9w Flower")
