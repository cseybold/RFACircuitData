import json
import os
import re

# ==========================================
# CONFIGURATION
# ==========================================
BASE_DIR = os.getcwd()
INPUT_DB = os.path.join(BASE_DIR, "pdk_knowledge_base.json")
OUTPUT_DB = os.path.join(BASE_DIR, "pdk_knowledge_base_clean.json")

# ==========================================
# ENGINEERING DICTIONARY (THE TRUTH TABLE)
# ==========================================
# This maps cryptic codes to real names
FUNCTION_MAP = {
    # Logic Gates
    "nand": "Logic: NAND",
    "and": "Logic: AND",
    "nor": "Logic: NOR",
    "or": "Logic: OR",
    "xor": "Logic: XOR",
    "xnor": "Logic: XNOR",
    "inv": "Logic: Inverter",
    "buf": "Logic: Buffer",
    "mux": "Logic: MUX",
    "maj": "Logic: Majority",
    
    # Complex Logic
    "a21": "Logic: AND-OR",
    "o21": "Logic: OR-AND",
    "a22": "Logic: AND-OR",
    "o22": "Logic: OR-AND",
    
    # Sequential
    "dfr": "Sequential: D-FlipFlop (Reset)",
    "dfxt": "Sequential: D-FlipFlop (No Reset)",
    "dlxt": "Sequential: Latch",
    "dly": "Sequential: Delay Line",
    
    # Physical / Special
    "fill": "Physical: Filler",
    "decap": "Physical: Decoupling Cap",
    "tap": "Physical: Tap Cell",
    "diode": "Physical: Antenna Diode",
    "clk": "Clock: Clock Buffer",
    "ls": "IO: Level Shifter"
}

def refine_entry(entry):
    filename = entry['filename']
    raw_name = entry['component_name']
    
    # --- 1. CLEAN NAME EXTRACTION ---
    # Strip the library prefixes (sky130_fd_sc_hd__, etc.)
    # We split by double underscore '__' which is the standard separator
    if "__" in raw_name:
        clean_name = raw_name.split("__")[-1]
    else:
        # Fallback for primitives that don't use double underscore
        clean_name = raw_name.replace("sky130_fd_pr__", "").replace("nfet_01v8_", "nfet_01v8")

    # --- 2. DRIVE STRENGTH EXTRACTION ---
    # Standard cells usually end in _1, _2, _4, _8, _16
    # Regex looks for a number at the very end of the string
    size_match = re.search(r'_(\d+)$', clean_name)
    if size_match:
        drive_strength = f"X{size_match.group(1)}"
        # Remove the size from the name for easier reading? (Optional. Let's keep it for precision)
    else:
        drive_strength = "N/A"

    # --- 3. TYPE CLASSIFICATION (The Hierarchy) ---
    sub_category = "Unclassified"
    
    # A. Check if it's a Transistor/Primitive (Priority 1)
    if "nfet" in clean_name:
        sub_category = "Transistor: NMOS"
        drive_strength = "Tunable (W/L)"
    elif "pfet" in clean_name:
        sub_category = "Transistor: PMOS"
        drive_strength = "Tunable (W/L)"
    elif "res_" in clean_name or "resistor" in entry['category'].lower():
        sub_category = "Passive: Resistor"
        drive_strength = "Tunable (W/L)"
    elif "cap_" in clean_name or "mim_" in clean_name or "vpp" in clean_name:
        sub_category = "Passive: Capacitor"
        drive_strength = "Tunable (W/L)"
        
    # B. Check standard cell dictionary (Priority 2)
    elif sub_category == "Unclassified":
        # Look for partial matches in our dictionary
        # e.g. "nand2_1" contains "nand"
        found_match = False
        for key, label in FUNCTION_MAP.items():
            if clean_name.startswith(key):
                sub_category = label
                found_match = True
                break
        
        # If no specific match, but listed as Standard Cell
        if not found_match and entry['category'] == "Standard Cell":
            sub_category = "Logic: Generic Standard Cell"

    # C. IO Pads (Priority 3)
    if "io" in raw_name and "pad" in entry['function_summary'].lower():
        sub_category = "IO: Pad / GPIO"
        drive_strength = "Fixed"

    # Update Entry
    entry['clean_name'] = clean_name
    entry['sub_category'] = sub_category
    entry['drive_strength'] = drive_strength
    
    return entry

# ==========================================
# EXECUTION
# ==========================================
def main():
    if not os.path.exists(INPUT_DB):
        print("❌ Error: Input DB not found.")
        return

    with open(INPUT_DB, 'r') as f:
        data = json.load(f)

    print(f"Refining {len(data)} entries...")
    cleaned_data = [refine_entry(row) for row in data]

    # Debug Stats
    types = {}
    for x in cleaned_data:
        t = x['sub_category']
        types[t] = types.get(t, 0) + 1
    
    print("\n--- New Category Distribution ---")
    for t, count in sorted(types.items()):
        print(f"{t}: {count}")

    with open(OUTPUT_DB, 'w') as f:
        json.dump(cleaned_data, f, indent=4)

    print(f"\n✅ Saved detailed database to {OUTPUT_DB}")
    print("👉 Now refresh your Streamlit dashboard (R key).")

if __name__ == "__main__":
    main()