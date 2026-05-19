import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from spotipy.cache_handler import MemoryCacheHandler

SCOPE = "user-read-recently-played user-top-read"

def create_spotify_oauth():
    """Create a SpotifyOAuth instance that explicitly does NOT save to disk, 
    so multiple concurrent users don't overwrite each other's credentials."""
    return SpotifyOAuth(
        scope=SCOPE,
        cache_handler=MemoryCacheHandler(),
        show_dialog=True # Forces the Spotify login screen to appear, useful for switching accounts
    )

def get_auth_url():
    return create_spotify_oauth().get_authorize_url()

def get_token_from_code(code):
    return create_spotify_oauth().get_access_token(code)

def get_spotify_client(token_info):
    # Increase the timeout to 20 seconds to prevent Read timed out errors during Fallback searches
    return spotipy.Spotify(auth=token_info['access_token'], requests_timeout=20)

def get_vibe_data(sp, time_range='short_term'):
    # 1. Fetch recent tracks for display
    recent_results = sp.current_user_recently_played(limit=30)
    recent_tracks = []
    unique_artist_names = set() # To keep track of artists for our fallback search
    
    for item in recent_results.get('items', []):
        track = item['track']
        album_image = track['album']['images'][0]['url'] if track['album']['images'] else None
        
        artist_name = track['artists'][0]['name']
        unique_artist_names.add(artist_name)
        
        # Avoid duplicate tracks in the display list
        if not any(t['name'] == track['name'] for t in recent_tracks):
            recent_tracks.append({
                'name': track['name'],
                'artist': artist_name,
                'album_image': album_image,
                'preview_url': track['preview_url']
            })
        
    # 2. Fetch top artists to analyze genres. 
    genres = []
    top_artists_data = []
    
    top_artists = sp.current_user_top_artists(limit=50, time_range=time_range)
    items = top_artists.get('items', [])
        
    # Fallback to long_term if the selected one is empty
    if not items and time_range != 'long_term':
        fallback = sp.current_user_top_artists(limit=50, time_range='long_term')
        items = fallback.get('items', [])
        
    for artist in items:
        artist_genres = artist.get('genres', [])
        genres.extend(artist_genres)
        image_url = artist['images'][0]['url'] if artist.get('images') else None
        top_artists_data.append({
            'name': artist['name'],
            'image_url': image_url,
            'genres': ", ".join(artist_genres[:3]) # Show up to 3 genres
        })
        
    # 3. THE ULTIMATE FALLBACK: If Top Artists is STILL empty (e.g., new account),
    # or if none of the top artists had genre tags attached to them!
    if not genres:
        # REDUCED SEARCH LIMIT from 15 to 5 to prevent timeouts!
        for artist_name in list(unique_artist_names)[:5]: 
            try:
                search_results = sp.search(q=artist_name, type='artist', limit=1)
                found_artists = search_results.get('artists', {}).get('items', [])
                if found_artists:
                    artist = found_artists[0]
                    artist_genres = artist.get('genres', [])
                    genres.extend(artist_genres)
                    
                    # Populate top_artists_data so the 4th tab isn't empty!
                    image_url = artist['images'][0]['url'] if artist.get('images') else None
                    # Only add to top_artists if we found an image and name to avoid duplicate/ugly UI
                    if artist['name'] not in [a['name'] for a in top_artists_data]:
                        top_artists_data.append({
                            'name': artist['name'],
                            'image_url': image_url,
                            'genres': ", ".join(artist_genres[:3])
                        })
            except Exception:
                pass # Ignore search errors

    return {
        "recent_tracks": recent_tracks,
        "genres": genres,
        "top_artists": top_artists_data
    }
