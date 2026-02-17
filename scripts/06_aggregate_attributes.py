import json
import sys
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

def log(msg):
    print(msg, flush=True)


def load_json(path):
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_acceptance_stats(filter_data):
    total = len(filter_data)
    accepted = sum(1 for x in filter_data if x.get("keep_image"))
    rejected = total - accepted

    return {
        "total_images": total,
        "accepted_images": accepted,
        "rejected_images": rejected
    }


def aggregate_attributes(flattened_data):
    counters = {}

    for row in flattened_data:
        for key, value in row.items():
            if key == "image":
                continue
            if not value or value == "unknown":
                continue

            counters.setdefault(key, Counter())
            counters[key][value] += 1

    return {k: dict(v) for k, v in counters.items()}


def compute_weighted_average(flattened_data, threshold=0.45):

    results = {}
    distributions = {}
    consistency_scores = {}

    attribute_weights = {}

    # Build weighted sums
    for row in flattened_data:
        confidence = row.get("confidence_score", 100)

        for key, value in row.items():
            if key in ["image", "confidence_score"]:
                continue

            if not value or value == "unknown":
                continue

            attribute_weights.setdefault(key, {})
            attribute_weights[key].setdefault(value, 0)

            attribute_weights[key][value] += confidence

    # Compute dominance
    for key, value_map in attribute_weights.items():

        total_weight = sum(value_map.values())

        if total_weight == 0:
            continue

        # Convert to percentage
        percentage_map = {
            k: round((v / total_weight) * 100, 2)
            for k, v in value_map.items()
        }

        dominant_value = max(percentage_map, key=percentage_map.get)
        dominant_percentage = percentage_map[dominant_value]

        distributions[key] = percentage_map
        consistency_scores[key] = dominant_percentage

        if dominant_percentage >= threshold * 100:
            results[key] = {
                "value": dominant_value,
                "dominance_percent": dominant_percentage,
                "status": "dominant"
            }
        else:
            results[key] = {
                "value": "diverse",
                "dominance_percent": dominant_percentage,
                "status": "diverse"
            }

    # Overall consistency = average of dominance percentages
    if consistency_scores:
        overall_consistency = round(
            sum(consistency_scores.values()) / len(consistency_scores),
            2
        )
    else:
        overall_consistency = 0

    return results, distributions, overall_consistency




def compute_visual_consistency(aggregated, total_images):
    if total_images == 0:
        return 0, {}

    consistency_scores = {}

    for key, freq_map in aggregated.items():
        dominant_count = max(freq_map.values())
        score = round((dominant_count / total_images) * 100, 2)
        consistency_scores[key] = score

    overall_score = round(
        sum(consistency_scores.values()) / len(consistency_scores),
        2
    )

    return overall_score, consistency_scores


def main():
    if len(sys.argv) < 2:
        print("❌ Brand name required")
        sys.exit(1)

    brand = sys.argv[1]
    log(f"📊 Aggregating for brand: {brand}")

    BRAND_ANALYSIS_DIR = BASE_DIR / "analysis" / brand
    BRAND_ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

    FLATTENED_FILE = BRAND_ANALYSIS_DIR / "flattened_attributes.json"
    FILTER_FILE = BRAND_ANALYSIS_DIR / "step_01_face_filter.json"

    AGG_FILE = BRAND_ANALYSIS_DIR / "aggregated_attributes.json"
    AVG_FILE = BRAND_ANALYSIS_DIR / "average_profile.json"

    flattened_data = load_json(FLATTENED_FILE)
    filter_data = load_json(FILTER_FILE)

    if not flattened_data:
        log("❌ No data found")
        return

    stats = compute_acceptance_stats(filter_data)
    aggregated = aggregate_attributes(flattened_data)
    average, distributions, overall_consistency = compute_weighted_average(flattened_data)



    overall_consistency, attribute_consistency = compute_visual_consistency(
        aggregated,
        stats["accepted_images"]
    )

    aggregated_output = {
        "brand": brand,
        "image_stats": stats,
        "attribute_frequencies": aggregated
    }

    average_output = {
        "brand": brand,
        "image_stats": stats,
        "average_profile": average,
        "attribute_distribution": distributions,
        "visual_consistency_score": overall_consistency
}


    with open(AGG_FILE, "w", encoding="utf-8") as f:
        json.dump(aggregated_output, f, indent=2)

    with open(AVG_FILE, "w", encoding="utf-8") as f:
        json.dump(average_output, f, indent=2)

    log(f"✅ Saved results for {brand}")


if __name__ == "__main__":
    main()
