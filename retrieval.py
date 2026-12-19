from ingest import get_collection


def search(question, top_k=4):
    """Find the chunks closest in meaning to the question."""
    results = get_collection().query(query_texts=[question], n_results=top_k)

    hits = []
    for text, meta, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        hits.append({
            "text": text,
            "file": meta["file"],
            "page": meta["page"],
            "distance": distance,
        })
    return hits
MAX_DISTANCE = 0.85  # chunks farther than this are treated as not relevant


def relevant_hits(hits, max_distance=MAX_DISTANCE):
    """Keep only the chunks that are close enough to the question."""
    return [h for h in hits if h["distance"] <= max_distance]