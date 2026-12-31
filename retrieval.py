from ingest import get_collection

MAX_DISTANCE = 0.85  # chunks farther than this are treated as not relevant


def search(question, top_k=4, file_name=None):
    # Find the chunks closest in meaning to the question.
    # If file_name is given, only that PDF is searched.
    where = {"file": file_name} if file_name else None
    results = get_collection().query(
        query_texts=[question], n_results=top_k, where=where
    )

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


def relevant_hits(hits, max_distance=MAX_DISTANCE):
    # Keep only the chunks that are close enough to the question
    return [h for h in hits if h["distance"] <= max_distance]