def score(event):
    # Weights are policy choices, not learned probabilities.
    points = 50 if event["budget_status"] == "starts_within_budget" else 0
    points += 20 if event["match_type"] == "explicit" else 10
    points += 4 * min(3, len(event["matched_interests"]))
    points += 3 * min(2, len(event["matched_saved_preferences"]))
    return points


def rank(events):
    ordered = sorted(events, key=lambda e: (-score(e), e["start"], e["id"]))
    return [dict(e, rank=i, score=score(e))
            for i, e in enumerate(ordered[:3], start=1)]
