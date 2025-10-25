#!/usr/bin/env python3
"""
Debug the synthesis error step by step
"""

import sys
from pathlib import Path
import traceback

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from data.enhanced_commentary_manager import EnhancedCommentaryManager
from synthesis.context_synthesizer import GameContextSynthesizer

def debug_synthesis():
    """Debug synthesis step by step"""
    
    print("🔧 Debugging Synthesis Error")
    print("=" * 40)
    
    try:
        # Initialize managers
        vtt_file = "game-commentary.vtt"
        manager = EnhancedCommentaryManager(vtt_file_path=vtt_file)
        synthesizer = GameContextSynthesizer()
        
        # Get enhanced commentary context
        quarter = 2
        clock = "10:30"
        
        print(f"1. Getting enhanced commentary context...")
        context = manager.get_enhanced_commentary_context("401520434", quarter, clock, context_window=90)
        
        print(f"2. Context structure:")
        print(f"   Keys: {list(context.keys())}")
        print(f"   ESPN Data Keys: {list(context.get('espn_data', {}).keys())}")
        print(f"   Live Commentary Keys: {list(context.get('live_commentary', {}).keys())}")
        
        # Test each format function individually
        print(f"\n3. Testing individual format functions...")
        
        # Mock data
        mock_player_data = {
            "identified_players": [{"jersey_number": "9", "name": "J.J. McCarthy", "team": "Michigan", "position": "QB", "action": "throwing pass", "confidence": "high"}],
            "unidentified_players": [],
            "scene_analysis": {"play_type": "passing play", "formation": "shotgun", "action": "quarterback drop back"}
        }
        
        mock_game_data = {
            "teams": {
                "Michigan": {"players": {"9": {"name": "J.J. McCarthy", "position": "QB", "jersey": "9"}}},
                "Ohio State": {"players": {"2": {"name": "C.J. Stroud", "position": "QB", "jersey": "2"}}}
            }
        }
        
        timestamp_info = {"quarter": str(quarter), "clock": clock}
        
        print(f"\n4. Testing _format_visual_analysis...")
        try:
            visual_result = synthesizer._format_visual_analysis(mock_player_data)
            print(f"   ✅ Visual analysis format: {len(visual_result)} chars")
        except Exception as e:
            print(f"   ❌ Visual analysis error: {e}")
            traceback.print_exc()
            return
        
        print(f"\n5. Testing _format_game_context...")
        try:
            game_result = synthesizer._format_game_context(mock_game_data)
            print(f"   ✅ Game context format: {len(game_result)} chars")
        except Exception as e:
            print(f"   ❌ Game context error: {e}")
            traceback.print_exc()
            return
        
        print(f"\n6. Testing _format_play_context...")
        try:
            play_result = synthesizer._format_play_context(context)
            print(f"   ✅ Play context format: {len(play_result)} chars")
            print(f"   Sample: {play_result[:200]}...")
        except Exception as e:
            print(f"   ❌ Play context error: {e}")
            traceback.print_exc()
            return
        
        print(f"\n7. Testing _format_timestamp...")
        try:
            timestamp_result = synthesizer._format_timestamp(timestamp_info)
            print(f"   ✅ Timestamp format: {timestamp_result}")
        except Exception as e:
            print(f"   ❌ Timestamp error: {e}")
            traceback.print_exc()
            return
        
        print(f"\n8. Testing full prompt build...")
        try:
            prompt = synthesizer._build_synthesis_prompt(mock_player_data, mock_game_data, context, timestamp_info)
            print(f"   ✅ Prompt built: {len(prompt)} chars")
        except Exception as e:
            print(f"   ❌ Prompt build error: {e}")
            traceback.print_exc()
            return
        
        print(f"\n✅ All individual components working!")
        print(f"The error must be in the API call or response handling.")
        
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    debug_synthesis()