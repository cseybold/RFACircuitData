import streamlit as st
import pandas as pd
import json
import os

# ==========================================
# CONFIGURATION
# ==========================================
BASE_DIR = os.getcwd()
DB_FILE = os.path.join(BASE_DIR, "pdk_knowledge_base_clean.json")
STAGING_DIR = os.path.join(BASE_DIR, "PDK_Staging_Area")

# ==========================================
# 1. LOAD DATA
# ==========================================
@st.cache_data
def load_data():
    if not os.path.exists(DB_FILE):
        return []
    with open(DB_FILE, 'r') as f:
        data = json.load(f)
    return data

raw_data = load_data()

if not raw_data:
    st.error(f"Database not found at {DB_FILE}. Please run Part 4 (Refiner) first.")
    st.stop()

df = pd.DataFrame(raw_data)

# FIX: Ensure column consistency
df['pins'] = df['pins'].apply(lambda x: ", ".join(x) if isinstance(x, list) else str(x))
df['voltage_class'] = df['voltage_class'].astype(str)
df['sub_category'] = df['sub_category'].astype(str)
df['drive_strength'] = df['drive_strength'].astype(str)

# ==========================================
# 2. UI & FILTERS
# ==========================================
st.set_page_config(layout="wide", page_title="RFA PDK Explorer")

st.title("⚡ RFA Electric: PDK Component Explorer")
st.markdown("Semantic search for SkyWater 130nm & GF180MCU components.")

# --- SIDEBAR FILTERS ---
st.sidebar.header("🔍 Filter Components")

# Filter 1: Repo
repo_filter = st.sidebar.multiselect(
    "Technology Node",
    options=df['source_repo'].unique(),
    default=df['source_repo'].unique()
)

# Filter 2: Function Type (Sorted Alphabetically)
subcat_options = sorted(df['sub_category'].unique())
cat_filter = st.sidebar.multiselect(
    "Component Type",
    options=subcat_options,
    default=subcat_options
)

# Filter 3: Drive Strength (Sorted)
drive_options = sorted(df['drive_strength'].unique())
drive_filter = st.sidebar.multiselect(
    "Drive Strength / Size",
    options=drive_options,
    default=drive_options
)

# Apply Filters
mask = (
    df['source_repo'].isin(repo_filter) & 
    df['sub_category'].isin(cat_filter) &
    df['drive_strength'].isin(drive_filter)
)
filtered_df = df[mask]

# --- METRICS ROW ---
# Metric Logic Updated for New Data Structure
num_tunable = len(filtered_df[filtered_df['drive_strength'].str.contains("Tunable")])
num_logic = len(filtered_df[filtered_df['sub_category'].str.contains("Logic")])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Components", len(filtered_df))
c2.metric("Analog Primitives", num_tunable)
c3.metric("Digital Logic Cells", num_logic)
c4.metric("Voltage Domains", len(filtered_df['voltage_class'].unique()))

st.divider()

# ==========================================
# 3. MAIN DATA TABLE
# ==========================================
st.subheader("📚 Component Library")

display_cols = ['clean_name', 'sub_category', 'drive_strength', 'function_summary', 'voltage_class', 'pins']

event = st.dataframe(
    filtered_df[display_cols],
    use_container_width=True,
    hide_index=True,
    selection_mode="single-row",
    on_select="rerun",
    column_config={
        "clean_name": "Component Name",
        "sub_category": "Type",
        "drive_strength": "Size/Drive",
        "function_summary": "Description",
        "voltage_class": "Voltage",
        "pins": "Pin List"
    }
)

# ==========================================
# 4. DETAIL VIEW (CODE INSPECTOR)
# ==========================================
if event.selection['rows']:
    idx = event.selection['rows'][0]
    selected_row = filtered_df.iloc[idx]
    
    st.divider()
    st.subheader(f"🛠️ {selected_row['clean_name']}")
    
    c1, c2 = st.columns([1, 2])
    
    with c1:
        st.info(f"**Description:** {selected_row['function_summary']}")
        st.write(f"**Type:** {selected_row['sub_category']}")
        st.write(f"**Size/Drive:** {selected_row['drive_strength']}")
        st.write(f"**Voltage:** {selected_row['voltage_class']}")
        st.write(f"**Source Repo:** {selected_row['source_repo']}")
        st.write(f"**File:** `{selected_row['filename']}`")

    with c2:
        file_path = os.path.join(STAGING_DIR, selected_row['filename'])
        try:
            with open(file_path, 'r') as f:
                code_content = f.read()
            
            st.markdown(f"**📄 Source Code Preview**")
            st.code(code_content, language="spice", line_numbers=True)
        except Exception as e:
            st.error(f"Could not load source file: {e}")

else:
    st.info("👆 Select a component in the table above to view its SPICE model.")