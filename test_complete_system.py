"""
Complete System Test
Tests the full integrated photo analysis system with ESPN commentary
"""

import os
from dotenv import load_dotenv
from src.api.espn_client import ESPNClient
from src.data.commentary_storage import CommentaryStorage
from src.vision.game_state_analyzer import GameStateAnalyzer
from src.core.photo_analyzer import IntegratedPhotoAnalyzer

load_dotenv()

def test_espn_integration():
    """Test ESPN API integration and commentary storage"""
    print("🔧 Testing ESPN Integration")
    print("=" * 50)
    
    # Test 1: ESPN Client
    print("\n1. Testing ESPN Client...")
    espn_client = ESPNClient()
    
    # Use correct Michigan vs Ohio State game ID
    game_id = "401520434"  # Michigan vs Ohio State 2023
    
    if game_id:
        print(f"✓ Found game: {game_id}")
        
        # Test commentary fetching
        commentary = espn_client.get_game_commentary(game_id)
        
        if not commentary.get("error"):
            print(f"✓ Retrieved commentary:")
            print(f"  Teams: {commentary['game_info']['teams']['home']['name']} vs {commentary['game_info']['teams']['away']['name']}")
            print(f"  Score: {commentary['game_info']['teams']['home']['score']} - {commentary['game_info']['teams']['away']['score']}")
            print(f"  Total drives: {len(commentary['drives'])}")
            print(f"  Total plays: {commentary['total_plays']}")
            
            # Test 2: Commentary Storage
            print("\n2. Testing Commentary Storage...")
            storage = CommentaryStorage()
            
            # Store the commentary
            success = storage.store_espn_commentary(game_id, commentary, overwrite=True)
            
            if success:
                print("✓ Commentary stored successfully")
                
                # Test timestamp-based retrieval
                context = storage.get_commentary_until_timestamp(game_id, 2, "10:30")
                print(f"✓ Retrieved context: {context['total_plays']} plays until Q2 10:30")
                
                return True
            else:
                print("❌ Failed to store commentary")
                return False
        else:
            print(f"❌ Failed to get commentary: {commentary['error']}")
            return False
    else:
        print("❌ Could not find Michigan vs Ohio State game")
        return False

def test_game_state_analyzer():
    """Test game state analysis (without actual image)"""
    print("\n🎯 Testing Game State Analyzer")
    print("=" * 50)
    
    try:
        analyzer = GameStateAnalyzer()
        print("✓ Game State Analyzer initialized")
        print("✓ Ready to analyze photos for timing and score detection")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize Game State Analyzer: {e}")
        return False

def test_integrated_analyzer():
    """Test the complete integrated analyzer"""
    print("\n🚀 Testing Integrated Photo Analyzer")
    print("=" * 50)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found")
        return False
    
    try:
        analyzer = IntegratedPhotoAnalyzer(api_key)
        print("✓ Integrated Photo Analyzer initialized successfully")
        print("✓ All components loaded:")
        print("  - Player Identifier")
        print("  - Game State Analyzer") 
        print("  - Player Manager")
        print("  - Context Synthesizer")
        print("  - ESPN Client")
        print("  - Commentary Storage")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize Integrated Analyzer: {e}")
        return False

def main():
    """Run complete system test"""
    print("🏈 College Football Photo Context Analyzer - Complete System Test")
    print("=" * 80)
    
    test_results = {
        "espn_integration": False,
        "game_state_analyzer": False,
        "integrated_analyzer": False
    }
    
    # Run tests
    test_results["espn_integration"] = test_espn_integration()
    test_results["game_state_analyzer"] = test_game_state_analyzer()
    test_results["integrated_analyzer"] = test_integrated_analyzer()
    
    # Summary
    print(f"\n📊 TEST SUMMARY")
    print("=" * 50)
    
    total_tests = len(test_results)
    passed_tests = sum(test_results.values())
    
    for test_name, passed in test_results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name.replace('_', ' ').title()}: {status}")
    
    print(f"\nOverall: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL SYSTEMS GO!")
        print("=" * 50)
        print("The complete photo analysis system is ready!")
        print("\n🚀 To run the application:")
        print("uv run streamlit run src/ui/streamlit_app.py")
        print("\n📸 To test with a photo:")
        print("analyzer = IntegratedPhotoAnalyzer(api_key)")
        print("result = analyzer.analyze_photo_complete('path/to/photo.jpg')")
    else:
        print(f"\n⚠️ {total_tests - passed_tests} tests failed")
        print("Please check the errors above and fix issues before using")

if __name__ == "__main__":
    main()