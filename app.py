import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from spotify_api import get_auth_url, get_token_from_code, get_spotify_client, get_vibe_data
from mood_model import analyze_vibe

st.set_page_config(page_title="Spotify Vibe Check", page_icon="🎵", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;700;900&display=swap');

/* Apply modern font globally */
html, body, [class*="st-"], [class*="css"] {
    font-family: 'Montserrat', sans-serif !important;
}

/* Spotify Developer Theme Background */
.stApp {
    background-color: #2b0854; /* Deep purple background */
    background-image: 
        radial-gradient(circle at 20% 30%, #1ed760 15px, transparent 16px),
        radial-gradient(circle at 80% 40%, #ff007f 20px, transparent 21px),
        radial-gradient(circle at 40% 70%, #00ffff 10px, transparent 11px),
        radial-gradient(circle at 70% 80%, #ff8c00 25px, transparent 26px),
        radial-gradient(circle at 10% 80%, #9932cc 30px, transparent 31px),
        radial-gradient(circle at 90% 10%, #ff1493 12px, transparent 13px),
        radial-gradient(circle at 50% 20%, #ffd700 8px, transparent 9px),
        radial-gradient(circle at 30% 50%, rgba(255,255,255,0.8) 4px, transparent 5px),
        radial-gradient(circle at 60% 60%, rgba(255,255,255,0.8) 3px, transparent 4px),
        radial-gradient(circle at 80% 80%, rgba(255,255,255,0.8) 5px, transparent 6px);
    background-size: 150% 150%;
    animation: floatDots 30s ease-in-out infinite alternate;
    background-attachment: fixed;
}

@keyframes floatDots {
    0% { background-position: 0% 0%; }
    100% { background-position: 100% 100%; }
}

/* Transparent Header */
[data-testid="stHeader"] {
    background-color: transparent !important;
}

/* Glassmorphism Sidebar */
[data-testid="stSidebar"] {
    background-color: rgba(43, 8, 84, 0.6) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border-right: 1px solid rgba(255,255,255,0.05);
}

/* Glassmorphism Metric Cards */
[data-testid="metric-container"] {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 15px;
    padding: 20px;
    backdrop-filter: blur(10px);
    box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
}

/* Glassmorphism Album Containers */
div[data-testid="stVerticalBlock"] > div[style*="border"] {
    background: rgba(255, 255, 255, 0.05) !important;
    backdrop-filter: blur(10px) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 15px;
    box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

div[data-testid="stVerticalBlock"] > div[style*="border"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 8px 40px rgba(0, 255, 255, 0.2);
    border-color: rgba(0, 255, 255, 0.4) !important;
}

/* Beautiful Interactive Buttons */
button[kind="secondary"] {
    background-color: transparent !important;
    border: 2px solid rgba(255, 255, 255, 0.2) !important;
    color: white !important;
    border-radius: 50px !important;
    font-weight: 700 !important;
    padding: 10px 24px !important;
    transition: all 0.3s ease !important;
}

button[kind="secondary"]:hover {
    border-color: #00ffff !important;
    color: #00ffff !important;
    box-shadow: 0 0 20px rgba(0, 255, 255, 0.3) !important;
    transform: translateY(-2px) !important;
}

button[kind="secondary"]:active {
    transform: translateY(0px) !important;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# AUTHENTICATION LOGIC (Multi-User Web Flow)
# ---------------------------------------------------------

# 1. Check if user just returned from Spotify Login
if "code" in st.query_params:
    code = st.query_params["code"]
    try:
        token_info = get_token_from_code(code)
        st.session_state["token_info"] = token_info
        # Clear the URL so if they refresh, they don't re-submit the used code
        st.query_params.clear()
        st.rerun()
    except Exception as e:
        st.error(f"Failed to log in: {e}")

# 2. If not logged in, show the Hero Screen
if "token_info" not in st.session_state:
    st.markdown("<br><br><br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        st.markdown("<h1 style='text-align: center; color: #1ed760; font-size: 3.5rem; font-weight: 900;'>🎵 Spotify Vibe Check</h1>", unsafe_allow_html=True)
        st.markdown("<h3 style='text-align: center; color: white; margin-bottom: 40px;'>Analyze your recent listening history and discover your exact musical aesthetic.</h3>", unsafe_allow_html=True)
        
        auth_url = get_auth_url()
        # Create a beautiful cyan login button matching the developer site
        st.markdown(f'''
            <div style="display: flex; justify-content: center;">
                <a href="{auth_url}" target="_self" style="text-decoration:none;">
                    <div style="background-color:#00ffff; color:#181818; padding:18px 45px; text-align:center; 
                                font-size:20px; border-radius:50px; font-weight:900; 
                                box-shadow: 0 4px 20px rgba(0,255,255,0.3); transition: all 0.3s ease;">
                        Log In With Spotify
                    </div>
                </a>
            </div>
        ''', unsafe_allow_html=True)
    st.stop() # HALT execution until the user logs in


# ---------------------------------------------------------
# DASHBOARD LOGIC (Logged In)
# ---------------------------------------------------------

# -- Sidebar Setup --
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    
    time_range_options = {
        "Last 4 Weeks": "short_term",
        "Last 6 Months": "medium_term",
        "All Time": "long_term"
    }
    selected_label = st.selectbox("Vibe Time Range", options=list(time_range_options.keys()), index=0)
    selected_time_range = time_range_options[selected_label]
    
    st.write("")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        del st.session_state["token_info"]
        st.cache_data.clear()
        st.rerun()

st.title("🎵 Spotify Vibe Check")
st.markdown("Analyze your recent listening history and discover your current vibe.")

@st.cache_data(ttl=300)
def load_data(token_string, time_range):
    # We pass the token_string just so Streamlit caches data per-user!
    sp = get_spotify_client(st.session_state["token_info"])
    return get_vibe_data(sp, time_range=time_range)

try:
    with st.spinner(f"Connecting to Spotify... (Checking {selected_label})"):
        # The token string acts as a unique cache key for the current user
        data = load_data(st.session_state["token_info"]["access_token"], selected_time_range)
        
    if not data or not data['recent_tracks']:
        st.warning("No recent tracks found or couldn't connect to Spotify. Make sure your environment variables are set correctly.")
    else:
        vibe_result = analyze_vibe(data)
        metrics = vibe_result.get("metrics", {})
        
        # Hero Section
        st.subheader(f"Your Current Vibe: **{vibe_result['vibe']}**")
        col1, col2, col3, col4 = st.columns(4)
        
        col1.metric("Energy Focus", f"{metrics.get('Energy Focus', 0):.2f}", help="Score (0.0 to 1.0) showing how much your music focuses on loud, fast, and intense sounds like Rock, EDM, or Bhangra.")
        col2.metric("Chill Focus", f"{metrics.get('Chill Focus', 0):.2f}", help="Score (0.0 to 1.0) showing how much your music focuses on acoustic, calm, and relaxing sounds like Lo-Fi, Ghazal, or Ambient.")
        col3.metric("Melancholy Focus", f"{metrics.get('Melancholy Focus', 0):.2f}", help="Score (0.0 to 1.0) showing your tendency towards sad, emotional, or deep music.")
        col4.metric("Upbeat Focus", f"{metrics.get('Upbeat Focus', 0):.2f}", help="Score (0.0 to 1.0) representing happy, cheerful, and danceable Pop/Bollywood music.")
        
        st.divider()
        
        # Interactive Tabs
        tab1, tab2, tab3, tab4 = st.tabs(["🎛️ Vibe Dashboard", "🎧 Recent Jams", "📊 Genre Breakdown", "🌟 Top Artists"])
        
        with tab1:
            st.subheader("Vibe Radar")
            categories = ['Energy Focus', 'Chill Focus', 'Melancholy Focus', 'Upbeat Focus']
            r_values = [metrics.get('Energy Focus', 0), metrics.get('Chill Focus', 0), metrics.get('Melancholy Focus', 0), metrics.get('Upbeat Focus', 0)]
            
            r_values.append(r_values[0])
            categories_closed = categories + [categories[0]]
            
            fig = go.Figure(data=go.Scatterpolar(
              r=r_values,
              theta=categories_closed,
              fill='toself',
              fillcolor='rgba(29, 185, 84, 0.4)',
              line=dict(color='#1DB954', width=3),
              marker=dict(size=10, color='white', symbol='circle', line=dict(color='#1DB954', width=2)),
              hoverinfo='text',
              text=[f"<b>{cat}</b>: {val:.2f}" for cat, val in zip(categories_closed, r_values)]
            ))

            fig.update_layout(
              polar=dict(
                bgcolor='rgba(0,0,0,0)', 
                radialaxis=dict(
                    visible=True, 
                    range=[0, 1],
                    gridcolor='rgba(255, 255, 255, 0.2)',
                    linecolor='rgba(255, 255, 255, 0.2)',
                    tickfont=dict(color='rgba(255, 255, 255, 0.5)')
                ),
                angularaxis=dict(
                    gridcolor='rgba(255, 255, 255, 0.2)',
                    linecolor='rgba(255, 255, 255, 0.2)'
                )
              ),
              showlegend=False,
              paper_bgcolor='rgba(0,0,0,0)',
              plot_bgcolor='rgba(0,0,0,0)',
              font=dict(color='white', size=14),
              margin=dict(l=60, r=60, t=40, b=40),
              hovermode='closest'
            )
            
            st.plotly_chart(fig, use_container_width=True)

        with tab2:
            st.subheader("Your Recent Jams")
            tracks = data['recent_tracks'][:12] 
            
            cols = st.columns(4)
            for idx, track in enumerate(tracks):
                with cols[idx % 4]:
                    with st.container(border=True):
                        img_url = track.get('album_image') or "https://via.placeholder.com/300"
                        st.markdown(f"""
                        <div style="text-align: center; margin-bottom: 10px; overflow: hidden;">
                            <div style="overflow: hidden; border-radius: 10px; box-shadow: 0 8px 20px rgba(0,0,0,0.4);">
                                <img src="{img_url}" style="width: 100%; height: auto; display: block; transition: transform 0.3s ease;" 
                                     onmouseover="this.style.transform='scale(1.08)';"
                                     onmouseout="this.style.transform='scale(1)';">
                            </div>
                            <h4 style="margin: 12px 0 0 0; font-size: 16px; color: white; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="{track['name']}">{track['name']}</h4>
                            <p style="margin: 2px 0 8px 0; font-size: 13px; color: #1DB954; font-weight: 600;">{track['artist']}</p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        if track.get('preview_url'):
                            st.audio(track['preview_url'])
                        else:
                            st.caption("*(No audio preview available)*")
                    
        with tab3:
            st.subheader("Top Genres")
            top_genres = vibe_result.get("top_genres", [])
            if top_genres:
                genres_df = pd.DataFrame(top_genres, columns=["Genre", "Count"])
                fig_genres = px.pie(genres_df, values='Count', names='Genre', hole=0.4, 
                                    color_discrete_sequence=px.colors.sequential.Greens_r)
                fig_genres.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', 
                    plot_bgcolor='rgba(0,0,0,0)', 
                    font=dict(color='white')
                )
                fig_genres.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig_genres, use_container_width=True)
            else:
                st.info("Spotify hasn't assigned official genres to your recent music yet. Here is a breakdown of your most played artists instead!")
                
                # Extract artist names from recent tracks as a fallback Pie Chart
                artist_list = [track['artist'] for track in data.get('recent_tracks', [])]
                if artist_list:
                    from collections import Counter
                    artist_counts = Counter(artist_list).most_common(10)
                    fallback_df = pd.DataFrame(artist_counts, columns=["Artist", "Count"])
                    
                    fig_fallback = px.pie(fallback_df, values='Count', names='Artist', hole=0.4, 
                                        color_discrete_sequence=px.colors.sequential.Purples_r) # Use purple to distinguish from genres
                    fig_fallback.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', 
                        plot_bgcolor='rgba(0,0,0,0)', 
                        font=dict(color='white')
                    )
                    fig_fallback.update_traces(textposition='inside', textinfo='percent+label')
                    st.plotly_chart(fig_fallback, use_container_width=True)
                else:
                    st.warning("No music data found at all!")
                
        with tab4:
            st.subheader("Your Top Artists")
            top_artists = data.get('top_artists', [])[:12]
            if not top_artists:
                st.info("Not enough data to display Top Artists.")
            else:
                html_content = "<div style='display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px;'>"
                for artist in top_artists:
                    img_url = artist.get('image_url') or "https://via.placeholder.com/150"
                    html_content += f"""<div style="background: rgba(255,255,255,0.05); padding: 25px 15px; border-radius: 20px; text-align: center; border: 1px solid rgba(255,255,255,0.1); transition: all 0.3s ease; cursor: pointer; box-shadow: 0 4px 15px rgba(0,0,0,0.2);" onmouseover="this.style.transform='translateY(-8px)'; this.style.background='rgba(255,255,255,0.08)'; this.style.borderColor='rgba(0,255,255,0.4)';" onmouseout="this.style.transform='translateY(0)'; this.style.background='rgba(255,255,255,0.05)'; this.style.borderColor='rgba(255,255,255,0.1)';">
<img src="{img_url}" style="width: 130px; height: 130px; border-radius: 50%; object-fit: cover; box-shadow: 0 10px 25px rgba(0,0,0,0.5); margin-bottom: 15px;">
<h4 style="margin: 0; font-size: 18px; font-weight: 800; color: white; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="{artist['name']}">{artist['name']}</h4>
<p style="margin: 6px 0 0 0; font-size: 12px; color: rgba(255,255,255,0.6); line-height: 1.4;">{artist['genres']}</p>
</div>"""
                html_content += "</div>"
                st.markdown(html_content, unsafe_allow_html=True)
                
except Exception as e:
    st.error(f"An error occurred. Details: {e}")
