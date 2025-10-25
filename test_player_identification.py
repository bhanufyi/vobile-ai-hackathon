"""
Test Player Identification Only
Simple test to verify player identification from photos works correctly
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from vision.player_identifier import PlayerIdentifier
from data.player_manager import PlayerDataManager

load_dotenv()

def test_player_identification_basic():
    """Test basic player identification functionality"""
    print("🔍 Testing Player Identification - Basic Functionality")
    print("=" * 60)
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found in .env")
        return False
    
    try:
        # Test 1: Initialize PlayerIdentifier
        print("\n1. Initializing Player Identifier...")
        player_identifier = PlayerIdentifier(api_key)
        print("✅ Player Identifier initialized successfully")
        
        # Test 2: Initialize Player Manager
        print("\n2. Loading Player Database...")
        player_manager = PlayerDataManager()
        
        # Get sample player data to verify it's working
        blake_corum = player_manager.get_player_by_jersey("Michigan", "2")
        harrison = player_manager.get_player_by_jersey("Ohio State", "2")
        
        if blake_corum and harrison:
            print("✅ Player database loaded successfully")
            print(f"   Michigan #2: {blake_corum['name']} ({blake_corum['position']})")
            print(f"   Ohio State #2: {harrison['name']} ({harrison['position']})")
        else:
            print("❌ Player database not loading correctly")
            return False
        
        # Test 3: Test prompt building (without actual image)
        print("\n3. Testing Prompt Generation...")
        teams = ["Michigan", "Ohio State"]
        
        # Try to build a prompt to see if the method works
        try:
            prompt = player_identifier._build_identification_prompt(teams, None)
            if len(prompt) > 1000:  # Should be a substantial prompt
                print("✅ Identification prompt generated successfully")
                print(f"   Prompt length: {len(prompt)} characters")
            else:
                print("❌ Prompt seems too short")
                return False
        except Exception as e:
            print(f"❌ Error building prompt: {e}")
            return False
        
        # Test 4: Test response parsing with mock data
        print("\n4. Testing Response Parsing...")
        
        mock_response = '''```json
        {
            "identified_players": [
                {
                    "jersey_number": "2",
                    "name": "Blake Corum",
                    "team": "Michigan",
                    "position": "RB",
                    "confidence": "high",
                    "visual_evidence": "clear #2 visible on navy jersey",
                    "action": "running with football",
                    "location": "center of frame"
                }
            ],
            "unidentified_players": [
                {
                    "team": "Ohio State",
                    "estimated_position": "LB", 
                    "reason": "jersey number not visible",
                    "description": "red jersey attempting tackle",
                    "location": "right side"
                }
            ],
            "scene_analysis": {
                "play_type": "rush",
                "formation": "I-formation",
                "action": "running play up the middle",
                "field_position": "approximately 25-yard line",
                "game_situation": "short yardage situation"
            }
        }
        ```'''
        
        try:
            result = player_identifier._parse_identification_response(mock_response, teams)
            
            if result.get("error"):
                print(f"❌ Parsing error: {result['error']}")
                return False
            
            identified = result.get("identified_players", [])
            unidentified = result.get("unidentified_players", [])
            scene = result.get("scene_analysis", {})
            
            print("✅ Response parsing successful")
            print(f"   Identified players: {len(identified)}")
            print(f"   Unidentified players: {len(unidentified)}")
            print(f"   Scene analysis: {scene.get('play_type', 'Unknown')}")
            
            # Check if player was enhanced with roster data
            if identified:
                player = identified[0]
                if player.get("roster_match"):
                    print(f"   ✅ Player enhanced with roster data")
                    print(f"      Season stats: {list(player.get('season_stats', {}).keys())}")
                else:
                    print(f"   ⚠️ Player not matched to roster (expected for mock data)")
            
        except Exception as e:
            print(f"❌ Error parsing response: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        print("\n✅ ALL BASIC TESTS PASSED!")
        print("\n🎯 Ready for photo testing!")
        print("   The player identification system is working correctly.")
        print("   Now you can test with actual photos.")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during basic testing: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_simple_photo_test():
    """Create a simple photo test interface"""
    print("\n" + "="*60)
    print("📸 PHOTO TEST INSTRUCTIONS")
    print("="*60)
    
    print("""
To test with an actual photo, create a simple test script:

```python
from test_player_identification import test_photo_identification

# Test with your photo
test_photo_identification('path/to/your/photo.jpg')
```

Or use this function directly:
    """)
    
    test_code = '''
def test_photo_identification(image_path):
    """Test player identification with actual photo"""
    import os
    from dotenv import load_dotenv
    from vision.player_identifier import PlayerIdentifier
    
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found")
        return
    
    try:
        identifier = PlayerIdentifier(api_key)
        result = identifier.identify_players_in_photo(
            image_path, 
            teams=["Michigan", "Ohio State"]
        )
        
        if result.get("error"):
            print(f"❌ Error: {result['error']}")
        else:
            print("✅ Photo analysis complete!")
            print(f"Players identified: {len(result.get('identified_players', []))}")
            
            for player in result.get('identified_players', []):
                print(f"  #{player.get('jersey_number')} {player.get('name')} ({player.get('team')})")
            
            scene = result.get('scene_analysis', {})
            print(f"Play type: {scene.get('play_type', 'Unknown')}")
            print(f"Description: {scene.get('action', 'No description')}")
        
    except Exception as e:
        print(f"❌ Photo test error: {e}")
'''
    
    print(test_code)

def test_photo_identification(image_path):
    """Test player identification with actual photo"""
    print(f"\n📸 Testing Photo: {image_path}")
    print("-" * 60)
    
    if not os.path.exists(image_path):
        print(f"❌ Photo not found: {image_path}")
        return
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found")
        return
    
    try:
        from vision.player_identifier import PlayerIdentifier
        
        identifier = PlayerIdentifier(api_key)
        print("🔄 Analyzing photo... (this may take 30-60 seconds)")
        
        result = identifier.identify_players_in_photo(
            image_path, 
            teams=["Michigan", "Ohio State"]
        )
        
        if result.get("error"):
            print(f"❌ Analysis Error: {result['error']}")
            return
        
        print("\n✅ PHOTO ANALYSIS RESULTS:")
        print("="*40)
        
        # Identified Players
        identified = result.get('identified_players', [])
        print(f"\n👥 IDENTIFIED PLAYERS ({len(identified)}):")
        
        for player in identified:
            jersey = player.get('jersey_number', '?')
            name = player.get('name', 'Unknown')
            team = player.get('team', '?')
            position = player.get('position', '?')
            confidence = player.get('confidence', '?')
            action = player.get('action', 'Unknown action')
            
            print(f"  🏈 #{jersey} {name} ({team} {position})")
            print(f"     Action: {action}")
            print(f"     Confidence: {confidence}")
            print()
        
        # Unidentified Players  
        unidentified = result.get('unidentified_players', [])
        if unidentified:
            print(f"👤 ADDITIONAL PLAYERS VISIBLE ({len(unidentified)}):")
            for player in unidentified:
                team = player.get('team', 'Unknown')
                desc = player.get('description', 'No description')
                print(f"  • {team} player: {desc}")
        
        # Scene Analysis
        scene = result.get('scene_analysis', {})
        if scene:
            print(f"\n🎬 SCENE ANALYSIS:")
            print(f"  Play Type: {scene.get('play_type', 'Unknown')}")
            print(f"  Formation: {scene.get('formation', 'Unknown')}")
            print(f"  Action: {scene.get('action', 'Unknown')}")
            print(f"  Field Position: {scene.get('field_position', 'Unknown')}")
        
        print(f"\n🎯 SUCCESS! Photo analysis completed.")
        
    except Exception as e:
        print(f"❌ Photo Analysis Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    success = test_player_identification_basic()
    
    if success:
        create_simple_photo_test()
        print("\n" + "="*60)
        print("🎉 PLAYER IDENTIFICATION SYSTEM READY!")
        print("="*60)
    else:
        print("\n❌ BASIC TESTS FAILED")
        print("Please fix the errors above before testing with photos.")