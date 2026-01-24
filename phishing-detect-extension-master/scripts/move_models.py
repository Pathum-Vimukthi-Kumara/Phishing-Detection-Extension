import os
import shutil

ROOT = os.path.dirname(os.path.dirname(__file__)) if __file__ else os.getcwd()
os.chdir(ROOT)

models = ['email_hash_sgd.pkl', 'url_lite_logreg.pkl']
dest_dir = os.path.join('models')
os.makedirs(dest_dir, exist_ok=True)

moved = []
skipped = []
missing = []

for m in models:
    src = os.path.join(ROOT, m)
    dst = os.path.join(dest_dir, m)
    if os.path.exists(dst):
        skipped.append(m)
        print(f"Destination already exists: {dst}; skipping")
        continue
    if os.path.exists(src):
        shutil.move(src, dst)
        moved.append(m)
        print(f"Moved {m} -> {dst}")
    else:
        missing.append(m)
        print(f"Model not found in repo root: {src}")

print("\nSummary:")
print(f"  moved: {moved}")
print(f"  skipped (already in models/): {skipped}")
print(f"  missing: {missing}")

if missing:
    print("Some models were not found. If you want them copied instead of moved, edit the script.")
