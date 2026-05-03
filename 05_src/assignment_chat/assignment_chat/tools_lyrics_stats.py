import re
from collections import Counter
from langchain_core.tools import tool
from utils.logger import get_logger

_logs = get_logger(__name__)

TOP_N_WORDS = 5

STOPWORDS = {
    "i", "me", "my", "we", "our", "you", "your", "he", "him", "his", "she",
    "her", "it", "its", "they", "them", "their", "what", "which", "who", "this",
    "that", "these", "those", "am", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "a", "an", "the", "and",
    "but", "if", "or", "because", "as", "of", "at", "by", "for", "with", "about",
    "into", "through", "before", "after", "to", "from", "up", "down", "in", "out",
    "on", "off", "over", "under", "again", "then", "here", "there", "when",
    "where", "why", "how", "all", "any", "both", "each", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so",
    "than", "too", "very", "can", "will", "just", "don", "should", "now",
    "ll", "re", "ve", "s", "t", "m", "d",
}


@tool
def get_lyrics_stats(lyrics: str, artist: str = "", title: str = "") -> str:
    """
    Compute statistics for a song's lyrics.

    Use this tool after get_lyrics to analyse the lyrics of a song.
    Returns word count and most frequent non-stopword words.

    Args:
        lyrics: The full lyrics string (e.g. returned by get_lyrics).
        artist: Optional artist name.
        title:  Optional song title.

    Returns:
        A formatted string summarising the lyric statistics.
    """
    _logs.debug(f"Computing lyrics stats for {artist} - {title}")

    if not lyrics or not lyrics.strip():
        return "Could not compute stats: no lyrics provided."

    words = re.findall(r"[a-zA-Z]+", lyrics.lower())
    if not words:
        return "Could not compute stats: no words found."

    word_count    = len(words)
    content_words = [w for w in words if w not in STOPWORDS]
    top_words     = Counter(content_words).most_common(TOP_N_WORDS)

    header = f"{artist.title()} — {title.title()}" if artist and title else "Lyrics Stats"
    top    = ", ".join(f"{w} ({c})" for w, c in top_words)

    return (
        f"{header}\n"
        f"Word count: {word_count}\n"
        f"Top words:  {top}"
    )


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print('Usage: python tools_lyrics_stats.py "<artist>" "<title>"')
        print('Example: python tools_lyrics_stats.py "Roxette" "Spending My Time"')
        sys.exit(1)

    from assignment_chat.tools_lyrics import get_lyrics

    artist = sys.argv[1]
    title  = sys.argv[2]

    lyrics = get_lyrics.invoke({"artist": artist, "title": title})
    if not lyrics:
        print(f"No lyrics found for {artist} {title}")
        sys.exit(1)

    print(get_lyrics_stats.invoke({"lyrics": lyrics, "artist": artist, "title": title}))