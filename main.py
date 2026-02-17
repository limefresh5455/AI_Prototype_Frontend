import subprocess
import sys

STEPS = [
    "scripts/01_face_pose_filter.py",
    "scripts/02_extract_face.py",
    "scripts/03_extract_body.py",
    "scripts/04_extract_dress.py",
    "scripts/05_flatten_attributes.py",
    "scripts/06_aggregate_attributes.py",
]


def run_step(script_path):
    print(f"\n▶ Running {script_path}", flush=True)
    result = subprocess.run(
        [sys.executable, script_path],
        capture_output=False
    )

    if result.returncode != 0:
        print(f"\n❌ Failed at {script_path}")
        sys.exit(1)

    print(f"✓ Finished {script_path}", flush=True)


def main():
    print("🚀 Starting Cloth Detection Pipeline", flush=True)

    for step in STEPS:
        run_step(step)

    print("\n✅ Pipeline completed successfully")


if __name__ == "__main__":
    main()
