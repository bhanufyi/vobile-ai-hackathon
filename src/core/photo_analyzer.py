"""
Integrated Photo Analyzer
Combines visual analysis, game state detection, and commentary retrieval
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Any

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from vision.player_identifier import PlayerIdentifier
from vision.game_state_analyzer import GameStateAnalyzer
from data.player_manager import PlayerDataManager
from synthesis.context_synthesizer import GameContextSynthesizer
from api.espn_client import ESPNClient
from data.commentary_storage import CommentaryStorage

class IntegratedPhotoAnalyzer:
    """
    Complete photo analysis system that:
    1. Analyzes photo for players and game state
    2. Determines timestamp from visual cues
    3. Fetches relevant commentary data
    4. Provides comprehensive context
    """
    
    def __init__(self, anthropic_api_key: str):
        print("Initializing Integrated Photo Analyzer...")
        
        # Initialize all components
        self.player_identifier = PlayerIdentifier(anthropic_api_key)
        self.game_state_analyzer = GameStateAnalyzer(anthropic_api_key)
        self.player_manager = PlayerDataManager()
        self.context_synthesizer = GameContextSynthesizer(anthropic_api_key)
        self.espn_client = ESPNClient()
        self.commentary_storage = CommentaryStorage()
        
        print("✓ All components initialized")
    
    def analyze_photo_complete(
        self,
        image_path: str,
        teams: List[str] = ["Michigan", "Ohio State"],
        game_id: Optional[str] = None,
        force_refresh_commentary: bool = False
    ) -> Dict[str, Any]:
        """
        Complete photo analysis with automatic timestamp detection and commentary retrieval
        
        Args:
            image_path: Path to game photo
            teams: Teams in the game
            game_id: ESPN game ID (will auto-detect if not provided)
            force_refresh_commentary: Whether to fetch fresh commentary data
        
        Returns:
            Comprehensive analysis results
        """
        print(f"🔍 Starting complete photo analysis: {image_path}")
        
        results = {
            "image_path": image_path,
            "teams": teams,
            "analysis_stages": {},
            "errors": []
        }
        
        # Stage 1: Visual Player Identification
        print("\n📸 Stage 1: Player Identification...")
        try:
            player_analysis = self.player_identifier.identify_players_in_photo(
                image_path, teams
            )
            results["analysis_stages"]["player_identification"] = player_analysis
            
            if player_analysis.get("error"):
                results["errors"].append(f"Player identification: {player_analysis['error']}")
            else:
                identified_count = len(player_analysis.get("identified_players", []))
                print(f"✓ Identified {identified_count} players")
                
        except Exception as e:
            error_msg = f"Player identification failed: {e}"
            results["errors"].append(error_msg)
            results["analysis_stages"]["player_identification"] = {"error": error_msg}
        
        # Stage 2: Game State Analysis  
        print("\n⏰ Stage 2: Game State & Timestamp Detection...")
        try:
            game_state = self.game_state_analyzer.analyze_game_state_from_photo(
                image_path, teams
            )
            results["analysis_stages"]["game_state"] = game_state
            
            if game_state.get("error"):
                results["errors"].append(f"Game state analysis: {game_state['error']}")
            else:
                # Extract timestamp if available
                timestamp = self.game_state_analyzer.extract_game_timestamp(game_state)
                results["detected_timestamp"] = timestamp
                
                timing = game_state.get("timing", {})
                score = game_state.get("score", {})
                print(f"✓ Game state: Q{timing.get('quarter', '?')} {timing.get('clock', '?:??')}")
                print(f"✓ Estimated score: {score.get('home_score', '?')} - {score.get('away_score', '?')}")
                
        except Exception as e:
            error_msg = f"Game state analysis failed: {e}"
            results["errors"].append(error_msg)
            results["analysis_stages"]["game_state"] = {"error": error_msg}
        
        # Stage 3: Game ID Detection and Commentary Retrieval
        print("\n🏈 Stage 3: Commentary Data Retrieval...")
        
        if not game_id:
            # Try to find the game automatically
            game_id = self.espn_client.find_michigan_ohio_state_game(2023)
            if game_id:
                print(f"✓ Auto-detected game ID: {game_id}")
            else:
                print("⚠️ Could not auto-detect game ID")
        
        commentary_context = None
        
        if game_id:
            try:
                # Check if we need to fetch/refresh commentary data
                existing_data = self.commentary_storage.load_processed_commentary(game_id)
                
                if not existing_data or force_refresh_commentary:
                    print("📡 Fetching fresh commentary from ESPN...")
                    
                    # Fetch from ESPN
                    espn_commentary = self.espn_client.get_game_commentary(game_id)
                    
                    if not espn_commentary.get("error"):
                        # Store in our system
                        self.commentary_storage.store_espn_commentary(
                            game_id, espn_commentary, overwrite=True
                        )
                        print("✓ Commentary data stored")
                    else:
                        print(f"⚠️ ESPN API error: {espn_commentary['error']}")
                
                # Get commentary context based on detected timestamp
                detected_timestamp = results.get("detected_timestamp")
                
                if detected_timestamp:
                    quarter = int(detected_timestamp["quarter"])
                    clock = detected_timestamp["clock"]
                    
                    commentary_context = self.commentary_storage.get_commentary_until_timestamp(
                        game_id, quarter, clock
                    )
                    
                    print(f"✓ Retrieved {commentary_context.get('total_plays', 0)} plays until {clock}")
                else:
                    # Get general game summary if no specific timestamp
                    commentary_context = self.commentary_storage.get_game_summary(game_id)
                    print("✓ Retrieved general game summary")
                    
                results["analysis_stages"]["commentary"] = commentary_context
                
            except Exception as e:
                error_msg = f"Commentary retrieval failed: {e}"
                results["errors"].append(error_msg)
                results["analysis_stages"]["commentary"] = {"error": error_msg}
        
        # Stage 4: Context Synthesis
        print("\n✨ Stage 4: Context Synthesis...")
        try:
            # Prepare enhanced game data
            enhanced_game_data = {
                "teams": {
                    team: self.player_manager.get_team_roster(team) for team in teams
                },
                "total_players": sum(
                    len(self.player_manager.get_team_roster(team).get('players', {})) 
                    for team in teams
                )
            }
            
            # Synthesize comprehensive analysis
            synthesis_result = self.context_synthesizer.synthesize_photo_context(
                player_analysis,
                enhanced_game_data,
                commentary_context,
                detected_timestamp
            )
            
            results["analysis_stages"]["synthesis"] = synthesis_result
            
            if synthesis_result.get("error"):
                results["errors"].append(f"Context synthesis: {synthesis_result['error']}")
            else:
                print("✓ Comprehensive analysis complete")
                
        except Exception as e:
            error_msg = f"Context synthesis failed: {e}"
            results["errors"].append(error_msg)
            results["analysis_stages"]["synthesis"] = {"error": error_msg}
        
        # Stage 5: Generate Final Summary
        print("\n📋 Stage 5: Final Summary Generation...")
        try:
            final_summary = self._generate_final_summary(results)
            results["final_summary"] = final_summary
            
        except Exception as e:
            error_msg = f"Final summary generation failed: {e}"
            results["errors"].append(error_msg)
        
        # Analysis complete
        success_rate = self._calculate_success_rate(results)
        results["analysis_metadata"] = {
            "total_stages": 5,
            "successful_stages": sum(1 for stage in results["analysis_stages"].values() 
                                   if not stage.get("error")),
            "error_count": len(results["errors"]),
            "success_rate": success_rate,
            "overall_status": "success" if success_rate >= 0.6 else "partial" if success_rate >= 0.4 else "failed"
        }
        
        print(f"\n🎯 Analysis Complete!")
        print(f"Success Rate: {success_rate:.1%}")
        print(f"Status: {results['analysis_metadata']['overall_status'].upper()}")
        
        if results["errors"]:
            print(f"Errors encountered: {len(results['errors'])}")
            for error in results["errors"]:
                print(f"  ⚠️ {error}")
        
        return results
    
    def _generate_final_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate final summary of all analysis results"""
        
        player_analysis = results.get("analysis_stages", {}).get("player_identification", {})
        game_state = results.get("analysis_stages", {}).get("game_state", {})
        commentary = results.get("analysis_stages", {}).get("commentary", {})
        synthesis = results.get("analysis_stages", {}).get("synthesis", {})
        
        # Extract key information
        identified_players = player_analysis.get("identified_players", [])
        timing = game_state.get("timing", {})
        score = game_state.get("score", {})
        
        summary = {
            "key_findings": {
                "players_identified": len(identified_players),
                "estimated_timing": f"Q{timing.get('quarter', '?')} {timing.get('clock', '?:??')}",
                "estimated_score": f"{score.get('home_score', '?')} - {score.get('away_score', '?')}",
                "plays_analyzed": commentary.get("total_plays", 0) if commentary else 0
            },
            "player_highlights": [
                f"#{p.get('jersey_number', '?')} {p.get('name', 'Unknown')} ({p.get('team', '?')})"
                for p in identified_players[:5]
            ],
            "context_summary": synthesis.get("comprehensive_analysis", "")[:500] + "..." 
                              if synthesis.get("comprehensive_analysis") else "Context analysis unavailable",
            "confidence_assessment": {
                "player_identification": self._assess_confidence(player_analysis),
                "timing_detection": self._assess_confidence(game_state),
                "commentary_context": self._assess_confidence(commentary),
                "overall_reliability": results.get("analysis_metadata", {}).get("success_rate", 0)
            }
        }
        
        return summary
    
    def _assess_confidence(self, analysis_result: Dict[str, Any]) -> str:
        """Assess confidence level of an analysis result"""
        if analysis_result.get("error"):
            return "failed"
        
        # Look for confidence indicators in the result
        confidence_indicators = []
        
        # Check for explicit confidence fields
        if "confidence" in analysis_result:
            conf = analysis_result["confidence"]
            if isinstance(conf, str):
                return conf
            elif isinstance(conf, dict):
                confidence_indicators.extend(conf.values())
        
        # Check for confidence in nested structures
        for key, value in analysis_result.items():
            if isinstance(value, dict) and "confidence" in value:
                conf = value["confidence"]
                confidence_indicators.append(conf)
        
        # Calculate overall confidence
        if confidence_indicators:
            conf_scores = []
            for conf in confidence_indicators:
                if conf == "high":
                    conf_scores.append(3)
                elif conf == "medium":
                    conf_scores.append(2)
                elif conf == "low":
                    conf_scores.append(1)
            
            if conf_scores:
                avg_score = sum(conf_scores) / len(conf_scores)
                if avg_score >= 2.5:
                    return "high"
                elif avg_score >= 1.5:
                    return "medium"
                else:
                    return "low"
        
        # Default assessment based on presence of data
        if analysis_result:
            return "medium"
        else:
            return "low"
    
    def _calculate_success_rate(self, results: Dict[str, Any]) -> float:
        """Calculate overall analysis success rate"""
        stages = results.get("analysis_stages", {})
        
        if not stages:
            return 0.0
        
        successful_stages = sum(1 for stage in stages.values() if not stage.get("error"))
        total_stages = len(stages)
        
        return successful_stages / total_stages if total_stages > 0 else 0.0
    
    def quick_analyze(
        self,
        image_path: str,
        teams: List[str] = ["Michigan", "Ohio State"]
    ) -> Dict[str, Any]:
        """
        Quick analysis focusing on player identification and basic game state
        (Skips comprehensive commentary retrieval for faster results)
        """
        print(f"🚀 Quick photo analysis: {image_path}")
        
        # Just do player identification and game state
        try:
            player_analysis = self.player_identifier.identify_players_in_photo(image_path, teams)
            game_state = self.game_state_analyzer.analyze_game_state_from_photo(image_path, teams)
            
            return {
                "players": player_analysis,
                "game_state": game_state,
                "quick_summary": {
                    "players_found": len(player_analysis.get("identified_players", [])),
                    "timing": f"Q{game_state.get('timing', {}).get('quarter', '?')} {game_state.get('timing', {}).get('clock', '?:??')}",
                    "estimated_score": f"{game_state.get('score', {}).get('home_score', '?')} - {game_state.get('score', {}).get('away_score', '?')}"
                }
            }
        except Exception as e:
            return {"error": f"Quick analysis failed: {e}"}

# Test the integrated analyzer
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    
    if api_key:
        try:
            analyzer = IntegratedPhotoAnalyzer(api_key)
            print("✅ Integrated Photo Analyzer ready!")
            print("\nTo use:")
            print("  result = analyzer.analyze_photo_complete('path/to/photo.jpg')")
            print("  quick = analyzer.quick_analyze('path/to/photo.jpg')")
        except Exception as e:
            print(f"❌ Error initializing analyzer: {e}")
    else:
        print("❌ ANTHROPIC_API_KEY not found in environment")