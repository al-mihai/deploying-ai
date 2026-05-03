# Assignment Chat Implementation

## Overview

This assignment chat application establishes a connection with OpenAI's chat API via the gateway at our disposal for the microcredential, using a local Gradio interface. It implements a friendly AI assistant and music expert. It used as a starting point `deploying-ai` repo examples such as `animals_chat`, `simple_chat`, `course_chat` and the Pitchfork dataset in JSONL format, used during the course.

## File hierarchy description

```
├── app.py                          # Gradio chat UI entrypoint which connects the LangGraph agent to a web interface
├── assignement_chat/               # Core chatbot package
│   ├── main.py                     # LangGraph agent setup: chat model, tool binding, and graph builder
│   ├── prompts.py                  # System prompt defining assistant role, tool usage rules, and restricted topics
│   ├── tools_lyrics.py             # `get_lyrics` tool — fetches song lyrics from the lyrics.ovh API
│   ├── tools_lyrics_stats.py       # `get_lyrics_stats` tool — Compute statistics (word count, top words) for a song's lyrics.
│   └── tools_semantic_search.py    # `pitchfork_search` tool — semantic search over the Pitchfork ChromaDB collection
├── chromadb_data/                  # Persistent vector store (created by create_vector_store.py)
│   ├── chroma.sqlite3              # ChromaDB metadata, ids, and collection info
│   └── 6ecbd6ac-bfe7-481a-88a6-5caf4e24dad2/  # Per-collection vector index files
├── create_vector_store.py          # One-off ingest script — flattens Pitchfork JSONL files and builds the ChromaDB index
├── __init__.py                     # Marks the project root as a Python package
├── README.md                       # Project documentation, setup instructions, and usage notes
└── utils/
    └── logger.py                   # Shared logging configuration used across modules
```

## AI assistant interaction highlights

The AI assistant is built on an OpenAI gpt-4o-mini model assisted by 3 tools:

- `get_lyrics` tool — calls the lyrics.ovh API and gets the lyrics of a song for an artist;
- `get_lyrics_stats` tool — computes word count and top words for a song's lyrics;
- `pitchfork_search` tool — implements the semantic search over the Pitchfork ChromaDB collection.

The behavior of the AI assistant is clearly described in the System prompt defining its role.

Guardrails and restricted subjects are defined there as well, as per the assignment requirements.

### Example of chat interaction triggering the use of the tools

_Can you list some hits from Roxette band?_

[no tool use, use of model's general knowledge]

_Can you provide the lyrics for song number 2?_

[use of `get_lyrics` tool after model figures out the name of the 2nd song from the Roxette hit list]

_What words are most used in this song?_

[use of `get_lyrics_stats` tool to return frequent words]

_Can you recommend similar songs?_

[use of `pitchfork_search` tool to return some recommandations]

## Documenting main decisions related to the implementation

Most of the decisions were driven by the lack of time to complete the assignment. As such, they are rather simple (not elaborate) decisions trying to respect assignment requirements.

### Dataset to be used

Decided to use Pitchfork dataset as already available, known and relatively small size.

### ChromaDB indexed data

This part had a couple of iterations as an initial load of the review documents themselves generated files greater than the requirements limit of 40MB.

- Decided to not upload the review documents into ChromaDB, to keep data files under 40MB.
- Only metadata and a small part of the review content was transformed to embeddings. No chunking, because just metadata embedding is enough for a very basic semantic-based recommandation engine, which is how I wanted to use this in the assignment.
- Opted for a local model for embeddings, following complaints on the microcredential Slack where colleagues shared that they exhausted their OpenAI quota. As I started working on the assignment in the last 2 days, I could not afford to exhaust my quota or to wait for the reset the next day.

### API to be used

Chose lyrics.ovh API because:

- related to the music domain and could relate it to the chosen Pitchfork dataset as well
- very simple to use, no authentication

### Function to use as a tool to be used

Having the song's lyrics, it is only natural to compute very basic metrics like word count and top N words.

### No eval or test suite

It was not required for the assignment.

## Command line

### Initial ChromaDB load

```
python create_vector_store.py
```

#### Prerequisites

Presence of Pitchfork JSONL files in `/deploying-ai/05_src/documents` following previous course lab activities.

#### Expected log

```
2026-05-03 14:15:11,604, create_vector_store.py, 39, INFO, Loading JSONL files ...
2026-05-03 14:15:14,376, create_vector_store.py, 48, INFO, Flattening data ...
2026-05-03 14:15:15,123, create_vector_store.py, 98, INFO, 18389 records ready to embed
2026-05-03 14:15:15,123, create_vector_store.py, 101, INFO, Connecting to ChromaDB at './chromadb_data'...
2026-05-03 14:15:15,753, create_vector_store.py, 114, INFO, Loading embedding model 'all-MiniLM-L6-v2'...
2026-05-03 14:15:18,568, create_vector_store.py, 117, INFO, Ingesting into ChromaDB (batch size=128)...
100%|███████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 144/144 [16:20<00:00,  6.81s/it]
2026-05-03 14:31:39,174, create_vector_store.py, 130, INFO,
18389 documents indexed in './chromadb_data'
```

### Quick test of `get_lyrics` tool

```
python -m assignment_chat.tools_lyrics "Roxette" "Spending My Time"
```

### Quick test of `get_lyrics_stats` tool

```
python -m assignment_chat.tools_lyrics_stats "Roxette" "Spending My Time"
```

### Quick test of `pitchfork_search` tool

```
python -m assignment_chat.tools_semantic_search "rock music"
```
