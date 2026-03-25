"""
Transfer liked tracks from Yandex Music to Spotify.

Prerequisites:
    pip install yandex-music spotipy

Usage:
    export YANDEX_MUSIC_TOKEN='your-yandex-token'
    export SPOTIPY_CLIENT_ID='your-spotify-client-id'
    export SPOTIPY_CLIENT_SECRET='your-spotify-client-secret'
    export SPOTIPY_REDIRECT_URI='http://127.0.0.1:8888/callback'

    python transfer_yandex_to_spotify.py           # full run
    python transfer_yandex_to_spotify.py --add     # skip search, use cached results
"""

import json
import os
import sys
import time
from pathlib import Path

import spotipy
from spotipy.oauth2 import SpotifyOAuth
from yandex_music import Client

CACHE_FILE = Path(__file__).parent / "spotify_search_cache.json"


def get_yandex_liked_tracks(token: str) -> list[dict[str, str]]:
    """Fetch all liked tracks from Yandex Music."""
    client = Client(token).init()
    liked = client.users_likes_tracks()

    if not liked:
        print("No liked tracks found in Yandex Music.")
        return []

    print(f"Found {len(liked)} liked tracks in Yandex Music. Fetching details...")

    tracks: list[dict[str, str]] = []
    track_ids = [t.track_id for t in liked]

    batch_size = 100
    for i in range(0, len(track_ids), batch_size):
        batch = track_ids[i : i + batch_size]
        full_tracks = client.tracks(batch)
        for track in full_tracks:
            artist = ", ".join(a.name for a in track.artists) if track.artists else "Unknown"
            tracks.append({"title": track.title or "Unknown", "artist": artist})
        print(f"  Fetched {min(i + batch_size, len(track_ids))}/{len(track_ids)}")

    return tracks


def search_spotify_track(sp: spotipy.Spotify, title: str, artist: str) -> str | None:
    """Search for a track on Spotify. Returns track ID or None."""
    query = f"track:{title} artist:{artist}"
    results = sp.search(q=query, type="track", limit=1)
    items = results["tracks"]["items"]
    if items:
        return items[0]["id"]

    query = f"{title} {artist}"
    results = sp.search(q=query, type="track", limit=1)
    items = results["tracks"]["items"]
    if items:
        return items[0]["id"]

    return None


def search_phase(yandex_token: str) -> dict:
    """Search Spotify for all Yandex liked tracks. Saves results to cache."""
    ym_tracks = get_yandex_liked_tracks(yandex_token)
    if not ym_tracks:
        return {"found_ids": [], "not_found": []}

    sp = spotipy.Spotify(
        auth_manager=SpotifyOAuth(scope="user-library-modify user-library-read")
    )

    found_ids: list[str] = []
    not_found: list[dict[str, str]] = []

    for i, track in enumerate(ym_tracks, 1):
        title, artist = track["title"], track["artist"]
        print(f"[{i}/{len(ym_tracks)}] Searching: {artist} — {title}...", end=" ", flush=True)

        try:
            spotify_id = search_spotify_track(sp, title, artist)
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 429:
                retry_after = int(e.headers.get("Retry-After", 30))
                print(f"\nRate limited. Waiting {retry_after}s...", flush=True)
                time.sleep(retry_after + 1)
                spotify_id = search_spotify_track(sp, title, artist)
            else:
                raise

        if spotify_id:
            found_ids.append(spotify_id)
            print("OK")
        else:
            not_found.append(track)
            print("NOT FOUND")

        # Slow down to avoid rate limits
        time.sleep(0.3)

    result = {"found_ids": found_ids, "not_found": not_found}

    # Cache results
    with open(CACHE_FILE, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\nSearch results cached to {CACHE_FILE}")

    return result


def add_phase(result: dict) -> None:
    """Add found tracks to Spotify liked songs."""
    found_ids = result["found_ids"]
    not_found = result["not_found"]

    if not found_ids:
        print("No tracks to add.")
        return

    sp = spotipy.Spotify(
        auth_manager=SpotifyOAuth(scope="user-library-modify user-library-read")
    )

    print(f"Adding {len(found_ids)} tracks to Spotify liked songs...")

    batch_size = 20
    for i in range(0, len(found_ids), batch_size):
        batch = found_ids[i : i + batch_size]
        try:
            sp.current_user_saved_tracks_add(tracks=batch)
        except spotipy.exceptions.SpotifyException as e:
            if e.http_status == 429:
                retry_after = int(e.headers.get("Retry-After", 30))
                print(f"\nRate limited. Waiting {retry_after}s...", flush=True)
                time.sleep(retry_after + 1)
                sp.current_user_saved_tracks_add(tracks=batch)
            else:
                raise
        print(f"  Added {min(i + batch_size, len(found_ids))}/{len(found_ids)}")
        time.sleep(1)

    print(f"\nDone! {len(found_ids)} tracks added to Spotify.")

    if not_found:
        print(f"\n{len(not_found)} tracks not found on Spotify:")
        for t in not_found:
            print(f"  - {t['artist']} — {t['title']}")
        with open("not_found_tracks.txt", "w") as f:
            for t in not_found:
                f.write(f"{t['artist']} — {t['title']}\n")
        print("\nNot-found list saved to not_found_tracks.txt")


def main() -> None:
    add_only = "--add" in sys.argv

    if add_only:
        if not CACHE_FILE.exists():
            print(f"Error: No cache file found at {CACHE_FILE}. Run without --add first.")
            sys.exit(1)
        with open(CACHE_FILE) as f:
            result = json.load(f)
        print(f"Loaded {len(result['found_ids'])} tracks from cache.")
        add_phase(result)
        return

    yandex_token = os.environ.get("YANDEX_MUSIC_TOKEN")
    if not yandex_token:
        print("Error: Set YANDEX_MUSIC_TOKEN environment variable.")
        sys.exit(1)

    for var in ("SPOTIPY_CLIENT_ID", "SPOTIPY_CLIENT_SECRET", "SPOTIPY_REDIRECT_URI"):
        if not os.environ.get(var):
            print(f"Error: Set {var} environment variable.")
            sys.exit(1)

    result = search_phase(yandex_token)
    add_phase(result)


if __name__ == "__main__":
    main()
