import chromadb
from sentence_transformers import SentenceTransformer
from langchain_core.tools import tool
from pathlib import Path
from utils.logger import get_logger

_logs = get_logger(__name__)


CHROMA_DIR = str(Path(__file__).parent.parent / "chromadb_data")
COLLECTION_NAME = "pitchfork"
EMBED_MODEL = "all-MiniLM-L6-v2"

_logs.debug("Loading collection and model ...")
_client = chromadb.PersistentClient(path=CHROMA_DIR)
_collection = _client.get_collection(name=COLLECTION_NAME)
_model = SentenceTransformer(EMBED_MODEL)


def semantic_search(query: str, n_results: int = 5) -> list[dict]:
    """Search the Pitchfork collection semantically."""
    _logs.debug(f'Semantically searching ...')
    query_embedding = _model.encode(query, convert_to_numpy=True).tolist()

    results = _collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        include=["metadatas", "distances"],
    )

    return [
        {
            "id":       results["ids"][0][i],
            "distance": round(results["distances"][0][i], 4),
            **meta,
        }
        for i, meta in enumerate(results["metadatas"][0])
    ]


def format_results(results: list[dict]) -> str:
    """Human-readable summary of search results."""
    _logs.debug(f'Formatting results ...')

    if not results:
        return "No results found."
    lines = []
    for result in results:
        bnm = "Best New Music" if result.get("best_new_music") else ""
        lines.append(
            f"[{result['score']}/10{bnm}] {result['artist'].title()} — {result['title'].title()} "
            f"({result['genres'] or 'genre unknown'}, {result['pub_date'][:4]})\n"
            f"  Author: {result['author']}  |  URL: {result['url']}\n"
            f"  Similarity distance: {result['distance']}"
        )
    return "\n\n".join(lines)


@tool
def pitchfork_search(query: str, n_results: int = 5) -> str:
    """
    Search Pitchfork album reviews using semantic similarity.

    Use this tool when the user asks about music albums, artists, genres,
    or wants recommendations based on descriptive criteria like mood,
    sound, or themes.

    Args:
        query: Natural language description of what to search for.
        n_results: Number of results to return (default 5).

    Returns:
        A formatted string of matching album reviews with scores and metadata.
    """
    _logs.debug(f'query: {query} \nn_results: {n_results}')
    return format_results(semantic_search(query, n_results=n_results))


# quick test
if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "rock music"
    print(f"Query: '{query}'\n")
    print(format_results(semantic_search(query, n_results=5)))