"""
Player Identification using Claude Vision API
Analyzes game photos to identify players by jersey numbers, team colors, and positions
"""

import os
import base64
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import anthropic
from dotenv import load_dotenv
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from data.player_manager import PlayerDataManager

load_dotenv()

class PlayerIdentifier:
    """Identifies players in college football photos using Claude Vision"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is required")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.player_manager = PlayerDataManager()
    
    def identify_players_in_photo(
        self, 
        image_path: str, 
        teams: List[str] = ["Michigan", "Ohio State"],
        game_timestamp: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Analyze a game photo and identify players
        
        Args:
            image_path: Path to the game photo
            teams: List of team names to identify
            game_timestamp: Optional game timestamp for context
        
        Returns:
            Dictionary with identified players and scene analysis
        """
        print(f"Analyzing photo: {image_path}")
        
        # Read and encode image
        try:
            with open(image_path, "rb") as f:
                image_data = base64.standard_b64encode(f.read()).decode("utf-8")
        except Exception as e:
            return {"error": f"Could not read image: {e}"}
        
        # Build identification prompt with enhanced player data
        prompt = self._build_identification_prompt(teams, game_timestamp)
        
        try:
            # Call Claude Vision API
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
            print("✓ Vision analysis complete")
            
            # Parse and validate response
            return self._parse_identification_response(response_text, teams)
        
        except Exception as e:
            return {"error": f"Vision API call failed: {e}"}
    
    def _build_identification_prompt(
        self, 
        teams: List[str],
        game_timestamp: Optional[Dict[str, str]] = None
    ) -> str:
        """Build comprehensive identification prompt using enhanced player data"""
        
        # Get comprehensive team rosters and colors
        teams_info = ""
        color_guide = ""
        
        for team in teams:
            roster = self.player_manager.get_team_roster(team)
            if roster:
                # Format team roster
                teams_info += f"\n{team.upper()} ROSTER:\n"
                key_players = self.player_manager.get_key_players(team)
                for player in key_players:
                    jersey = player.get("jersey_number", "N/A")
                    name = player.get("name", "Unknown")
                    position = player.get("position", "N/A")
                    stats = player.get("stats_2023", {})
                    
                    teams_info += f"  #{jersey}: {name} ({position})"
                    
                    # Add key stats for context
                    if position == "QB" and stats.get("passing_yards"):
                        teams_info += f" - {stats['passing_yards']} pass yds, {stats.get('passing_tds', 0)} TDs"
                    elif position == "RB" and stats.get("rushing_yards"):
                        teams_info += f" - {stats['rushing_yards']} rush yds, {stats.get('rushing_tds', 0)} TDs"
                    elif position in ["WR", "TE"] and stats.get("receiving_yards"):
                        teams_info += f" - {stats['receiving_yards']} rec yds, {stats.get('receiving_tds', 0)} TDs"
                    elif position in ["LB", "CB", "S"] and stats.get("tackles"):
                        teams_info += f" - {stats['tackles']} tackles, {stats.get('interceptions', 0)} INTs"
                    
                    teams_info += "\n"
                
                # Format team colors
                colors = self.player_manager.get_team_colors_and_uniform_info(team)
                if colors:
                    color_guide += f"\n{team.upper()}:\n"
                    color_guide += f"  Primary: {colors.get('primary', 'N/A')}\n"
                    color_guide += f"  Secondary: {colors.get('secondary', 'N/A')}\n"
                    color_guide += f"  Helmet: {colors.get('helmet_description', 'N/A')}\n"
                    color_guide += f"  Home Jersey: {colors.get('home_jersey', 'N/A')}\n"
        
        prompt = f"""You are analyzing a college football photo to identify players. Use both visual cues and the provided roster information.

═══════════════════════════════════════════════════════
🎨 TEAM IDENTIFICATION GUIDE:
═══════════════════════════════════════════════════════
{color_guide}

═══════════════════════════════════════════════════════
👥 PLAYER ROSTERS:
═══════════════════════════════════════════════════════
{teams_info}

═══════════════════════════════════════════════════════
🔍 YOUR ANALYSIS TASK:
═══════════════════════════════════════════════════════

Carefully examine the photo and provide:

1. **JERSEY NUMBER DETECTION**: Look for visible numbers on jerseys (front, back, shoulders)

2. **TEAM IDENTIFICATION**: Determine each player's team using:
   - Jersey colors and design
   - Helmet style and color
   - Uniform patterns

3. **PLAYER MATCHING**: Match visible jersey numbers to the roster data above

4. **POSITION ANALYSIS**: Based on:
   - Player body type and size
   - Formation position
   - Actions being performed

5. **SCENE DESCRIPTION**: What's happening in the play

═══════════════════════════════════════════════════════
📋 REQUIRED JSON OUTPUT FORMAT:
═══════════════════════════════════════════════════════

Return ONLY this JSON structure (no other text):

{{
  "identified_players": [
    {{
      "jersey_number": "2",
      "name": "Blake Corum",
      "team": "Michigan",
      "position": "RB",
      "confidence": "high",
      "visual_evidence": "clearly visible #2 on navy blue jersey",
      "action": "carrying football through gap in offensive line",
      "location": "center of frame"
    }}
  ],
  "unidentified_players": [
    {{
      "team": "Ohio State", 
      "estimated_position": "LB",
      "reason": "jersey number obscured by other players",
      "description": "scarlet jersey attempting tackle",
      "location": "right side of frame",
      "confidence": "medium"
    }}
  ],
  "scene_analysis": {{
    "play_type": "running play",
    "formation": "I-formation",
    "action": "handoff to running back up the middle",
    "field_position": "approximately 30-yard line based on visible markings",
    "game_situation": "short yardage situation based on player positions",
    "key_matchups": ["RB vs middle linebacker", "offensive line vs defensive front"],
    "momentum": "offense appears to be gaining yards"
  }},
  "technical_details": {{
    "photo_quality": "high",
    "visibility": "good lighting, clear jersey numbers visible",
    "angle": "sideline view showing jersey numbers clearly",
    "timing": "mid-play action captured"
  }}
}}

═══════════════════════════════════════════════════════
🎯 IMPORTANT GUIDELINES:
═══════════════════════════════════════════════════════

- ONLY identify players whose jersey numbers are clearly visible
- Use team colors as primary identification method
- Mark confidence as "high" only if jersey number is crystal clear
- Include detailed visual evidence for each identification
- Be specific about player actions and locations
- Analyze the tactical situation and formations
- If uncertain about a number, mark confidence as "low" or "medium"

Provide ONLY the JSON response, no additional text.
"""
        return prompt
    
    def _format_team_rosters(self, teams: Dict[str, Any]) -> str:
        """Format team rosters for the prompt"""
        formatted = ""
        
        for team_name, team_data in teams.items():
            formatted += f"\n{team_name.upper()}:\n"
            players = team_data.get('players', [])
            
            # Sort by jersey number for easier reference
            try:
                players_sorted = sorted(players, key=lambda x: int(x.get('jersey', '99')))
            except (ValueError, TypeError):
                players_sorted = players
            
            for player in players_sorted:
                jersey = player.get('jersey', 'N/A')
                name = player.get('name', 'Unknown')
                position = player.get('position', 'N/A')
                formatted += f"  #{jersey}: {name} ({position})\n"
        
        return formatted
    
    def _format_team_colors(self, team_colors: Dict[str, Any]) -> str:
        """Format team color guide"""
        formatted = ""
        
        for team, colors in team_colors.items():
            formatted += f"{team.upper()}:\n"
            formatted += f"  Primary: {colors.get('primary', 'N/A')}\n"
            formatted += f"  Secondary: {colors.get('secondary', 'N/A')}\n"
            formatted += f"  Helmet: {colors.get('helmet', 'N/A')}\n"
            formatted += f"  Jersey: {colors.get('jersey', 'N/A')}\n\n"
        
        return formatted
    
    def _parse_identification_response(
        self, 
        response_text: str, 
        teams: List[str]
    ) -> Dict[str, Any]:
        """Parse and validate Claude's identification response"""
        
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_str = response_text
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0].strip()
            
            # Parse JSON
            result = json.loads(json_str)
            
            # Validate and enhance the result
            result = self._validate_and_enhance_result(result, teams)
            
            print(f"✓ Identified {len(result.get('identified_players', []))} players")
            return result
        
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            return {
                "error": "Could not parse identification response",
                "raw_response": response_text,
                "identified_players": [],
                "unidentified_players": [],
                "scene_analysis": {"play_type": "unknown"}
            }
        except Exception as e:
            print(f"Unexpected parsing error: {e}")
            return {
                "error": str(e),
                "raw_response": response_text
            }
    
    def _validate_and_enhance_result(
        self, 
        result: Dict[str, Any], 
        teams: List[str]
    ) -> Dict[str, Any]:
        """Validate identification results and add context"""
        
        # Ensure required fields exist
        if "identified_players" not in result:
            result["identified_players"] = []
        if "unidentified_players" not in result:
            result["unidentified_players"] = []
        if "scene_analysis" not in result:
            result["scene_analysis"] = {}
        
        # Enhance identified players with additional context
        for player in result.get("identified_players", []):
            self._enhance_player_data(player, teams)
        
        # Add metadata
        result["analysis_metadata"] = {
            "total_players_identified": len(result.get("identified_players", [])),
            "total_players_in_frame": len(result.get("identified_players", [])) + len(result.get("unidentified_players", [])),
            "identification_success_rate": self._calculate_success_rate(result)
        }
        
        return result
    
    def _enhance_player_data(self, player: Dict[str, Any], teams: List[str]):
        """Add additional context to identified player"""
        
        jersey = player.get("jersey_number")
        team = player.get("team")
        
        # Find additional player info from enhanced roster
        if team and jersey:
            roster_player = self.player_manager.get_player_by_jersey(team, jersey)
            if roster_player:
                # Update the player's basic info with roster data - CRITICAL FIX
                player["name"] = roster_player.get("name", "Unknown")
                player["position"] = roster_player.get("position", "Unknown")
                
                # Add enhanced roster data
                player["roster_match"] = True
                player["player_id"] = roster_player.get("id")
                player["season_stats"] = roster_player.get("stats_2023", {})
                player["physical_attributes"] = {
                    "height": roster_player.get("height"),
                    "weight": roster_player.get("weight")
                }
                player["key_attributes"] = roster_player.get("key_attributes", [])
                
                print(f"✓ Enhanced player: #{jersey} {player['name']} ({team} {player['position']})")
            else:
                player["roster_match"] = False
                print(f"⚠️ No roster match found for #{jersey} {team}")
    
    def _calculate_success_rate(self, result: Dict[str, Any]) -> float:
        """Calculate identification success rate"""
        identified = len(result.get("identified_players", []))
        total = identified + len(result.get("unidentified_players", []))
        
        if total == 0:
            return 0.0
        
        return round((identified / total) * 100, 1)

# Test function
if __name__ == "__main__":
    # Mock game context for testing
    mock_game_context = {
        "teams": {
            "Michigan": {
                "name": "Michigan",
                "players": [
                    {"jersey": "2", "name": "Blake Corum", "position": "RB"},
                    {"jersey": "9", "name": "J.J. McCarthy", "position": "QB"},
                    {"jersey": "4", "name": "Roman Wilson", "position": "WR"}
                ]
            },
            "Ohio State": {
                "name": "Ohio State", 
                "players": [
                    {"jersey": "2", "name": "Marvin Harrison Jr.", "position": "WR"},
                    {"jersey": "4", "name": "Emeka Egbuka", "position": "WR"}
                ]
            }
        }
    }
    
    try:
        identifier = PlayerIdentifier()
        print("PlayerIdentifier initialized successfully")
        print("Ready to analyze photos with game context")
    except Exception as e:
        print(f"Error initializing PlayerIdentifier: {e}")
        print("Please check your ANTHROPIC_API_KEY in .env file")