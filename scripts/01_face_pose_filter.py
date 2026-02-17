import os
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
OUTPUT_DIR = BASE_DIR / "analysis" / brand
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "step_01_face_filter.json"


def log(message):
    print(message, flush=True)


def build_prompt():
    return """
Analyze the image and decide if it should be used.

Return ONLY valid JSON:

{
  "is_human": true/false,
  "face_visible": true/false,
  "face_orientation": "front | side | back | not_visible",
  "keep_image": true/false
}

Rules:
- keep_image is true ONLY if face is visible AND orientation is front
- ghost mannequin, detail shots, back pose => keep_image false
"""


def analyze_image(client, image_path):
    log(f"    → Loading image bytes")
    image_bytes = load_image_as_jpeg_bytes(image_path)

    parts = [
        types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
        build_prompt()
    ]

    log(f"    → Sending request to Gemini ({MODEL_NAME})")
    start = time.time()

    text = run_gemini_request(client, MODEL_NAME, parts)

    elapsed = round(time.time() - start, 2)
    log(f"    ← Gemini response received in {elapsed}s")

    return safe_json_parse(text)


def main():
    start_time = time.time()

    log("🚀 Starting face & pose filtering")
    log(f"📂 Image directory: {RAW_DIR}")

    if not RAW_DIR.exists():
        log("❌ Image directory does not exist")
        return

    images = [
        img for img in sorted(RAW_DIR.iterdir())
        if img.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp", ".avif"]
    ]

    log(f"🖼️  Found {len(images)} image(s)")

    if not images:
        log("⚠️  No images to process")
        return

    client = get_gemini_client()
    results = []

    for idx, img in enumerate(images, start=1):
        log(f"\n[{idx}/{len(images)}] Processing: {img.name}")

        try:
            data = analyze_image(client, img)
        except Exception as e:
            log(f"    ❌ Error processing image: {e}")
            continue

        if not data:
            log("    ⚠️  Invalid or empty JSON response")
            continue

        data["image"] = img.name
        results.append(data)

        log(f"    ✓ keep_image = {data.get('keep_image')}")

    OUTPUT_FILE.parent.mkdir(exist_ok=True)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=2)

    total_time = round(time.time() - start_time, 2)
    log(f"\n💾 Results saved to: {OUTPUT_FILE}")
    log(f"✅ Finished in {total_time}s")


if __name__ == "__main__":
    main()
