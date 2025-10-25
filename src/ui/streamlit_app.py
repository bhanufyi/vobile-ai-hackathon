"""
College Football Photo Context Analyzer - Streamlit Interface
Upload photos and get comprehensive analysis with player identification and game context
"""

import os
import sys
import json
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional

import streamlit as st
import requests
from PIL import Image

# Add src directory to Python path
sys.path.append(str(Path(__file__).parent.parent))

from api.cfb_client import CollegeFootballDataClient
from api.espn_client import ESPNClient
from vision.player_identifier import PlayerIdentifier
from vision.game_state_analyzer import GameStateAnalyzer  
from synthesis.context_synthesizer import GameContextSynthesizer
from data.player_manager import PlayerDataManager
from data.commentary_manager import CommentaryManager
from data.commentary_storage import CommentaryStorage
from data.enhanced_commentary_manager import EnhancedCommentaryManager

# Page configuration
st.set_page_config(
    page_title="College Football Photo Analyzer",
    page_icon="🏈",
    layout="wide",
    initial_sidebar_state="expanded"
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
    
    .analysis-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #00274C;
        margin: 1rem 0;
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

def initialize_clients():
    """Initialize API clients with error handling"""
    try:
        # Check for required API keys
        anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        cfb_key = os.getenv("COLLEGE_FOOTBALL_API_KEY")
        
        if not anthropic_key:
            st.error("❌ ANTHROPIC_API_KEY not found in environment variables")
            return None, None, None
        
        if not cfb_key:
            st.warning("⚠️ COLLEGE_FOOTBALL_API_KEY not found - using mock data")
        
        # Initialize clients
        cfb_client = CollegeFootballDataClient(cfb_key)
        espn_client = ESPNClient()
        player_identifier = PlayerIdentifier(anthropic_key)
        game_state_analyzer = GameStateAnalyzer(anthropic_key)
        synthesizer = GameContextSynthesizer(anthropic_key)
        player_manager = PlayerDataManager()
        commentary_manager = CommentaryManager()
        commentary_storage = CommentaryStorage()
        
        # Initialize enhanced commentary manager with VTT file
        vtt_file_path = "game-commentary.vtt"
        enhanced_commentary = EnhancedCommentaryManager(vtt_file_path=vtt_file_path)
        
        return cfb_client, espn_client, player_identifier, game_state_analyzer, synthesizer, player_manager, commentary_manager, commentary_storage, enhanced_commentary
        
    except Exception as e:
        st.error(f"❌ Error initializing clients: {e}")
        return None, None, None, None, None, None, None, None, None

def display_header():
    """Display the main application header"""
    st.markdown("""
    <div class="main-header">
        <h1>🏈 College Football Photo Context Analyzer</h1>
        <p>Upload game photos to get comprehensive analysis with player identification and game context</p>
    </div>
    """, unsafe_allow_html=True)

def display_sidebar():
    """Display sidebar with configuration options"""
    st.sidebar.header("🔧 Configuration")
    
    # Game selection
    game_id = st.sidebar.text_input(
        "Game ID", 
        value="401520434",
        help="ESPN Game ID (default: Michigan vs Ohio State 2023)"
    )
    
    # Season selection  
    season = st.sidebar.selectbox(
        "Season",
        options=[2023, 2022, 2021, 2020],
        index=0
    )
    
    # Analysis options
    st.sidebar.header("📊 Analysis Options")
    
    include_play_context = st.sidebar.checkbox(
        "Include Play-by-Play Context",
        value=True,
        help="Fetch and include play-by-play data for richer context"
    )
    
    confidence_threshold = st.sidebar.slider(
        "Player ID Confidence Threshold",
        min_value=0.1,
        max_value=1.0,
        value=0.7,
        help="Minimum confidence level for player identification"
    )
    
    # Timestamp input
    st.sidebar.header("⏰ Game Timestamp (Optional)")
    
    quarter = st.sidebar.selectbox(
        "Quarter",
        options=[None, 1, 2, 3, 4, "OT"],
        format_func=lambda x: "Not specified" if x is None else str(x)
    )
    
    time_remaining = st.sidebar.text_input(
        "Time Remaining (MM:SS)",
        placeholder="15:00",
        help="Format: MM:SS (e.g., 14:32)"
    )
    
    return {
        "game_id": game_id,
        "season": season,
        "include_play_context": include_play_context,
        "confidence_threshold": confidence_threshold,
        "quarter": quarter,
        "time_remaining": time_remaining
    }

def process_uploaded_image(uploaded_file) -> Optional[str]:
    """Process uploaded image and return temporary file path"""
    try:
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            return tmp_file.name
    except Exception as e:
        st.error(f"Error processing uploaded image: {e}")
        return None

def display_game_context(game_data: Dict[str, Any]):
    """Display game context information"""
    st.subheader("🏈 Game Context")
    
    if game_data.get("error"):
        st.error(f"Error loading game data: {game_data['error']}")
        return
    
    teams = game_data.get("teams", {})
    if teams:
        cols = st.columns(len(teams))
        
        for i, (team_name, team_data) in enumerate(teams.items()):
            with cols[i]:
                st.markdown(f"**{team_name}**")
                players = team_data.get("players", [])
                st.write(f"Players in roster: {len(players)}")
                
                # Show key players
                if players:
                    st.write("Key players:")
                    for player in players[:5]:  # Show first 5
                        jersey = player.get("jersey", "N/A")
                        name = player.get("name", "Unknown")
                        position = player.get("position", "N/A")
                        st.write(f"  #{jersey} {name} ({position})")

def display_player_identification(identification_result: Dict[str, Any]):
    """Display player identification results"""
    st.subheader("👥 Player Identification Results")
    
    if identification_result.get("error"):
        st.error(f"**Player Identification Error:** {identification_result['error']}")
        return
    
    # Identified players
    identified = identification_result.get("identified_players", [])
    if identified:
        st.markdown("**🎯 Players Successfully Identified:**")
        
        for player in identified:
            # Use Streamlit native components instead of HTML
            with st.container():
                st.markdown(f"### 🏈 #{player.get('jersey_number', 'N/A')} {player.get('name', 'Unknown')}")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Team:** {player.get('team', 'N/A')}")
                    st.write(f"**Position:** {player.get('position', 'N/A')}")
                with col2:
                    confidence = player.get("confidence", "unknown")
                    confidence_emoji = {"high": "🟢", "medium": "🟡", "low": "🔴"}.get(confidence, "⚪")
                    st.write(f"**Confidence:** {confidence_emoji} {confidence}")
                    st.write(f"**Action:** {player.get('action', 'N/A')}")
                
                if player.get('visual_evidence'):
                    st.write(f"**Evidence:** {player.get('visual_evidence', 'N/A')}")
                
                st.markdown("---")
    
    # Unidentified players
    unidentified = identification_result.get("unidentified_players", [])
    if unidentified:
        st.markdown("**👤 Additional Players Visible:**")
        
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
    scene = identification_result.get("scene_analysis", {})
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

def display_comprehensive_analysis(analysis_result: Dict[str, Any]):
    """Display comprehensive synthesis analysis"""
    st.subheader("📊 Comprehensive Analysis")
    
    if analysis_result.get("error"):
        st.error(f"Analysis error: {analysis_result['error']}")
        return
    
    # Main analysis
    analysis_text = analysis_result.get("comprehensive_analysis", "")
    if analysis_text:
        st.markdown(f"""
        <div class="analysis-card">
            {analysis_text.replace('\n', '<br>')}
        </div>
        """, unsafe_allow_html=True)
    
    # Key insights
    insights = analysis_result.get("key_insights", [])
    if insights:
        st.markdown("**🔍 Key Insights:**")
        for insight in insights:
            st.markdown(f"• {insight}")
    
    # Player spotlights
    spotlights = analysis_result.get("player_spotlight", [])
    if spotlights:
        st.markdown("**⭐ Player Spotlights:**")
        
        for spotlight in spotlights:
            st.markdown(f"""
            **{spotlight.get('name', 'Unknown')} (#{spotlight.get('jersey', 'N/A')})**
            - Team: {spotlight.get('team', 'N/A')}
            - Position: {spotlight.get('position', 'N/A')}  
            - Current Action: {spotlight.get('current_action', 'N/A')}
            - Significance: {spotlight.get('significance', 'N/A')}
            """)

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
    """Display enhanced commentary context results with YouTube VTT data"""
    
    if not commentary_context:
        st.warning("📡 No commentary context available")
        return
    
    st.subheader("📡 Enhanced Game Commentary Context")
    
    # Check if this is enhanced commentary with target_moment
    is_enhanced = commentary_context.get("target_moment") is not None
    
    if is_enhanced:
        # Enhanced commentary display
        target_moment = commentary_context.get("target_moment", {})
        espn_data = commentary_context.get("espn_data", {})
        live_commentary = commentary_context.get("live_commentary", {})
        quick_context = commentary_context.get("quick_context", {})
        moment_analysis = commentary_context.get("moment_analysis", {})
        
        # Header with target moment
        st.info(f"🎯 **Analysis for:** {target_moment.get('timestamp', 'Unknown moment')}")
        
        # Quick context metrics
        if quick_context:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                score = quick_context.get('score_at_moment', {})
                score_display = f"{score.get('home', '?')}-{score.get('away', '?')}"
                st.metric("Score at Moment", score_display)
            
            with col2:
                st.metric("Game Stage", moment_analysis.get('game_stage', 'Unknown').replace('_', ' ').title())
            
            with col3:
                st.metric("Stakes Level", moment_analysis.get('stakes', 'Unknown').replace('_', ' ').title())
            
            with col4:
                st.metric("Context Quality", moment_analysis.get('context_quality', 'Unknown').title())
        
        # Live broadcast commentary
        if live_commentary.get('available') and live_commentary.get('leading_up'):
            st.subheader("📺 Live Broadcast Commentary")
            
            leading_commentary = live_commentary.get('leading_up', [])[:5]
            for i, segment in enumerate(leading_commentary, 1):
                game_time = segment.get('estimated_game_time', 'Unknown')
                text = segment.get('text', 'No text available')
                confidence = segment.get('confidence', 'unknown')
                
                confidence_color = {"high": "🟢", "medium": "🟡", "low": "🔴"}.get(confidence, "⚪")
                
                with st.container():
                    st.markdown(f"**📻 {game_time}** {confidence_color}")
                    st.write(text)
                    st.markdown("---")
        
        # Commentary highlights
        highlights = quick_context.get('commentary_highlights', [])
        if highlights:
            st.subheader("🔥 Commentary Highlights")
            for highlight in highlights:
                st.success(f"🎙️ {highlight}")
        
        # Key players mentioned
        players_mentioned = quick_context.get('key_players_mentioned', [])
        if players_mentioned:
            st.subheader("👤 Players Mentioned in Commentary")
            st.write(", ".join(players_mentioned))
        
        # ESPN structured data (if available)
        if espn_data.get('available'):
            st.subheader("📊 ESPN Play-by-Play Data")
            
            recent_plays = espn_data.get('recent_plays', [])
            if recent_plays:
                with st.expander("📋 Recent Structured Plays"):
                    for i, play in enumerate(recent_plays[-3:], 1):
                        quarter = play.get("quarter", "?")
                        clock = play.get("clock", "?:??")
                        desc = play.get("description", "No description")
                        team = play.get("team", "Unknown")
                        
                        st.markdown(f"**Play {i}:** Q{quarter} {clock} - {team}")
                        st.write(desc)
                        if play.get("scoring"):
                            st.success("⚡ SCORING PLAY!")
                        st.markdown("---")
        
        # Analysis insights
        st.subheader("🧠 Moment Analysis")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"**Game Situation:** {quick_context.get('game_situation', 'Unknown').replace('_', ' ').title()}")
            st.write(f"**Momentum:** {moment_analysis.get('momentum', 'Unknown').replace('_', ' ').title()}")
        
        with col2:
            st.write(f"**Commentary Segments:** {live_commentary.get('total_segments', 0)}")
            st.write(f"**ESPN Data:** {'✅ Available' if espn_data.get('available') else '❌ Limited'}")
    
    else:
        # Legacy commentary display (fallback)
        if commentary_context.get("error"):
            st.error(f"**Commentary Error:** {commentary_context['error']}")
            return
        
        # Original display logic for ESPN-only data
        current_score = commentary_context.get("current_score", {})
        if current_score:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Score at This Moment", f"{current_score.get('home', 0)} - {current_score.get('away', 0)}")
            with col2:
                st.metric("Total Plays Until Now", commentary_context.get("total_plays", 0))
            with col3:
                st.metric("Timestamp", commentary_context.get("timestamp", "Unknown"))
        
        # Recent context (legacy)
        recent_plays = commentary_context.get("recent_context", [])
        if recent_plays:
            st.subheader("🎬 Recent Plays Leading to This Moment")
            
            for i, play in enumerate(recent_plays[-5:], 1):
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

def main():
    """Main application function"""
    display_header()
    
    # Initialize clients
    cfb_client, espn_client, player_identifier, game_state_analyzer, synthesizer, player_manager, commentary_manager, commentary_storage, enhanced_commentary = initialize_clients()
    
    if not all([cfb_client, espn_client, player_identifier, game_state_analyzer, synthesizer, player_manager, commentary_manager, commentary_storage, enhanced_commentary]):
        st.stop()
    
    # Sidebar configuration
    config = display_sidebar()
    
    # Main interface
    st.header("📤 Upload Game Photo")
    
    uploaded_file = st.file_uploader(
        "Choose a game photo...",
        type=["jpg", "jpeg", "png"],
        help="Upload a college football game photo for analysis"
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
                with st.spinner("Analyzing photo... This may take a moment."):
                    
                    # Process image
                    temp_image_path = process_uploaded_image(uploaded_file)
                    if not temp_image_path:
                        st.stop()
                    
                    try:
                        # Step 1: Load enhanced game context
                        with st.spinner("Loading comprehensive game data..."):
                            # Get enhanced player data
                            teams = ["Michigan", "Ohio State"]
                            michigan_roster = player_manager.get_team_roster("Michigan")
                            ohio_state_roster = player_manager.get_team_roster("Ohio State")
                            
                            # Show enhanced roster info in sidebar
                            with st.sidebar:
                                st.markdown("### 🏈 Team Rosters Loaded")
                                st.write(f"Michigan: {len(michigan_roster.get('players', {}))} players")
                                st.write(f"Ohio State: {len(ohio_state_roster.get('players', {}))} players")
                        
                        # Step 2: Identify players with enhanced data
                        with st.spinner("Identifying players using comprehensive database..."):
                            timestamp_context = None
                            if config["quarter"] and config["time_remaining"]:
                                timestamp_context = {
                                    "quarter": str(config["quarter"]),
                                    "clock": config["time_remaining"]
                                }
                            
                            identification = player_identifier.identify_players_in_photo(
                                temp_image_path,
                                teams=teams,
                                game_timestamp=timestamp_context
                            )
                        
                        # Step 2.5: Game state analysis (NEW)
                        with st.spinner("Analyzing game state from photo..."):
                            game_state = game_state_analyzer.analyze_game_state_from_photo(
                                temp_image_path,
                                teams=teams
                            )
                            
                            # Extract timestamp from photo if detected
                            extracted_timestamp = game_state_analyzer.extract_game_timestamp(game_state)
                            if extracted_timestamp and not timestamp_context:
                                timestamp_context = extracted_timestamp
                        
                        # Step 3: Get enhanced commentary context with YouTube VTT (NEW!)
                        play_context = None
                        commentary_context = None
                        if config["include_play_context"]:
                            with st.spinner("Loading enhanced commentary with YouTube broadcast..."):
                                try:
                                    if timestamp_context:
                                        # Get rich commentary context from enhanced system
                                        quarter = int(timestamp_context["quarter"])
                                        clock = timestamp_context["clock"]
                                        commentary_context = enhanced_commentary.get_enhanced_commentary_context(
                                            config["game_id"], quarter, clock, context_window=120
                                        )
                                        play_context = commentary_context  # For backward compatibility
                                        
                                        st.success(f"✨ Enhanced commentary loaded for {commentary_context['target_moment']['timestamp']}")
                                    else:
                                        # Get comprehensive game summary with commentary
                                        commentary_context = enhanced_commentary.get_game_summary_with_commentary(config["game_id"])
                                        play_context = commentary_context
                                        
                                        st.info("📊 Game summary with broadcast commentary loaded")
                                        
                                except Exception as e:
                                    st.warning(f"⚠️ Enhanced commentary unavailable, falling back to ESPN data: {e}")
                                    # Fallback to original ESPN system
                                    try:
                                        existing_data = commentary_storage.load_processed_commentary(config["game_id"])
                                        if not existing_data:
                                            raw_commentary = espn_client.get_game_commentary(config["game_id"])
                                            if not raw_commentary.get("error"):
                                                commentary_storage.store_espn_commentary(config["game_id"], raw_commentary, overwrite=True)
                                        
                                        if timestamp_context:
                                            quarter = int(timestamp_context["quarter"])
                                            clock = timestamp_context["clock"]
                                            commentary_context = commentary_storage.get_commentary_until_timestamp(config["game_id"], quarter, clock)
                                        else:
                                            commentary_context = commentary_storage.get_game_summary(config["game_id"])
                                        
                                        play_context = commentary_context
                                    except Exception as fallback_e:
                                        st.error(f"❌ All commentary systems failed: {fallback_e}")
                                        play_context = None
                        
                        # Step 4: Synthesize comprehensive analysis with enhanced data
                        enhanced_game_data = {
                            "teams": {
                                "Michigan": michigan_roster,
                                "Ohio State": ohio_state_roster
                            },
                            "total_players": len(michigan_roster.get('players', {})) + len(ohio_state_roster.get('players', {}))
                        }
                        
                        with st.spinner("Creating comprehensive analysis with enhanced context..."):
                            analysis = synthesizer.synthesize_photo_context(
                                identification,
                                enhanced_game_data,
                                play_context,
                                timestamp_context
                            )
                        
                        # Display results
                        st.markdown("""
                        <div class="success-message">
                            ✅ Analysis complete! Results displayed below.
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Results tabs (UPDATED)
                        tab1, tab2, tab3, tab4, tab5 = st.tabs([
                            "🎯 Comprehensive Analysis", 
                            "👥 Player Identification",
                            "⏰ Game State & Timing",
                            "📡 Commentary Context", 
                            "🔧 Technical Details"
                        ])
                        
                        with tab1:
                            display_comprehensive_analysis(analysis)
                        
                        with tab2:
                            display_player_identification(identification)
                        
                        with tab3:
                            display_game_state_results(game_state)
                            st.markdown("---")
                            st.subheader("🏈 Team Context")
                            display_game_context(enhanced_game_data)
                        
                        with tab4:
                            display_commentary_context(commentary_context)
                        
                        with tab5:
                            st.subheader("Technical Analysis Details")
                            
                            # Analysis metadata
                            metadata = analysis.get("synthesis_metadata", {})
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                st.metric("Players Identified", metadata.get("players_identified", 0))
                                st.metric("Total Players Visible", metadata.get("total_players_visible", 0))
                            
                            with col2:
                                st.write(f"Game Context: {'✅' if metadata.get('game_context_available') else '❌'}")
                                st.write(f"Play Context: {'✅' if metadata.get('play_context_available') else '❌'}")
                                st.write(f"Timestamp: {'✅' if metadata.get('timestamp_provided') else '❌'}")
                            
                            # Raw data (expandable)
                            with st.expander("📋 Raw Analysis Data"):
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    st.markdown("**Player Identification:**")
                                    st.json(identification)
                                    
                                    st.markdown("**Game State Analysis:**")
                                    st.json(game_state)
                                
                                with col2:
                                    st.markdown("**Enhanced Game Data:**")
                                    st.json(enhanced_game_data)
                                    
                                    if commentary_context:
                                        st.markdown("**Commentary Context:**")
                                        st.json(commentary_context)
                    
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {e}")
                    
                    finally:
                        # Clean up temporary file
                        if temp_image_path and os.path.exists(temp_image_path):
                            os.unlink(temp_image_path)

if __name__ == "__main__":
    main()