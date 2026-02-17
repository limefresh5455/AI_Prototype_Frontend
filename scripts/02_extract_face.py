import json
import os
import sys
import time
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types

from dotenv import load_dotenv

load_dotenv()



MODEL_NAME = "gemini-3-pro-preview"

BASE_DIR = Path(__file__).parent.parent

if len(sys.argv) < 2:
    print("❌ Brand name required")
    sys.exit(1)

brand = sys.argv[1]

RAW_DIR = BASE_DIR / "data/images" / brand
ANALYSIS_DIR = BASE_DIR / "analysis" / brand
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

FILTER_FILE = ANALYSIS_DIR / "step_01_face_filter.json"
OUTPUT_FILE = ANALYSIS_DIR / "step_02_face_attributes.json"



# -------------------------------------
# SCHEMA
# -------------------------------------

def get_schema():
    return types.Schema(
        type=types.Type.OBJECT,
        properties={
            "hair_color": types.Schema(
                type=types.Type.STRING,
                enum=["black","brown","blonde","red","grey","other","unknown"]
            ),
            "hair_length": types.Schema(
                type=types.Type.STRING,
                enum=["short","medium","long","unknown"]
            ),
            "eye_color": types.Schema(
                type=types.Type.STRING,
                enum=["brown","blue","green","hazel","black","unknown"]
            ),
            "skin_tone": types.Schema(
                type=types.Type.STRING,
                enum=["very_fair","fair","medium","olive","brown","dark","unknown"]
            ),
            "age_range": types.Schema(
                type=types.Type.STRING,
                enum=["18-25","25-35","35-45","45+","unknown"]
            ),
            "face_shape": types.Schema(
                type=types.Type.STRING,
                enum=["oval","round","square","heart","long","unknown"]
            ),
            "confidence_score": types.Schema(
                type=types.Type.INTEGER
            )
        },
        required=[
            "hair_color",
            "hair_length",
            "eye_color",
            "skin_tone",
            "age_range",
            "face_shape",
            "confidence_score"
        ]
    )


# -------------------------------------
# PROMPT
# -------------------------------------

def load_prompt():
    prompt_path = BASE_DIR / "prompts/02_face_attributes.txt"
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


# -------------------------------------
# ANALYZE IMAGE
# -------------------------------------

def analyze_image(client, image_path):

    with open(image_path, "rb") as f:
        image_bytes = f.read()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/jpeg"
            ),
            load_prompt()
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=get_schema(),

            # Proper Thinking Config
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.HIGH
            ),

            # Proper Media Resolution
            media_resolution=types.MediaResolution.MEDIA_RESOLUTION_HIGH,

            # Keep default temperature (recommended by docs)
            temperature=1.0
        )
    )

    return json.loads(response.text)



# -------------------------------------
# MAIN
# -------------------------------------

def main():

    if not FILTER_FILE.exists():
        print("❌ Filter file missing")
        return

    with open(FILTER_FILE, "r") as f:
        filtered = json.load(f)

    valid_images = [x for x in filtered if x.get("keep_image")]

    if not valid_images:
        print("⚠️ No valid images")
        return

    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

    results = []

    for idx, item in enumerate(valid_images, start=1):

        print(f"[{idx}/{len(valid_images)}] {item['image']}")

        img_path = RAW_DIR / item["image"]

        try:
            data = analyze_image(client, img_path)
            print("   → Result:", data)

            # Confidence filter
            if data["confidence_score"] < 60:
                for key in data:
                    if key != "confidence_score":
                        data[key] = "unknown"

            data["image"] = item["image"]
            results.append(data)

        except Exception as e:
            print(f"Error: {e}")
            continue

    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=2)

    print("✅ Face extraction complete")


if __name__ == "__main__":
    main()
