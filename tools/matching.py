import os
import re
from functools import lru_cache


def words(value):
    return " ".join(re.findall(r"\w+", str(value or "").casefold()))


def contains(text, phrase):
    term = words(phrase)
    return bool(term) and f" {term} " in f" {words(text)} "


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def match(request, events):
    # texts = event+title + event_artist + event_style
    texts = [" ".join(str(e.get(k) or "") for k in ("title", "artist", "style"))
             for e in events]
    #for text in texts:
    #    print("Text:  ", text)
    interests = list(dict.fromkeys(s.casefold() for s in request.interests))
    

    scores = [None] * len(events)

    if events and os.getenv("SEMANTIC") == "1":
        vectors = encoder().encode(interests + texts, normalize_embeddings=True)
        split = len(interests)
        similarities = vectors[split:] @ vectors[:split].T
        scores = [round(float(x), 4) for x in similarities.max(axis=1)]
    prefs = request.user_pref_info if request.use_user_pref_info else None

    result = []
    for event, text, similarity in zip(events, texts, scores):
        hits = [s for s in interests if contains(text, s)]
        saved = []
        if prefs:
            if contains(text, prefs.preferred_style):
                saved.append(prefs.preferred_style)
            if contains(event["venue"], prefs.preferred_venue):
                saved.append(prefs.preferred_venue)
        if hits or (similarity is not None and similarity >= 0.55):
            result.append(dict(event, matched_interests=hits,
                               matched_saved_preferences=saved,
                               similarity=similarity,
                               match_type="explicit" if hits else "semantic"))
    return result
