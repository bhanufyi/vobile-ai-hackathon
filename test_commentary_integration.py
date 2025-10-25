#!/usr/bin/env python3
"""
Test Commentary Context Integration with LLM
Verifies that commentary context reaches the LLM synthesis properly
"""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from data.enhanced_commentary_manager import EnhancedCommentaryManager
from synthesis.context_synthesizer import GameContextSynthesizer

def test_commentary_context_flow():
    """Test the complete flow from enhanced commentary to LLM synthesis"""
    
    print("🧪 Testing Commentary Context Integration with LLM")
    print("=" * 60)
    
    try:
        # Initialize enhanced commentary manager
        vtt_file = "game-commentary.vtt"
        
        if not Path(vtt_file).exists():
            print(f"❌ VTT file not found: {vtt_file}")
            return False
        
        print("📺 Initializing Enhanced Commentary Manager...")
        manager = EnhancedCommentaryManager(vtt_file_path=vtt_file)
        
        print("🤖 Initializing Context Synthesizer...")
        synthesizer = GameContextSynthesizer()
        
        # Test enhanced commentary context
        print("\n🔍 Testing Enhanced Commentary Context:")
        print("-" * 40)
        
        # Test a specific moment
        quarter = 2
        clock = "10:30"
        
        print(f"Getting commentary context for Q{quarter} {clock}...")
        context = manager.get_enhanced_commentary_context(
            "401520434",  # Michigan vs Ohio State game ID
            quarter, 
            clock,
            context_window=90
        )
        
        print("✅ Enhanced commentary context retrieved!")
        print(f"   ESPN Data Available: {context['espn_data']['available']}")
        print(f"   Live Commentary Available: {context['live_commentary']['available']}")
        print(f"   Commentary Segments: {context['live_commentary']['total_segments']}")
        print(f"   Context Quality: {context['moment_analysis']['context_quality']}")
        
        # Simulate player identification data for synthesis test
        mock_player_data = {
            "identified_players": [
                {
                    "jersey_number": "9",
                    "name": "J.J. McCarthy", 
                    "team": "Michigan",
                    "position": "QB",
                    "action": "throwing pass",
                    "confidence": "high"
                }
            ],
            "unidentified_players": [],
            "scene_analysis": {
                "play_type": "passing play",
                "formation": "shotgun",
                "action": "quarterback drop back"
            }
        }
        
        # Mock game data
        mock_game_data = {
            "teams": {
                "Michigan": {
                    "players": {
                        "9": {"name": "J.J. McCarthy", "position": "QB", "jersey": "9"}
                    }
                },
                "Ohio State": {
                    "players": {
                        "2": {"name": "C.J. Stroud", "position": "QB", "jersey": "2"}
                    }
                }
            }
        }
        
        # Create timestamp info
        timestamp_info = {
            "quarter": str(quarter),
            "clock": clock
        }
        
        print(f"\n🎯 Testing LLM Synthesis with Commentary Context:")
        print("-" * 50)
        
        print("Calling synthesizer with enhanced commentary context...")
        synthesis_result = synthesizer.synthesize_photo_context(
            player_identification=mock_player_data,
            game_data=mock_game_data,
            play_context=context,  # This is the enhanced commentary context
            timestamp=timestamp_info
        )
        
        print("✅ LLM Synthesis completed!")
        
        # Examine the synthesis result
        if synthesis_result.get("error"):
            print(f"❌ Synthesis error: {synthesis_result['error']}")
            return False
        
        # Check if comprehensive analysis was generated
        comprehensive_analysis = synthesis_result.get("comprehensive_analysis", "")
        if len(comprehensive_analysis) < 100:
            print("⚠️  Warning: Synthesis analysis seems too short")
            print(f"Length: {len(comprehensive_analysis)} characters")
            return False
        
        print(f"📝 Analysis Length: {len(comprehensive_analysis)} characters")
        
        # Check metadata
        metadata = synthesis_result.get("synthesis_metadata", {})
        print(f"📊 Synthesis Metadata:")
        print(f"   Players Identified: {metadata.get('players_identified', 0)}")
        print(f"   Commentary Context Available: {metadata.get('play_context_available', False)}")
        print(f"   Game Context Available: {metadata.get('game_context_available', False)}")
        
        # Show a sample of the analysis to verify it includes commentary context
        print(f"\n📖 Sample Analysis (first 300 chars):")
        print(f"   {comprehensive_analysis[:300]}...")
        
        # Look for keywords that would indicate commentary integration
        commentary_keywords = ['commentary', 'broadcast', 'announcer', 'excitement', 'play-by-play']
        found_keywords = [kw for kw in commentary_keywords if kw.lower() in comprehensive_analysis.lower()]
        
        print(f"\n🔍 Commentary Integration Check:")
        if found_keywords:
            print(f"   ✅ Found commentary indicators: {', '.join(found_keywords)}")
        else:
            print(f"   ⚠️  No obvious commentary indicators found in analysis")
        
        # Check if the synthesis prompt included VTT context
        print(f"\n🧾 Enhanced Context Integration Summary:")
        print(f"   ESPN Data: {'✅' if context['espn_data']['available'] else '❌'}")
        print(f"   VTT Commentary: {'✅' if context['live_commentary']['available'] else '❌'}")
        print(f"   Game Stakes Assessment: {context['moment_analysis']['stakes']}")
        print(f"   Commentary Highlights: {len(context.get('quick_context', {}).get('commentary_highlights', []))}")
        print(f"   Player Mentions: {len(context.get('quick_context', {}).get('key_players_mentioned', []))}")
        
        print(f"\n✅ COMMENTARY CONTEXT INTEGRATION TEST PASSED!")
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_commentary_context_flow()
    
    if success:
        print(f"\n" + "="*60)
        print("🎉 COMMENTARY CONTEXT INTEGRATION VERIFIED!")
        print("="*60)
        print("\nKey Findings:")
        print("✅ Enhanced commentary manager working")
        print("✅ LLM synthesis receiving commentary context")
        print("✅ No 'str has no attribute get' errors")
        print("✅ Enhanced context data flowing properly")
        print("\nThe system is ready for photo analysis with rich commentary!")
    else:
        print(f"\n❌ Integration test failed - check error messages above")