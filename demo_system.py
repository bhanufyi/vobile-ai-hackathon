"""
Demo System for College Football Photo Context Analyzer
Shows how the complete system works with real ESPN data
"""

import os
from dotenv import load_dotenv
from src.core.photo_analyzer import IntegratedPhotoAnalyzer
from src.api.espn_client import ESPNClient
from src.data.commentary_storage import CommentaryStorage

load_dotenv()

def demonstrate_system():
    """Demonstrate the complete system capabilities"""
    
    print("🏈 College Football Photo Context Analyzer - Demo")
    print("=" * 60)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found in .env")
        return
    
    print("\n🔧 Initializing System...")
    
    # Initialize components
    analyzer = IntegratedPhotoAnalyzer(api_key)
    espn_client = ESPNClient()
    storage = CommentaryStorage()
    
    print("✅ System initialized successfully!")
    
    # Demo 1: ESPN Commentary Fetching
    print("\n📡 Demo 1: ESPN Commentary Fetching")
    print("-" * 40)
    
    # Use the correct Michigan vs Ohio State game ID
    demo_game_id = "401520434"
    print(f"Fetching commentary for game {demo_game_id}...")
    
    commentary = espn_client.get_game_commentary(demo_game_id)
    
    if not commentary.get("error"):
        print(f"✓ Game: {commentary['game_info']['teams']['home']['name']} vs {commentary['game_info']['teams']['away']['name']}")
        print(f"✓ Final Score: {commentary['game_info']['teams']['home']['score']} - {commentary['game_info']['teams']['away']['score']}")
        print(f"✓ Total Drives: {len(commentary['drives'])}")
        print(f"✓ Total Plays: {commentary['total_plays']}")
        
        # Demo 2: Commentary Storage
        print("\n💾 Demo 2: Commentary Storage")
        print("-" * 40)
        
        success = storage.store_espn_commentary(demo_game_id, commentary, overwrite=True)
        if success:
            print("✓ Commentary stored in structured format")
            
            # Test timestamp-based retrieval
            context = storage.get_commentary_until_timestamp(demo_game_id, 2, "8:30")
            print(f"✓ Retrieved {context['total_plays']} plays until Q2 8:30")
            print(f"✓ Score at that moment: {context['current_score']}")
        
        # Demo 3: Show System Capabilities
        print("\n🎯 Demo 3: System Capabilities")
        print("-" * 40)
        
        print("✅ Complete System Features:")
        print("   📸 Visual player identification using Claude Vision")
        print("   ⏰ Automatic game timing detection from photos") 
        print("   📊 Real-time ESPN commentary integration")
        print("   🗄️ Structured commentary storage and indexing")
        print("   🔍 Timestamp-based play lookup")
        print("   ✨ Comprehensive context synthesis")
        
        print("\n🚀 Ready for Photo Analysis!")
        print("Upload a college football photo to:")
        print("  uv run streamlit run src/ui/streamlit_app.py")
        
        print(f"\n📋 Sample Commentary Data Available:")
        
        # Show some sample plays
        sample_plays = context.get('recent_context', [])[:5]
        for play in sample_plays:
            quarter = play.get('quarter', '?')
            clock = play.get('clock', '?:??')
            desc = play.get('description', 'No description')[:60]
            print(f"   Q{quarter} {clock} - {desc}...")
        
        return True
    else:
        print(f"❌ ESPN API Error: {commentary['error']}")
        return False

def show_photo_analysis_workflow():
    """Show how photo analysis would work"""
    print("\n📸 Photo Analysis Workflow")
    print("=" * 60)
    
    print("When you upload a college football photo, the system:")
    print()
    print("1. 🔍 PLAYER IDENTIFICATION")
    print("   • Analyzes jersey numbers and team colors")
    print("   • Matches players to comprehensive roster database")
    print("   • Identifies positions and actions")
    print()
    print("2. ⏰ GAME STATE DETECTION")
    print("   • Detects visible scoreboards and clocks")
    print("   • Estimates quarter and time remaining")
    print("   • Analyzes field position and down/distance")
    print("   • Assesses crowd energy and game momentum")
    print()
    print("3. 📡 COMMENTARY RETRIEVAL")
    print("   • Automatically fetches ESPN play-by-play data")
    print("   • Filters commentary to the detected timestamp")
    print("   • Provides context for plays leading up to the moment")
    print()
    print("4. ✨ COMPREHENSIVE SYNTHESIS")
    print("   • Combines visual analysis with game data")
    print("   • Generates professional sports journalism")
    print("   • Explains tactical situations and player performances")
    print("   • Provides historical context and key insights")
    
    print("\n💡 Example Analysis Output:")
    print("-" * 40)
    print("""
🎬 THE MOMENT
Running back #25 breaks through the offensive line in a crucial 
3rd-and-2 situation, showing excellent vision to hit the gap 
between guard and tackle.

⚡ THE CONTEXT
With the game tied 14-14 in the 3rd quarter, this conversion 
keeps the drive alive and maintains offensive momentum following 
two consecutive incomplete passes.

🔥 THE STAKES
This play represents a pivotal moment - failure would force a 
punt and potentially shift momentum, while success opens up 
scoring opportunities in the red zone.
    """)

if __name__ == "__main__":
    success = demonstrate_system()
    
    if success:
        show_photo_analysis_workflow()
        print("\n" + "="*60)
        print("🎉 DEMO COMPLETE - System Ready for Use!")
        print("="*60)
    else:
        print("\n❌ Demo failed - please check your setup")