import os
import subprocess
import shutil

# ==========================================
# CONFIGURATION
# ==========================================
BASE_DIR = os.getcwd()
RAW_REPO_DIR = os.path.join(BASE_DIR, "Raw_Repos")
STAGING_DIR = os.path.join(BASE_DIR, "PDK_Staging_Area")

# We include the specific library repo for Sky130 because the main repo is mostly docs
REPOS = {
    "skywater-main": "https://github.com/google/skywater-pdk.git",
    "skywater-libs": "https://github.com/google/skywater-pdk-libs-sky130_fd_pr.git",
    "gf180mcu": "https://github.com/google/gf180mcu-pdk.git"
}

# Target Extensions (Case insensitive)
TARGET_EXTENSIONS = {'.spice', '.sp', '.lib', '.cir', '.mdl', '.scs', '.v', '.verilog'}

# ==========================================
# 1. CLONE / UPDATE REPOS
# ==========================================
def manage_repos():
    print(f"--- 1. Checking Repositories in {RAW_REPO_DIR} ---")
    os.makedirs(RAW_REPO_DIR, exist_ok=True)

    for name, url in REPOS.items():
        repo_path = os.path.join(RAW_REPO_DIR, name)
        
        if os.path.exists(repo_path):
            print(f"✅ Found {name}. Skipping clone.")
            # Optional: You could run 'git pull' here if you want updates
        else:
            print(f"⬇️ Cloning {name}...")
            try:
                # --depth 1 is faster and saves disk space
                subprocess.run(["git", "clone", "--depth", "1", url, repo_path], check=True)
            except subprocess.CalledProcessError as e:
                print(f"❌ Error cloning {name}: {e}")

# ==========================================
# 2. FILTER & STAGE FILES
# ==========================================
def stage_files():
    print(f"\n--- 2. Mining & Staging Files to {STAGING_DIR} ---")
    
    # Clean recreate staging dir to avoid duplicates from previous runs
    if os.path.exists(STAGING_DIR):
        shutil.rmtree(STAGING_DIR)
    os.makedirs(STAGING_DIR)

    total_files_found = 0
    
    for repo_name in REPOS.keys():
        repo_path = os.path.join(RAW_REPO_DIR, repo_name)
        
        # Walk through the repo
        for root, _, files in os.walk(repo_path):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                
                if ext in TARGET_EXTENSIONS:
                    source_path = os.path.join(root, file)
                    
                    # Create a unique filename to prevent overwrites (e.g., skywater-libs_cells_nand2.spice)
                    # We convert directory slashes to underscores for the new name
                    rel_path = os.path.relpath(root, RAW_REPO_DIR)
                    clean_rel = rel_path.replace(os.sep, "_").replace(" ", "")
                    new_filename = f"{clean_rel}_{file}"
                    
                    dest_path = os.path.join(STAGING_DIR, new_filename)
                    
                    # Copy
                    try:
                        shutil.copy2(source_path, dest_path)
                        total_files_found += 1
                        
                        # Print progress every 100 files
                        if total_files_found % 100 == 0:
                            print(f"   Staged {total_files_found} files...")
                            
                    except Exception as e:
                        print(f"⚠️ Failed to copy {file}: {e}")

    print(f"\n✅ SUCCESS: Found and staged {total_files_found} circuit files.")
    print(f"📂 Files are ready in: {STAGING_DIR}")
    
    # Sanity Check
    if total_files_found == 0:
        print("\n⚠️ WARNING: No files found. The repos might be documentation-only or structure has changed.")

if __name__ == "__main__":
    manage_repos()
    stage_files()