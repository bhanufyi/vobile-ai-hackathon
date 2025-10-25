"""
Simple Streamlit App - Player Identification Only
Test milestone: Upload photo and identify players
"""

import os
import sys
import tempfile
from pathlib import Path

import streamlit as st
from PIL import Image

# Add src directory to Python path
sys.path.append(str(Path(__file__).parent.parent))

from vision.player_identifier import PlayerIdentifier
from vision.game_state_analyzer import GameStateAnalyzer
from data.player_manager import PlayerDataManager
from data.commentary_storage import CommentaryStorage
from api.espn_client import ESPNClient

# Page configuration
st.set_page_config(
    page_title="Player Identification Test",
    page_icon="🏈",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(90deg, #00274C, #FFCB05);
        color: white;
        margin-bottom: 2rem;
        border-radius: 10px;
    }
    
    .player-card {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border-left: 3px solid #1f77b4;
    }
    
    .error-message {
        background-color: #ffe6e6;
        padding: 1rem;
        border-radius: 8px;
        border-left: 3px solid #ff4444;
        color: #cc0000;
    }
    
    .success-message {
        background-color: #e6ffe6;
        padding: 1rem;
        border-radius: 8px;
        border-left: 3px solid #44ff44;
        color: #006600;
    }
</style>
""", unsafe_allow_html=True)

def initialize_components():
    """Initialize enhanced components with game state detection and commentary"""
    try:
        anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        
        if not anthropic_key:
            st.error("❌ ANTHROPIC_API_KEY not found in environment variables")
            return None, None, None, None, None
        
        # Initialize components
        player_identifier = PlayerIdentifier(anthropic_key)
        game_state_analyzer = GameStateAnalyzer(anthropic_key)
        player_manager = PlayerDataManager()
        commentary_storage = CommentaryStorage()
        espn_client = ESPNClient()
        
        return player_identifier, game_state_analyzer, player_manager, commentary_storage, espn_client
        
    except Exception as e:
        st.error(f"❌ Error initializing components: {e}")
        return None, None, None, None, None

def display_header():
    """Display the header"""
    st.markdown("""
    <div class="main-header">
        <h1>🏈 College Football Photo Context Analyzer</h1>
        <p>Upload a Michigan vs Ohio State photo to identify players and get game context</p>
    </div>
    """, unsafe_allow_html=True)

def process_uploaded_image(uploaded_file):
    """Process uploaded image and return temporary file path"""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            return tmp_file.name
    except Exception as e:
        st.error(f"Error processing uploaded image: {e}")
        return None

def display_identification_results(result):
    """Display player identification results"""
    
    if result.get("error"):
        st.error(f"**Error:** {result['error']}")
        return
    
    # Identified players
    identified = result.get("identified_players", [])
    if identified:
        st.subheader("🎯 Players Successfully Identified:")
        
        for player in identified:
            confidence = player.get("confidence", "unknown")
            confidence_emoji = {
                "high": "🟢",
                "medium": "🟡", 
                "low": "🔴"
            }.get(confidence, "⚪")
            
            # Use Streamlit components instead of raw HTML
            with st.container():
                st.markdown(f"### 🏈 #{player.get('jersey_number', 'N/A')} {player.get('name', 'Unknown')}")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Team:** {player.get('team', 'N/A')}")
                    st.write(f"**Position:** {player.get('position', 'N/A')}")
                with col2:
                    st.write(f"**Confidence:** {confidence_emoji} {confidence}")
                    st.write(f"**Action:** {player.get('action', 'N/A')}")
                
                if player.get('visual_evidence'):
                    st.write(f"**Evidence:** {player.get('visual_evidence', 'N/A')}")
                
                st.markdown("---")
    
    # Unidentified players
    unidentified = result.get("unidentified_players", [])
    if unidentified:
        st.subheader("👤 Additional Players Visible:")
        
        for i, player in enumerate(unidentified, 1):
            with st.container():
                st.markdown(f"#### Player {i} ({player.get('team', 'Unknown Team')})")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Estimated Position:** {player.get('estimated_position', 'Unknown')}")
                    st.write(f"**Description:** {player.get('description', 'N/A')}")
                with col2:
                    st.write(f"**Reason not identified:** {player.get('reason', 'N/A')}")
                    st.write(f"**Location:** {player.get('location', 'N/A')}")
                
                st.markdown("---")
    
    # Scene analysis
    scene = result.get("scene_analysis", {})
    if scene:
        st.subheader("📈 Scene Analysis")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Play Type", scene.get('play_type', 'Unknown'))
            st.metric("Formation", scene.get('formation', 'Unknown'))
            if scene.get('field_position'):
                st.metric("Field Position", scene.get('field_position', 'Unknown'))
        
        with col2:
            if scene.get('game_situation'):
                st.metric("Game Situation", scene.get('game_situation', 'Unknown'))
            if scene.get('action'):
                st.write(f"**Action:** {scene.get('action', 'Unknown')}")
            if scene.get('key_matchups'):
                st.write(f"**Key Matchups:** {', '.join(scene.get('key_matchups', []))}")
    
    # Show summary stats
    st.subheader("📊 Analysis Summary")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Players Identified", len(identified))
    with col2:
        st.metric("Total Players Visible", len(identified) + len(unidentified))
    with col3:
        success_rate = len(identified) / max(1, len(identified) + len(unidentified)) * 100
        st.metric("Success Rate", f"{success_rate:.0f}%")

def display_game_state_results(game_state):
    """Display game state analysis results"""
    
    if game_state.get("error"):
        st.error(f"**Game State Error:** {game_state['error']}")
        return
    
    st.subheader("⏰ Game State Analysis")
    
    # Timing information
    timing = game_state.get("timing", {})
    if timing.get("quarter") != "unknown" or timing.get("clock") != "unknown":
        col1, col2 = st.columns(2)
        with col1:
            quarter = timing.get("quarter", "Unknown")
            confidence = timing.get("confidence", "low")
            confidence_emoji = {"high": "🟢", "medium": "🟡", "low": "🔴"}.get(confidence, "⚪")
            st.metric("Quarter", f"Q{quarter}")
            st.write(f"**Confidence:** {confidence_emoji} {confidence}")
        with col2:
            clock = timing.get("clock", "Unknown")
            st.metric("Time Remaining", clock)
            if timing.get("evidence"):
                st.write(f"**Evidence:** {timing.get('evidence')}")
    
    # Score information
    score = game_state.get("score", {})
    if score.get("home_score") != "unknown" or score.get("away_score") != "unknown":
        st.subheader("📊 Current Score")
        
        col1, col2 = st.columns(2)
        with col1:
            home_team = score.get("home_team", "Home")
            home_score = score.get("home_score", "?")
            st.metric(home_team, home_score)
        with col2:
            away_team = score.get("away_team", "Away") 
            away_score = score.get("away_score", "?")
            st.metric(away_team, away_score)
        
        if score.get("evidence"):
            st.write(f"**Score Evidence:** {score.get('evidence')}")
    
    # Field position and game situation
    field_pos = game_state.get("field_position", {})
    game_sit = game_state.get("game_situation", {})
    
    if field_pos or game_sit:
        st.subheader("🏟️ Field Position & Situation")
        
        col1, col2 = st.columns(2)
        with col1:
            if field_pos.get("yard_line") != "unknown":
                st.write(f"**Yard Line:** {field_pos.get('yard_line')}")
            if field_pos.get("field_side") != "unknown":
                st.write(f"**Field Side:** {field_pos.get('field_side')}")
            if field_pos.get("red_zone"):
                st.write("**🔴 RED ZONE**")
        
        with col2:
            if game_sit.get("down") != "unknown":
                st.write(f"**Down:** {game_sit.get('down')}")
            if game_sit.get("distance") != "unknown":
                st.write(f"**Distance:** {game_sit.get('distance')} yards")
            if game_sit.get("possession") != "unknown":
                st.write(f"**Possession:** {game_sit.get('possession')}")

def display_commentary_context(commentary_context):
    """Display commentary context results"""
    
    if not commentary_context or commentary_context.get("error"):
        st.warning("📡 No commentary context available")
        return
    
    st.subheader("📡 Game Commentary Context")
    
    # Current game state at the moment
    current_score = commentary_context.get("current_score", {})
    if current_score:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Score at This Moment", f"{current_score.get('home', 0)} - {current_score.get('away', 0)}")
        with col2:
            st.metric("Total Plays Until Now", commentary_context.get("total_plays", 0))
        with col3:
            st.metric("Timestamp", commentary_context.get("timestamp", "Unknown"))
    
    # Recent context
    recent_plays = commentary_context.get("recent_context", [])
    if recent_plays:
        st.subheader("🎬 Recent Plays Leading to This Moment")
        
        for i, play in enumerate(recent_plays[-5:], 1):  # Show last 5 plays
            quarter = play.get("quarter", "?")
            clock = play.get("clock", "?:??")
            desc = play.get("description", "No description")
            team = play.get("team", "Unknown")
            
            with st.container():
                st.markdown(f"**Play {i}:** Q{quarter} {clock} - {team}")
                st.write(desc)
                if play.get("scoring"):
                    st.success("⚡ SCORING PLAY!")
                st.markdown("---")
    
    # Key moments until this point
    key_moments = commentary_context.get("key_moments_until", [])
    if key_moments:
        st.subheader("🔥 Key Moments Before This Play")
        
        for moment in key_moments[:3]:  # Show top 3 key moments
            timestamp = moment.get("timestamp", "Unknown")
            desc = moment.get("description", "No description")
            significance = moment.get("significance", "medium")
            
            significance_emoji = {"high": "🔥", "medium": "⚡", "low": "📝"}.get(significance, "📝")
            
            st.markdown(f"**{significance_emoji} {timestamp}**")
            st.write(desc)
            st.markdown("---")

def main():
    """Main application function"""
    display_header()
    
    # Initialize components
    player_identifier, game_state_analyzer, player_manager, commentary_storage, espn_client = initialize_components()
    
    if not all([player_identifier, game_state_analyzer, player_manager, commentary_storage, espn_client]):
        st.stop()
    
    # Show loaded data
    with st.sidebar:
        st.header("📊 System Status")
        
        michigan_roster = player_manager.get_team_roster("Michigan")
        ohio_state_roster = player_manager.get_team_roster("Ohio State")
        
        st.success("✅ System Ready!")
        st.write(f"Michigan players: {len(michigan_roster.get('players', {}))}")
        st.write(f"Ohio State players: {len(ohio_state_roster.get('players', {}))}")
        
        st.header("🎯 Enhanced Analysis")
        st.write("1. Upload a college football photo")
        st.write("2. Click 'Analyze Photo'")
        st.write("3. View player identification")
        st.write("4. See game state detection")
        st.write("5. Get commentary context")
        
        # Game selection for commentary
        st.header("📡 Commentary Settings")
        game_id = st.selectbox(
            "Game ID",
            options=["401520434", "manual"],
            format_func=lambda x: "Michigan vs Ohio State 2023" if x == "401520434" else "Manual Entry",
            help="Select game for commentary context"
        )
        
        if game_id == "manual":
            game_id = st.text_input("Enter ESPN Game ID", value="401520434")
    
    # Main interface
    st.header("📤 Upload Game Photo")
    
    uploaded_file = st.file_uploader(
        "Choose a Michigan vs Ohio State photo...",
        type=["jpg", "jpeg", "png"],
        help="Upload a college football game photo for player identification"
    )
    
    if uploaded_file is not None:
        # Display uploaded image
        col1, col2 = st.columns([1, 2])
        
        with col1:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Photo", use_column_width=True)
            
            # Image info
            st.markdown("**Image Info:**")
            st.write(f"Size: {image.size[0]} x {image.size[1]} pixels")
            st.write(f"Format: {image.format}")
            st.write(f"File size: {len(uploaded_file.getvalue())} bytes")
        
        with col2:
            if st.button("🔍 Analyze Photo", type="primary"):
                with st.spinner("Performing comprehensive analysis... This may take 60-90 seconds."):
                    
                    # Process image
                    temp_image_path = process_uploaded_image(uploaded_file)
                    if not temp_image_path:
                        st.stop()
                    
                    try:
                        # Step 1: Player identification
                        with st.spinner("🏈 Identifying players..."):
                            identification = player_identifier.identify_players_in_photo(
                                temp_image_path,
                                teams=["Michigan", "Ohio State"]
                            )
                        
                        # Step 2: Game state analysis
                        with st.spinner("⏰ Detecting game state and timing..."):
                            game_state = game_state_analyzer.analyze_game_state_from_photo(
                                temp_image_path,
                                teams=["Michigan", "Ohio State"]
                            )
                        
                        # Step 3: Commentary context (if game state detected)
                        commentary_context = None
                        extracted_timestamp = game_state_analyzer.extract_game_timestamp(game_state)
                        
                        if extracted_timestamp and game_id:
                            with st.spinner("📡 Fetching commentary context..."):
                                try:
                                    # First, ensure we have the commentary data
                                    existing_data = commentary_storage.load_processed_commentary(game_id)
                                    if not existing_data:
                                        st.info("📡 Downloading game commentary data... (this may take a moment)")
                                        raw_commentary = espn_client.get_game_commentary(game_id)
                                        if not raw_commentary.get("error"):
                                            commentary_storage.store_espn_commentary(game_id, raw_commentary, overwrite=True)
                                    
                                    # Get context up to detected timestamp
                                    quarter = int(extracted_timestamp["quarter"])
                                    clock = extracted_timestamp["clock"]
                                    commentary_context = commentary_storage.get_commentary_until_timestamp(
                                        game_id, quarter, clock
                                    )
                                    
                                except Exception as e:
                                    st.warning(f"⚠️ Could not fetch commentary: {e}")
                        
                        # Display results in tabs
                        st.markdown("""
                        <div class="success-message">
                            ✅ Comprehensive analysis complete!
                        </div>
                        """, unsafe_allow_html=True)
                        
                        tab1, tab2, tab3, tab4 = st.tabs([
                            "👥 Player Identification", 
                            "⏰ Game State",
                            "📡 Commentary Context",
                            "🔧 Debug Info"
                        ])
                        
                        with tab1:
                            display_identification_results(identification)
                        
                        with tab2:
                            display_game_state_results(game_state)
                        
                        with tab3:
                            display_commentary_context(commentary_context)
                        
                        with tab4:
                            st.subheader("🔧 Raw Analysis Data")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("**Player Identification:**")
                                st.json(identification)
                            
                            with col2:
                                st.markdown("**Game State Analysis:**")
                                st.json(game_state)
                            
                            if commentary_context:
                                st.markdown("**Commentary Context:**")
                                st.json(commentary_context)
                    
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {e}")
                        import traceback
                        st.code(traceback.format_exc())
                    
                    finally:
                        # Clean up temporary file
                        if temp_image_path and os.path.exists(temp_image_path):
                            os.unlink(temp_image_path)

if __name__ == "__main__":
    main()