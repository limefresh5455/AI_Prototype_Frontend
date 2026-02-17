import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent
BRANDS_DIR = BASE_DIR / "data/images"

STEPS = [
    "scripts/01_face_pose_filter.py",
    "scripts/02_extract_face.py",
    "scripts/03_extract_body.py",
    "scripts/04_extract_dress.py",
    "scripts/05_flatten_attributes.py",
    "scripts/06_aggregate_attributes.py",
]


def run_step(script_path, brand):
    print(f"\n▶ Running {script_path} for {brand}", flush=True)
    result = subprocess.run(
        [sys.executable, script_path, brand],
        capture_output=False
    )

    if result.returncode != 0:
        print(f"❌ Failed at {script_path} for {brand}")
        sys.exit(1)


def main():
    print("🚀 Running multi-brand pipeline")

    brands = [d.name for d in BRANDS_DIR.iterdir() if d.is_dir()]

    for brand in brands:
        print(f"\n==============================")
        print(f"Processing brand: {brand}")
        print(f"==============================")

        for step in STEPS:
            run_step(step, brand)

    print("\n✅ All brands completed")


if __name__ == "__main__":
    main()
