import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent


def load_json(path):
    if not path.exists():
        print("❌ Average profile not found.")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_prompt(profile, brand):
    body_type = profile.get("body_type", "average")
    height = profile.get("height_category", "average")
    pose = profile.get("pose", "confident standing").replace("_", " ")
    dress_category = profile.get("dress_category", "dress").replace("_", " ")
    dress_color = profile.get("dress_color", "black")
    dress_length = profile.get("dress_length", "")
    dress_style = profile.get("dress_style", "elegant")

    # Brand styling layer
    if brand.lower() == "ralph_lauren":
        brand_style = (
            "luxury fashion campaign, refined styling, timeless elegance, "
            "soft diffused studio lighting, neutral background, "
            "high-end editorial photography, cinematic detail, premium aesthetic"
        )
    elif brand.lower() == "zara":
        brand_style = (
            "modern minimalist fashion campaign, clean studio background, "
            "sharp lighting, contemporary styling, sleek composition, "
            "high-resolution retail editorial photography"
        )
    elif brand.lower() == "liverpool":
        brand_style = (
            "polished commercial fashion photography, warm studio lighting, "
            "lifestyle-inspired campaign aesthetic, balanced composition, "
            "retail-ready visual presentation"
        )
    else:
        brand_style = (
            "professional fashion campaign photography, studio lighting, "
            "clean background, high-resolution editorial style"
        )

    prompt = f"""
Front-facing female fashion model with fully visible face,
{body_type} body type, {height} height,
{pose} pose,
wearing a {dress_style} {dress_color} {dress_length} {dress_category},
natural skin texture, realistic proportions,
professional model expression,
{brand_style},
ultra realistic, high detail, 4k resolution.
"""

    return " ".join(prompt.split())


def main():
    if len(sys.argv) < 2:
        print("❌ Brand name required")
        sys.exit(1)

    brand = sys.argv[1]

    avg_file = BASE_DIR / "analysis" / brand / "average_profile.json"
    data = load_json(avg_file)

    profile = data.get("average_profile", {})

    if not profile:
        print("❌ No average profile found.")
        sys.exit(1)

    prompt = build_prompt(profile, brand)

    # Save prompt to file
    output_file = BASE_DIR / "analysis" / brand / "nano_prompt.txt"

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(prompt)

    print("\n==============================")
    print(f"Nano Prompt for {brand.upper()}")
    print("==============================\n")
    print(prompt)
    print(f"\n💾 Saved to: {output_file}\n")

    print("\n==============================")
    print(f"Nano Prompt for {brand.upper()}")
    print("==============================\n")
    print(prompt)
    print("\n==============================\n")


if __name__ == "__main__":
    main()
