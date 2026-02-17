import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

if len(sys.argv) < 2:
    print("❌ Brand name required")
    sys.exit(1)

brand = sys.argv[1]

ANALYSIS_DIR = BASE_DIR / "analysis" / brand
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

FACE_FILE = ANALYSIS_DIR / "step_02_face_attributes.json"
BODY_FILE = ANALYSIS_DIR / "step_03_body_attributes.json"
DRESS_FILE = ANALYSIS_DIR / "step_04_dress_attributes.json"

OUTPUT_FILE = ANALYSIS_DIR / "flattened_attributes.json"


def load_map(path):
    if not path.exists():
        return {}

    with open(path) as f:
        return {x["image"]: x for x in json.load(f)}


def main():
    print(f"🔄 Flattening attributes for brand: {brand}")

    face = load_map(FACE_FILE)
    body = load_map(BODY_FILE)
    dress = load_map(DRESS_FILE)

    images = set(face) | set(body) | set(dress)
    flattened = []

    for img in images:
        record = {"image": img}
        record.update(face.get(img, {}))
        record.update(body.get(img, {}))
        record.update(dress.get(img, {}))
        flattened.append(record)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(flattened, f, indent=2)

    print("✅ Flatten complete")


if __name__ == "__main__":
    main()
