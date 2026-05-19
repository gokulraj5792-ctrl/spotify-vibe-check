def analyze_vibe(vibe_data):
    genres = vibe_data.get('genres', [])
    recent_tracks = vibe_data.get('recent_tracks', [])

    genre_counts = {}
    for genre in genres:
        genre_counts[genre] = genre_counts.get(genre, 0) + 1
            
    energy_score = 0
    chill_score = 0
    sad_score = 0
    happy_score = 0
    
    for genre, count in genre_counts.items():
        # Added Bollywood, Punjabi, and other Desi keywords based on your music!
        if any(word in genre for word in ['rock', 'metal', 'dance', 'house', 'edm', 'hip hop', 'trap', 'punk', 'drill', 'punjabi', 'bhangra', 'item', 'upbeat']):
            energy_score += count
        if any(word in genre for word in ['lo-fi', 'ambient', 'chill', 'acoustic', 'classical', 'jazz', 'sleep', 'indie', 'ghazal', 'sufi', 'lofi']):
            chill_score += count
        if any(word in genre for word in ['sad', 'melancholy', 'emo', 'doom', 'goth', 'heartbreak', 'dard', 'lonely', 'cry']):
            sad_score += count
        if any(word in genre for word in ['pop', 'disco', 'funk', 'upbeat', 'happy', 'party', 'bollywood', 'filmi', 'desi']):
            happy_score += count

    total_matched = energy_score + chill_score + sad_score + happy_score
    max_score = total_matched if total_matched > 0 else 1
    
    # Add a baseline so the radar chart is never completely empty 0.0
    if total_matched == 0:
        return {
            "vibe": "Exploring & Eclectic 🎧",
            "metrics": {
                "Energy Focus": 0.5,
                "Chill Focus": 0.5,
                "Melancholy Focus": 0.2,
                "Upbeat Focus": 0.5
            },
            "top_genres": []
        }
    
    if energy_score > chill_score and energy_score > sad_score:
        vibe = "Hype & Energetic 🔥"
    elif chill_score > energy_score and chill_score > happy_score:
        vibe = "Chill & Relaxed 🍃"
    elif sad_score > happy_score:
        vibe = "Melancholic & Deep 🌧️"
    elif happy_score > chill_score:
        vibe = "Upbeat & Pop ✨"
    else:
        vibe = "Eclectic & Balanced 🎭"
        
    return {
        "vibe": vibe,
        "metrics": {
            "Energy Focus": min((energy_score / max_score) + 0.1, 1.0),
            "Chill Focus": min((chill_score / max_score) + 0.1, 1.0),
            "Melancholy Focus": min((sad_score / max_score) + 0.1, 1.0),
            "Upbeat Focus": min((happy_score / max_score) + 0.1, 1.0)
        },
        "top_genres": sorted(genre_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    }
