import json
import sys
import time
from pathlib import Path
from google.genai import types

from utils.gemini_client import get_gemini_client, run_gemini_request
from utils.image_loader import load_image_as_jpeg_bytes
from utils.json_validator import safe_json_parse

MODEL_NAME = "gemini-2.5-pro"

BASE_DIR = Path(__file__).parent.parent

if len(sys.argv) < 2:
    print("❌ Brand name required")
    sys.exit(1)

brand = sys.argv[1]

RAW_DIR = BASE_DIR / "data/images" / brand
ANALYSIS_DIR = BASE_DIR / "analysis" / brand
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

FILTER_FILE = ANALYSIS_DIR / "step_01_face_filter.json"
OUTPUT_FILE = ANALYSIS_DIR / "step_04_dress_attributes.json"


def log(msg):
    print(msg, flush=True)


def build_prompt():
    return """
Analyze the primary dress worn by the model.

Return ONLY JSON:

{
  "dress_category": "cocktail_dress | evening_dress | slip_dress | blazer_dress | casual_dress | other",
  "dress_color": "",
  "dress_length": "mini | midi | maxi | knee_length | unknown",
  "dress_style": "elegant | minimalist | glamorous | casual | modern | classic | other",
  "confidence": 0-100
}
"""


def analyze_image(client, image_path):
    image_bytes = load_image_as_jpeg_bytes(image_path)

    parts = [
        types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
        build_prompt()
    ]

    start = time.time()
    text = run_gemini_request(client, MODEL_NAME, parts)
    log(f"    ← Response in {round(time.time() - start, 2)}s")

    return safe_json_parse(text)


def main():
    log(f"🚀 Dress extraction for brand: {brand}")

    if not FILTER_FILE.exists():
        log("❌ Filter file not found")
        return

    with open(FILTER_FILE) as f:
        filtered = json.load(f)

    valid_images = [x for x in filtered if x.get("keep_image")]

    client = get_gemini_client()
    results = []

    for idx, item in enumerate(valid_images, start=1):
        img_path = RAW_DIR / item["image"]
        log(f"[{idx}/{len(valid_images)}] {item['image']}")

        data = analyze_image(client, img_path)
        if not data:
            continue

        data["image"] = item["image"]
        results.append(data)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=2)

    log("✅ Dress extraction complete")


if __name__ == "__main__":
    main()
