from langchain.tools import tool
import json
import requests
from urllib.parse import quote
from utils.logger import get_logger

_logs = get_logger(__name__)


@tool
def get_lyrics(artist: str, title:str) -> str | None:
    """
    Fetch the lyrics of a song from the lyrics.ovh public API.

    Use this tool when the user asks for the lyrics of a specific song,
    or when you need the lyrics to answer a question about what a song
    is about, its themes, or its mood.

    Args:
        artist: Name of the performing artist.
                Spaces and special characters are URL-encoded automatically.
        title:  Title of the song.
                Spaces and special characters are URL-encoded automatically.

    Returns:
        The full lyrics as a single string with newline-separated lines,
        or None if the song is not found in the lyrics.ovh database.
    """
    artist = quote(artist)
    title = quote(title)

    _logs.debug(f'Getting lyrics for {artist} {title}')
    url = f"https://api.lyrics.ovh/v1/{artist}/{title}"

    response = requests.get(url)
    resp_dict = json.loads(response.text)
    lyrics = resp_dict.get("lyrics")
    _logs.debug(f'Lyrics are:\n {lyrics}')

    return lyrics

# quick test
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python tools_lyrics.py <artist> <title>")
        print('Example: python tools_lyrics.py "Roxette" "Spending My Time"')
        sys.exit(1)

    artist = sys.argv[1]
    title  = sys.argv[2]

    # .invoke() is needed because @tool wraps the function
    lyrics = get_lyrics.invoke({"artist": artist, "title": title})

    if lyrics:
        print(lyrics)
    else:
        print(f"No lyrics found for {artist} {title}")