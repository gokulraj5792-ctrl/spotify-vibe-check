import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import json

scope = "user-read-recently-played user-top-read"
sp_oauth = SpotifyOAuth(scope=scope, open_browser=False, cache_path=".spotipyoauthcache")
sp = spotipy.Spotify(auth_manager=sp_oauth)

try:
    print("Fetching short_term...")
    top_short = sp.current_user_top_artists(limit=5, time_range='short_term')
    print("Short term items count:", len(top_short.get('items', [])))
    for a in top_short.get('items', []):
        print(f" - {a['name']}: {a.get('genres')}")

    print("\nFetching long_term...")
    top_long = sp.current_user_top_artists(limit=5, time_range='long_term')
    print("Long term items count:", len(top_long.get('items', [])))
    for a in top_long.get('items', []):
        print(f" - {a['name']}: {a.get('genres')}")

except Exception as e:
    print("Error:", e)
