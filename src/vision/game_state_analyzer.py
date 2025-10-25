"""
Game State Analyzer using Computer Vision
Determines game timing, score, and context from photo visual cues
"""

import os
import base64
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import anthropic
from dotenv import load_dotenv
import re

load_dotenv()

class GameStateAnalyzer:
    """Analyzes photos to determine game state, timing, and context"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is required")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
    
    def analyze_game_state_from_photo(
        self, 
        image_path: str,
        teams: List[str] = ["Michigan", "Ohio State"]
    ) -> Dict[str, Any]:
        """
        Analyze photo to determine game state, timing, score, and context
        
        Args:
            image_path: Path to game photo
            teams: Teams playing in the game
        
        Returns:
            Dictionary with game state analysis including timing and score
        """
        print(f"Analyzing game state from photo: {image_path}")
        
        # Read and encode image
        try:
            with open(image_path, "rb") as f:
                image_data = base64.standard_b64encode(f.read()).decode("utf-8")
        except Exception as e:
            return {"error": f"Could not read image: {e}"}
        
        # Build comprehensive analysis prompt
        prompt = self._build_game_state_prompt(teams)
        
        try:
            # Call Claude Vision API for game state analysis
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2048,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": image_data,
                            },
                        },
                        {"type": "text", "text": prompt}
                    ],
                }],
            )
            
            response_text = message.content[0].text
            print("✓ Game state analysis complete")
            
            # Parse and structure the response
            return self._parse_game_state_response(response_text, teams)
        
        except Exception as e:
            return {"error": f"Game state analysis failed: {e}"}
    
    def _build_game_state_prompt(self, teams: List[str]) -> str:
        """Build comprehensive prompt for game state detection"""
        
        teams_str = " vs ".join(teams)
        
        prompt = f"""You are analyzing a college football photo from a {teams_str} game to determine the game state and timing.

═══════════════════════════════════════════════════════
🎯 YOUR MISSION - GAME STATE DETECTION:
═══════════════════════════════════════════════════════

Carefully examine this photo for visual cues about:

🕐 **TIMING INFORMATION:**
- Look for visible clocks, scoreboards, or timing displays
- Quarter information (Q1, Q2, Q3, Q4, OT)
- Time remaining in quarter (MM:SS format)
- Game clock position/visibility

📊 **SCORE INFORMATION:**
- Visible scoreboards showing team scores
- Score displays on stadium boards
- Any score graphics or overlays
- Team names and current scores

🏟️ **GAME CONTEXT CLUES:**
- Field position and yard markers
- Down and distance markers
- Crowd energy and reactions
- Lighting conditions (day/night/late afternoon)
- Weather conditions visible
- Stadium atmosphere indicators

🎯 **SITUATIONAL CONTEXT:**
- Momentum indicators (celebrating players, crowd reactions)
- Game situation (close game, blowout, crucial moment)
- Team body language and positioning
- Special situations (red zone, two-minute warning, etc.)

⚡ **PLAY SITUATION:**
- Current play context (offense vs defense alignment)
- Field position relative to end zones
- Down and distance if visible
- Formation and tactical setup

═══════════════════════════════════════════════════════
📋 REQUIRED JSON OUTPUT FORMAT:
═══════════════════════════════════════════════════════

Analyze the photo and return ONLY this JSON structure:

{{
  "timing": {{
    "quarter": "estimated quarter number (1-4) or 'unknown'",
    "clock": "estimated time remaining in MM:SS format or 'unknown'",
    "confidence": "high/medium/low based on visual evidence",
    "evidence": "describe what visual cues led to this timing estimate"
  }},
  "score": {{
    "home_team": "team name",
    "home_score": "visible score or 'unknown'",
    "away_team": "team name", 
    "away_score": "visible score or 'unknown'",
    "confidence": "high/medium/low based on visual evidence",
    "evidence": "describe visible scoreboards or score displays"
  }},
  "field_position": {{
    "yard_line": "estimated yard line or 'unknown'",
    "field_side": "which team's side of field or 'midfield'",
    "red_zone": "boolean - is play in red zone (within 20 yards)?",
    "evidence": "describe yard markers or field position indicators"
  }},
  "game_situation": {{
    "down": "estimated down (1-4) or 'unknown'",
    "distance": "estimated yards to first down or 'unknown'", 
    "possession": "team with possession or 'unknown'",
    "situation_type": "normal/red_zone/two_minute_drill/goal_line/etc",
    "evidence": "describe down markers or situational cues"
  }},
  "atmosphere": {{
    "crowd_energy": "high/medium/low/unknown",
    "game_flow": "close_game/blowout/momentum_shift/unknown",
    "weather": "clear/cloudy/rain/snow/unknown",
    "lighting": "daylight/afternoon/evening/night/unknown",
    "evidence": "describe atmospheric and environmental cues"
  }},
  "confidence_overall": {{
    "timing_reliability": "how confident are you in timing estimates (1-10)",
    "score_reliability": "how confident are you in score estimates (1-10)", 
    "context_reliability": "how confident are you in situational context (1-10)",
    "recommendation": "should this analysis be used as-is or manually verified?"
  }}
}}

═══════════════════════════════════════════════════════
🔍 ANALYSIS GUIDELINES:
═══════════════════════════════════════════════════════

1. **Be Conservative:** If you can't clearly see timing/score info, mark as "unknown"
2. **Evidence-Based:** Always explain what visual evidence supports your conclusions
3. **Context Clues:** Use field position, crowd reactions, lighting to estimate timing
4. **Confidence Levels:** 
   - HIGH: Clear scoreboard/clock visible
   - MEDIUM: Strong contextual evidence
   - LOW: Educated guess based on limited cues
5. **Game Flow:** Assess if this looks like early game, critical moment, or late game

Return ONLY the JSON response, no other text."""
        
        return prompt
    
    def _parse_game_state_response(
        self, 
        response_text: str, 
        teams: List[str]
    ) -> Dict[str, Any]:
        """Parse Claude's game state analysis response"""
        
        try:
            # Extract JSON from response
            json_str = response_text
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0].strip()
            
            # Parse JSON
            result = json.loads(json_str)
            
            # Validate and enhance the result
            result = self._validate_game_state_result(result, teams)
            
            return result
        
        except json.JSONDecodeError as e:
            print(f"JSON parsing error in game state analysis: {e}")
            return {
                "error": "Could not parse game state analysis",
                "raw_response": response_text,
                "timing": {"quarter": "unknown", "clock": "unknown", "confidence": "low"},
                "score": {"home_score": "unknown", "away_score": "unknown", "confidence": "low"}
            }
        except Exception as e:
            print(f"Unexpected error in game state parsing: {e}")
            return {
                "error": str(e),
                "raw_response": response_text
            }
    
    def _validate_game_state_result(
        self, 
        result: Dict[str, Any], 
        teams: List[str]
    ) -> Dict[str, Any]:
        """Validate and enhance game state analysis results"""
        
        # Ensure all required sections exist
        required_sections = ['timing', 'score', 'field_position', 'game_situation', 'atmosphere', 'confidence_overall']
        
        for section in required_sections:
            if section not in result:
                result[section] = {}
        
        # Validate timing section
        timing = result.get('timing', {})
        if 'quarter' not in timing:
            timing['quarter'] = 'unknown'
        if 'clock' not in timing:
            timing['clock'] = 'unknown'
        if 'confidence' not in timing:
            timing['confidence'] = 'low'
        
        # Validate score section  
        score = result.get('score', {})
        if 'home_team' not in score and len(teams) >= 1:
            score['home_team'] = teams[0]
        if 'away_team' not in score and len(teams) >= 2:
            score['away_team'] = teams[1]
        if 'home_score' not in score:
            score['home_score'] = 'unknown'
        if 'away_score' not in score:
            score['away_score'] = 'unknown'
        if 'confidence' not in score:
            score['confidence'] = 'low'
        
        # Convert numeric scores from strings if needed
        for score_key in ['home_score', 'away_score']:
            if score_key in score and isinstance(score[score_key], str):
                if score[score_key].isdigit():
                    score[score_key] = int(score[score_key])
        
        # Add analysis metadata
        result['analysis_metadata'] = {
            "analyzed_at": Path.cwd().name,  # Current working directory as context
            "teams_analyzed": teams,
            "has_timing_info": timing.get('quarter') != 'unknown' or timing.get('clock') != 'unknown',
            "has_score_info": score.get('home_score') != 'unknown' or score.get('away_score') != 'unknown',
            "overall_confidence": self._calculate_overall_confidence(result)
        }
        
        return result
    
    def _calculate_overall_confidence(self, result: Dict[str, Any]) -> str:
        """Calculate overall confidence in the analysis"""
        
        confidence_scores = []
        
        # Timing confidence
        timing_conf = result.get('timing', {}).get('confidence', 'low')
        timing_score = {'high': 3, 'medium': 2, 'low': 1}.get(timing_conf, 1)
        confidence_scores.append(timing_score)
        
        # Score confidence
        score_conf = result.get('score', {}).get('confidence', 'low') 
        score_score = {'high': 3, 'medium': 2, 'low': 1}.get(score_conf, 1)
        confidence_scores.append(score_score)
        
        # Calculate average
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 1
        
        if avg_confidence >= 2.5:
            return 'high'
        elif avg_confidence >= 1.5:
            return 'medium'
        else:
            return 'low'
    
    def extract_game_timestamp(self, game_state: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """
        Extract usable timestamp from game state analysis
        
        Returns:
            Dictionary with quarter and clock if available, None otherwise
        """
        timing = game_state.get('timing', {})
        quarter = timing.get('quarter')
        clock = timing.get('clock')
        confidence = timing.get('confidence', 'low')
        
        # Only return timestamp if we have reasonable confidence
        if confidence in ['high', 'medium'] and quarter != 'unknown' and clock != 'unknown':
            # Clean up the values
            try:
                # Extract numeric quarter
                if isinstance(quarter, str):
                    quarter_num = re.search(r'(\d+)', quarter)
                    quarter = quarter_num.group(1) if quarter_num else quarter
                
                # Validate clock format
                if isinstance(clock, str) and ':' in clock:
                    return {
                        "quarter": str(quarter),
                        "clock": str(clock),
                        "confidence": confidence
                    }
            except:
                pass
        
        return None
    
    def estimate_game_progress(self, game_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Estimate overall game progress and context from state analysis
        """
        timing = game_state.get('timing', {})
        score = game_state.get('score', {})
        atmosphere = game_state.get('atmosphere', {})
        
        # Estimate game progress percentage
        quarter = timing.get('quarter', 'unknown')
        clock = timing.get('clock', 'unknown')
        
        progress_estimate = 0
        if quarter != 'unknown' and isinstance(quarter, (str, int)):
            try:
                q_num = int(quarter) if isinstance(quarter, int) else int(re.search(r'(\d+)', str(quarter)).group(1))
                progress_estimate = (q_num - 1) * 25  # 25% per quarter
                
                if clock != 'unknown' and ':' in str(clock):
                    minutes, seconds = map(int, str(clock).split(':'))
                    time_elapsed_in_quarter = (15 * 60) - (minutes * 60 + seconds)
                    quarter_progress = (time_elapsed_in_quarter / (15 * 60)) * 25
                    progress_estimate += quarter_progress
            except:
                progress_estimate = 50  # Default to mid-game
        
        # Analyze game closeness
        game_closeness = "unknown"
        if (score.get('home_score') != 'unknown' and 
            score.get('away_score') != 'unknown'):
            try:
                home_score = int(score['home_score'])
                away_score = int(score['away_score'])
                score_diff = abs(home_score - away_score)
                
                if score_diff <= 3:
                    game_closeness = "very_close"
                elif score_diff <= 7:
                    game_closeness = "close"
                elif score_diff <= 14:
                    game_closeness = "moderate"
                else:
                    game_closeness = "blowout"
            except:
                pass
        
        return {
            "estimated_progress_percent": min(100, max(0, progress_estimate)),
            "game_stage": self._determine_game_stage(progress_estimate),
            "game_closeness": game_closeness,
            "high_stakes_moment": self._is_high_stakes_moment(game_state),
            "recommended_commentary_depth": self._recommend_commentary_depth(game_state)
        }
    
    def _determine_game_stage(self, progress: float) -> str:
        """Determine what stage of game we're in"""
        if progress <= 25:
            return "early_game"
        elif progress <= 50:
            return "second_quarter"
        elif progress <= 75:
            return "third_quarter"
        elif progress <= 95:
            return "fourth_quarter"
        else:
            return "final_moments"
    
    def _is_high_stakes_moment(self, game_state: Dict[str, Any]) -> bool:
        """Determine if this appears to be a high-stakes moment"""
        
        # Check for red zone situation
        field_pos = game_state.get('field_position', {})
        if field_pos.get('red_zone', False):
            return True
        
        # Check for late game timing
        timing = game_state.get('timing', {})
        quarter = timing.get('quarter', 'unknown')
        try:
            if isinstance(quarter, str) and '4' in quarter:
                return True
        except:
            pass
        
        # Check atmosphere
        atmosphere = game_state.get('atmosphere', {})
        if atmosphere.get('crowd_energy') == 'high':
            return True
        
        return False
    
    def _recommend_commentary_depth(self, game_state: Dict[str, Any]) -> str:
        """Recommend how much commentary context to fetch"""
        
        confidence = game_state.get('confidence_overall', {})
        timing_conf = confidence.get('timing_reliability', 1)
        
        if timing_conf >= 8:
            return "precise"  # Can get exact moment commentary
        elif timing_conf >= 5:
            return "estimated"  # Get broader time range
        else:
            return "general"  # Use general game summary

# Test the game state analyzer
if __name__ == "__main__":
    try:
        analyzer = GameStateAnalyzer()
        print("GameStateAnalyzer initialized successfully")
        print("Ready to analyze photos for game timing and context")
        
        # Note: Actual testing would require a sample image file
        print("To test: analyzer.analyze_game_state_from_photo('path/to/photo.jpg')")
        
    except Exception as e:
        print(f"Error initializing GameStateAnalyzer: {e}")
        print("Please check your ANTHROPIC_API_KEY in .env file")