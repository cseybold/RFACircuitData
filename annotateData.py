import os
import json
import time
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

# ==========================================
# CONFIGURATION
# ==========================================
# IMPORTANT: Put your Google Cloud Project ID here
PROJECT_ID = "smooth-mason-452022-p6" 
LOCATION = "us-central1"

# Directories
BASE_DIR = os.getcwd()
STAGING_DIR = os.path.join(BASE_DIR, "PDK_Staging_Area")
OUTPUT_DB = os.path.join(BASE_DIR, "pdk_knowledge_base.json")

# ==========================================
# 1. SETUP VERTEX AI
# ==========================================
print(f"--- Initializing Vertex AI (Gemini 2.5 Flash) ---")
vertexai.init(project=PROJECT_ID, location=LOCATION)

# We use a JSON schema to force the LLM to be essentially a database parser
model = GenerativeModel("gemini-2.5-flash")

# ==========================================
# 2. THE AI ANALYST FUNCTION
# ==========================================
def analyze_circuit_file(filename, content):
    """
    Sends file content to Gemini to extract structured engineering data.
    """
    # Truncate very large files to save tokens (usually the header has the info)
    snippet = content[:25000]

    prompt = f"""
    You are a Senior Analog IC Design Engineer. 
    Analyze the following SPICE/Verilog file content (Filename: {filename}).
    
    Extract specific metadata to help an engineer decide if they should use this cell.
    
    Return ONLY a valid JSON object with these exact keys:
    {{
        "component_name": "Name of the main subcircuit or model",
        "category": "One of [Standard Cell, SRAM, Analog Primitive, IO Pad, ESD, Passive, Unknown]",
        "function_summary": "A 5-10 word technical summary of what it does",
        "pins": ["List", "of", "pin", "names"],
        "voltage_class": "e.g. 1.8V, 3.3V, 5.0V, or 'Unknown'",
        "is_simulatable": true/false (Does it contain a .subckt or .model definition?)
    }}

    --- FILE CONTENT ---
    {snippet}
    """

    try:
        # Generate with low temperature for deterministic results
        response = model.generate_content(
            prompt,
            generation_config=GenerationConfig(temperature=0.2, response_mime_type="application/json")
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"⚠️  Error parsing {filename}: {e}")
        # Return a fallback object so the pipeline doesn't break
        return {
            "component_name": filename,
            "category": "Error",
            "function_summary": "AI Parsing Failed",
            "pins": [],
            "voltage_class": "Unknown",
            "is_simulatable": False
        }

# ==========================================
# 3. BATCH PROCESSING LOOP
# ==========================================
def main():
    if not os.path.exists(STAGING_DIR):
        print("❌ Error: Staging directory not found. Run Part 1 first.")
        return

    all_files = [f for f in os.listdir(STAGING_DIR) if os.path.isfile(os.path.join(STAGING_DIR, f))]
    total_files = len(all_files)
    
    print(f"--- Found {total_files} files to analyze ---")
    
    knowledge_base = []
    
    # Process files
    for i, filename in enumerate(all_files):
        filepath = os.path.join(STAGING_DIR, filename)
        
        # Read content
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            print(f"Skipping unreadable: {filename}")
            continue
            
        # Skip empty or trivial files
        if len(content) < 50:
            continue

        # Progress bar style print
        print(f"[{i+1}/{total_files}] Analyzing: {filename}...")

        # AI Analysis
        ai_data = analyze_circuit_file(filename, content)
        
        # Merge with basic file info
        entry = {
            "id": i,
            "filename": filename,
            "path": filepath,
            "size_bytes": len(content),
            "source_repo": "skywater" if "skywater" in filename else "gf180",
            **ai_data # Flattens the AI data into the main object
        }
        
        knowledge_base.append(entry)
        
        # Rate limit safety (Flash is fast, but this prevents bursts)
        time.sleep(0.2)

        # Save intermediate results every 50 files (in case of crash)
        if (i+1) % 50 == 0:
            with open(OUTPUT_DB, 'w') as f:
                json.dump(knowledge_base, f, indent=4)
            print(f"   💾 Saved checkpoint ({i+1} files processed)")

    # Final Save
    with open(OUTPUT_DB, 'w') as f:
        json.dump(knowledge_base, f, indent=4)
        
    print(f"\n✅ Analysis Complete!")
    print(f"Successfully indexed {len(knowledge_base)} components.")
    print(f"Database saved to: {OUTPUT_DB}")

if __name__ == "__main__":
    main()