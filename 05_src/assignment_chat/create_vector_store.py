import json
from pathlib import Path
from tqdm import tqdm
import chromadb
from sentence_transformers import SentenceTransformer
from utils.logger import get_logger

_logs = get_logger(__name__)


JSONL_DIR       = Path("../documents/")
CHROMA_DIR      = "./chromadb_data"
COLLECTION_NAME = "pitchfork"
EMBED_MODEL     = "all-MiniLM-L6-v2"
BATCH_SIZE      = 128
MAX_CONTENT     = 1500


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def index_by_reviewid(rows: list[dict], key: str) -> dict[int, list]:
    out: dict[int, list] = {}
    for row in rows:
        rid = row["reviewid"]
        value = row[key]
        if value is not None:
            out.setdefault(rid, []).append(value)
    return out


_logs.info("Loading JSONL files ...")
reviews  = load_jsonl(JSONL_DIR / "pitchfork_reviews.jsonl")
contents = index_by_reviewid(load_jsonl(JSONL_DIR / "pitchfork_content.jsonl"), "content")
genres   = index_by_reviewid(load_jsonl(JSONL_DIR / "pitchfork_genres.jsonl"),  "genre")
labels   = index_by_reviewid(load_jsonl(JSONL_DIR / "pitchfork_labels.jsonl"),  "label")
years    = index_by_reviewid(load_jsonl(JSONL_DIR / "pitchfork_years.jsonl"),   "year")
artists  = index_by_reviewid(load_jsonl(JSONL_DIR / "pitchfork_artists.jsonl"), "artist")


_logs.info("Flattening data ...")
records = []
seen_ids = set()

for review in reviews:
    rid = review["reviewid"]

    # deduplicate
    if rid in seen_ids:
        continue
    seen_ids.add(rid)

    content_text = " ".join(contents.get(rid, [""])).strip()
    genre_list   = genres.get(rid,  [])
    label_list   = labels.get(rid,  [])
    year_list    = years.get(rid,   [])

    # Text to embed — not stored in ChromaDB, only used to compute the vector
    embed_text = (
        f"Artist: {review['artist']}. "
        f"Album: {review['title']}. "
        f"Score: {review['score']}. "
        f"Genres: {', '.join(genre_list) or 'unknown'}. "
        f"Labels: {', '.join(str(l) for l in label_list) or 'unknown'}. "
        f"Year: {', '.join(str(y) for y in year_list) or 'unknown'}. "
        f"Review: {content_text[:MAX_CONTENT]}"
    )

    # Only metadata is persisted in ChromaDB to respect requirement of no more than 40MB per file
    metadata = {
        "reviewid":       rid,
        "title":          review["title"] or "",
        "artist":         review["artist"] or "",
        "score":          float(review["score"]) if review["score"] is not None else -1.0,
        "best_new_music": int(review["best_new_music"]),
        "author":         review["author"] or "",
        "pub_date":       review["pub_date"] or "",
        "pub_year":       int(review["pub_year"]) if review["pub_year"] else 0,
        "url":            review["url"] or "",
        "genres":         ", ".join(genre_list),
        "labels":         ", ".join(str(l) for l in label_list),
        "years":          ", ".join(str(y) for y in year_list),
    }

    records.append({
        "id":       str(rid),
        "text":     embed_text,
        "metadata": metadata,
    })

_logs.info(f"{len(records)} records ready to embed")


_logs.info(f"Connecting to ChromaDB at '{CHROMA_DIR}'...")
client = chromadb.PersistentClient(path=CHROMA_DIR)

existing = [c.name for c in client.list_collections()]
if COLLECTION_NAME in existing:
    _logs.info(f"Dropping existing '{COLLECTION_NAME}' collection")
    client.delete_collection(COLLECTION_NAME)

collection = client.create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"},
)

_logs.info(f"Loading embedding model '{EMBED_MODEL}'...")
model = SentenceTransformer(EMBED_MODEL)

_logs.info(f"Ingesting into ChromaDB (batch size={BATCH_SIZE})...")
for i in tqdm(range(0, len(records), BATCH_SIZE)):
    batch = records[i : i + BATCH_SIZE]
    texts = [r["text"] for r in batch]

    embeddings = model.encode(texts, convert_to_numpy=True).tolist()

    collection.add(
        ids        = [r["id"]       for r in batch],
        embeddings = embeddings,
        metadatas  = [r["metadata"] for r in batch],
    )

_logs.info(f"\n{collection.count()} documents indexed in '{CHROMA_DIR}'")
