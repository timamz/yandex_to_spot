# Yandex Music to Spotify Transfer

Transfer all your liked tracks from Yandex Music to Spotify.

## How it works

1. Fetches all liked tracks from your Yandex Music account
2. Searches for each track on Spotify (two-pass: exact match, then fuzzy)
3. Adds all found tracks to your Spotify liked songs
4. Reports any tracks that couldn't be found on Spotify

## Prerequisites

- Python 3.10+
- A [Yandex Music](https://music.yandex.ru/) account with liked tracks
- A [Spotify](https://www.spotify.com/) account
- Spotify Developer credentials (see below)

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/timamz/yandex_to_spot.git
cd yandex_to_spot
```

### 2. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Get your Yandex Music token

1. Go to https://oauth.yandex.ru/authorize?response_type=token&client_id=23cabbbdc6cd418abb4b39c32c41195d
2. Log in with your Yandex account and authorize the app
3. After redirect, copy the token from the URL (the `access_token` parameter)

### 4. Get your Spotify API credentials

1. Go to the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Click **Create App**
3. Fill in a name and description (anything works)
4. Set the **Redirect URI** to `http://127.0.0.1:8888/callback`
5. Check **Web API** under "Which API/SDKs are you planning to use?"
6. Save, then copy the **Client ID** and **Client Secret** from the app settings

### 5. Export environment variables

```bash
export YANDEX_MUSIC_TOKEN='your-yandex-token'
export SPOTIPY_CLIENT_ID='your-spotify-client-id'
export SPOTIPY_CLIENT_SECRET='your-spotify-client-secret'
export SPOTIPY_REDIRECT_URI='http://127.0.0.1:8888/callback'
```

## Usage

### Full transfer (search + add)

```bash
python transfer_yandex_to_spotify.py
```

On the first run, Spotify will open a browser window asking you to authorize the app. After authorizing, it will redirect to `127.0.0.1:8888/callback` -- paste the full redirect URL back into the terminal when prompted.

The script will:
- Fetch all your Yandex Music liked tracks
- Search for each one on Spotify
- Cache the search results to `spotify_search_cache.json`
- Add all found tracks to your Spotify liked songs
- Save any tracks not found to `not_found_tracks.txt`

### Add only (use cached search results)

If the script was interrupted during the add phase, or you want to re-add without re-searching:

```bash
python transfer_yandex_to_spotify.py --add
```

This reads from `spotify_search_cache.json` and adds the tracks to Spotify.

## Rate limits

The script handles Spotify's rate limits automatically. If it hits a 429 response, it will wait and retry. A small delay (0.3s) is added between search requests to avoid hitting limits in the first place.

## Output files

| File | Description |
|---|---|
| `spotify_search_cache.json` | Cached search results (Spotify track IDs + not-found list) |
| `not_found_tracks.txt` | List of tracks that couldn't be matched on Spotify |

## License

MIT
