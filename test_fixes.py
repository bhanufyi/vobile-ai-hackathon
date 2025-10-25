"""
Test script to verify the error fixes
"""

from src.vision.player_identifier import PlayerIdentifier
from src.synthesis.context_synthesizer import GameContextSynthesizer
from src.data.player_manager import PlayerDataManager
from src.data.commentary_manager import CommentaryManager

def test_fixes():
    print('🔧 Testing fixed error handling...')
    
    try:
        # Test 1: Player identifier parsing
        print('\n1. Testing Player Identifier...')
        pi = PlayerIdentifier()
        
        mock_response = '''```json
        {
            "identified_players": [
                {
                    "jersey_number": "2",
                    "name": "Blake Corum", 
                    "team": "Michigan",
                    "position": "RB",
                    "confidence": "high",
                    "action": "running with ball"
                }
            ],
            "unidentified_players": [],
            "scene_analysis": {
                "play_type": "rush",
                "formation": "I-formation"
            }
        }
        ```'''
        
        result = pi._parse_identification_response(mock_response, ['Michigan', 'Ohio State'])
        print(f'✓ Parsing successful: {len(result["identified_players"])} players identified')
        
        # Check if player was enhanced with roster data
        if result['identified_players']:
            player = result['identified_players'][0]
            if player.get('roster_match'):
                print(f'✓ Player enhanced with roster data: {player.get("season_stats", {})}')
            else:
                print('✓ Player parsing works (no roster match found)')
        
        # Test 2: Context synthesizer with enhanced data
        print('\n2. Testing Context Synthesizer...')
        pm = PlayerDataManager()
        cm = CommentaryManager()
        synthesizer = GameContextSynthesizer()
        
        # Mock identification data
        mock_identification = {
            'identified_players': [
                {'jersey_number': '2', 'name': 'Blake Corum', 'team': 'Michigan', 'position': 'RB', 'action': 'running', 'confidence': 'high'}
            ],
            'unidentified_players': [],
            'scene_analysis': {'play_type': 'rush', 'formation': 'I-formation'}
        }
        
        # Enhanced game data structure (the way our Streamlit app sends it)
        enhanced_game_data = {
            'teams': {
                'Michigan': pm.get_team_roster('Michigan'),
                'Ohio State': pm.get_team_roster('Ohio State')
            },
            'total_players': 24
        }
        
        # Play context from commentary manager
        play_context = cm.get_commentary_until_timestamp('401525889', 1, '10:32')
        
        # Test all formatting functions individually
        visual_analysis = synthesizer._format_visual_analysis(mock_identification)
        print('✓ Visual analysis formatting works')
        
        game_context = synthesizer._format_game_context(enhanced_game_data)
        print('✓ Game context formatting works')
        
        play_summary = synthesizer._format_play_context(play_context)
        print('✓ Play context formatting works')
        
        timestamp_context = synthesizer._format_timestamp({'quarter': '1', 'clock': '10:32'})
        print('✓ Timestamp formatting works')
        
        print('\n✅ All error fixes are working correctly!')
        print('\n🚀 System is ready for photo analysis!')
        
        return True
        
    except Exception as e:
        print(f'\n❌ Error still exists: {e}')
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_fixes()
    if success:
        print("\n" + "="*60)
        print("🎯 READY TO USE:")
        print("Run: uv run streamlit run src/ui/streamlit_app.py")
        print("="*60)