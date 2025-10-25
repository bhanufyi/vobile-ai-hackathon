"""
Context Synthesis Agent
Combines player identification, game data, and play-by-play to create comprehensive photo analysis
"""

import os
import json
from typing import Dict, List, Any, Optional
import anthropic
from dotenv import load_dotenv

load_dotenv()

class GameContextSynthesizer:
    """Synthesizes visual analysis with game context to create comprehensive insights"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is required")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
    
    def synthesize_photo_context(
        self,
        player_identification: Dict[str, Any],
        game_data: Dict[str, Any],
        play_context: Optional[Dict[str, Any]] = None,
        timestamp: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create comprehensive photo analysis by combining all context sources
        
        Args:
            player_identification: Results from PlayerIdentifier
            game_data: Game and roster data from CFB API
            play_context: Play-by-play data (optional)
            timestamp: Game timestamp info (quarter, time)
        
        Returns:
            Comprehensive analysis with narrative and insights
        """
        print("Synthesizing comprehensive photo context...")
        
        # Build synthesis prompt
        prompt = self._build_synthesis_prompt(
            player_identification, 
            game_data, 
            play_context, 
            timestamp
        )
        
        try:
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            analysis_text = message.content[0].text
            
            # Structure the response
            result = {
                "comprehensive_analysis": analysis_text,
                "synthesis_metadata": {
                    "players_identified": len(player_identification.get("identified_players", [])),
                    "total_players_visible": len(player_identification.get("identified_players", [])) + len(player_identification.get("unidentified_players", [])),
                    "game_context_available": bool(game_data),
                    "play_context_available": bool(play_context),
                    "timestamp_provided": bool(timestamp)
                },
                "key_insights": self._extract_key_insights(analysis_text),
                "player_spotlight": self._create_player_spotlight(player_identification, game_data)
            }
            
            print("✓ Context synthesis complete")
            return result
        
        except Exception as e:
            return {
                "error": f"Synthesis failed: {e}",
                "comprehensive_analysis": "Unable to generate analysis due to API error.",
                "synthesis_metadata": {"error": str(e)}
            }
    
    def _build_synthesis_prompt(
        self,
        players: Dict[str, Any],
        game_data: Dict[str, Any], 
        plays: Optional[Dict[str, Any]],
        timestamp: Optional[Dict[str, str]]
    ) -> str:
        """Build comprehensive synthesis prompt"""
        
        # Format visual analysis
        visual_summary = self._format_visual_analysis(players)
        
        # Format game context
        game_summary = self._format_game_context(game_data)
        
        # Format play context if available
        play_summary = self._format_play_context(plays) if plays else "No play-by-play data available"
        
        # Format timestamp
        time_context = self._format_timestamp(timestamp) if timestamp else "No specific timestamp provided"
        
        prompt = f"""You are a premier sports journalist and analyst covering college football. Create a comprehensive, engaging analysis of this game photo that would be valuable for fans, coaches, and media.

═══════════════════════════════════════════════════════
📸 VISUAL ANALYSIS FROM PHOTO:
═══════════════════════════════════════════════════════
{visual_summary}

═══════════════════════════════════════════════════════
🏈 GAME CONTEXT & ROSTERS:
═══════════════════════════════════════════════════════
{game_summary}

═══════════════════════════════════════════════════════
⏱️ TIMESTAMP CONTEXT:
═══════════════════════════════════════════════════════
{time_context}

═══════════════════════════════════════════════════════
🎙️ PLAY-BY-PLAY CONTEXT:
═══════════════════════════════════════════════════════
{play_summary}

═══════════════════════════════════════════════════════
📝 YOUR MISSION - CREATE COMPELLING SPORTS JOURNALISM:
═══════════════════════════════════════════════════════

Write a comprehensive, narrative-driven analysis that brings this moment to life. Structure your response as follows:

## 🎬 THE MOMENT
**What's captured in this frame?**
- Describe the specific action happening in vivid detail
- Who are the key players and what are they doing?
- What type of play is unfolding and why is it significant?

## ⚡ THE CONTEXT  
**How did we get here?**
- What's the game situation (score, time, field position)?
- What story has been building up to this moment?
- How have the key players performed in this game?
- What tactical decisions led to this play?

## 🔥 THE STAKES
**Why this moment matters:**
- What are the immediate consequences of this play?
- How does this fit into the larger game narrative?
- What emotions and pressures are the players feeling?
- What's at stake for each team?

## 🏆 PLAYER SPOTLIGHT
**Individual stories within the play:**
- Focus on identified players: what's their game story?
- How are they contributing to team success/struggle?
- What makes their performance notable in this moment?

## 🧠 TACTICAL BREAKDOWN
**The chess match on the field:**
- What formations and strategies are visible?
- What are the key matchups happening?
- How might this play influence the next few snaps?
- What does this tell us about each team's game plan?

## 🎯 THE BIGGER PICTURE
**Connecting to the rivalry and season:**
- How does this moment reflect the Michigan-Ohio State rivalry?
- What larger storylines does this play represent?
- How might fans and analysts remember this moment?

═══════════════════════════════════════════════════════
✍️ WRITING GUIDELINES:
═══════════════════════════════════════════════════════

- **Be vivid and descriptive**: Paint the scene so readers feel present
- **Use specific details**: Reference jersey numbers, positions, actions
- **Tell a story**: Connect the visual to broader narratives
- **Be insightful**: Offer tactical and strategic observations
- **Stay factual**: Base analysis on provided evidence
- **Engage emotions**: Capture the drama and excitement
- **Write for multiple audiences**: Accessible to fans, valuable to analysts

Create an analysis that would be worthy of Sports Illustrated or ESPN - compelling, insightful, and memorable.
"""
        
        return prompt
    
    def _format_visual_analysis(self, players: Dict[str, Any]) -> str:
        """Format visual analysis from player identification"""
        
        if players.get("error"):
            return f"Error in visual analysis: {players['error']}"
        
        # Identified players
        identified = players.get("identified_players", [])
        unidentified = players.get("unidentified_players", [])
        scene = players.get("scene_analysis", {})
        
        analysis = ""
        
        # Players clearly identified
        if identified:
            analysis += "**IDENTIFIED PLAYERS:**\n"
            for player in identified:
                analysis += f"- #{player.get('jersey_number', 'N/A')} {player.get('name', 'Unknown')} ({player.get('team', 'Unknown')} {player.get('position', 'N/A')})\n"
                analysis += f"  Action: {player.get('action', 'N/A')}\n"
                analysis += f"  Confidence: {player.get('confidence', 'N/A')}\n\n"
        
        # Players visible but not identified
        if unidentified:
            analysis += "**ADDITIONAL PLAYERS IN FRAME:**\n"
            for player in unidentified:
                analysis += f"- {player.get('team', 'Unknown team')} player ({player.get('estimated_position', 'unknown position')})\n"
                analysis += f"  Description: {player.get('description', 'N/A')}\n\n"
        
        # Scene analysis
        if scene:
            analysis += "**SCENE ANALYSIS:**\n"
            analysis += f"- Play Type: {scene.get('play_type', 'Unknown')}\n"
            analysis += f"- Formation: {scene.get('formation', 'Unknown')}\n"
            analysis += f"- Action: {scene.get('action', 'Unknown')}\n"
            if scene.get('field_position'):
                analysis += f"- Field Position: {scene['field_position']}\n"
            if scene.get('key_matchups'):
                analysis += f"- Key Matchups: {', '.join(scene['key_matchups'])}\n"
        
        return analysis
    
    def _format_game_context(self, game_data: Dict[str, Any]) -> str:
        """Format game and roster context"""
        
        if not game_data or game_data.get("error"):
            return "Game context unavailable"
        
        context = ""
        
        # Teams and rosters
        teams = game_data.get("teams", {})
        if teams:
            context += "**TEAM ROSTERS:**\n"
            for team_name, team_info in teams.items():
                # Handle different data structures
                if isinstance(team_info, dict):
                    # New enhanced structure with nested players dict
                    if "players" in team_info and isinstance(team_info["players"], dict):
                        players = list(team_info["players"].values())
                    # Old structure with players list
                    elif "players" in team_info and isinstance(team_info["players"], list):
                        players = team_info.get("players", [])
                    else:
                        players = []
                else:
                    players = []
                    
                context += f"\n{team_name} ({len(players)} players):\n"
                
                # Group by position
                positions = {}
                for player in players:
                    pos = player.get("position", "Unknown")
                    if pos not in positions:
                        positions[pos] = []
                    positions[pos].append(player)
                
                for pos, pos_players in positions.items():
                    context += f"  {pos}: "
                    names = []
                    for p in pos_players:
                        jersey = p.get('jersey') or p.get('jersey_number', 'N/A')
                        name = p.get('name', 'Unknown')
                        names.append(f"#{jersey} {name}")
                    context += ", ".join(names) + "\n"
        
        # Total player count
        total_players = game_data.get("total_players", 0)
        context += f"\n**TOTAL PLAYERS IN GAME:** {total_players}\n"
        
        return context
    
    def _format_play_context(self, plays: Optional[Dict[str, Any]]) -> str:
        """Format play-by-play context"""
        
        if not plays:
            return "No play-by-play data available"
        
        # Handle different play context structures
        play_list = []
        if isinstance(plays, dict):
            # Enhanced commentary structure from EnhancedCommentaryManager
            if "espn_data" in plays and "recent_plays" in plays["espn_data"]:
                play_list = plays["espn_data"]["recent_plays"]
            # Traditional ESPN structure
            elif "plays_until_moment" in plays:
                play_list = plays.get("plays_until_moment", [])
            elif "recent_plays" in plays:
                play_list = plays.get("recent_plays", [])
            elif "plays" in plays:
                play_list = plays.get("plays", [])
        
        # If no ESPN plays available, try to use commentary segments as context
        if not play_list and isinstance(plays, dict) and "live_commentary" in plays:
            commentary_segments = plays["live_commentary"].get("leading_up", [])[:5]
            if commentary_segments:
                context = "**LIVE COMMENTARY CONTEXT:**\n"
                for segment in commentary_segments:
                    if isinstance(segment, dict):
                        game_time = segment.get('estimated_game_time', 'Unknown')
                        text = segment.get('text', 'No text')[:100]
                        context += f"{game_time}: {text}...\n"
                return context
        
        if not play_list:
            return "No plays available in context"
        
        context = "**RECENT PLAYS:**\n"
        
        # Show last 5 plays for context
        recent_plays = play_list[-5:] if len(play_list) >= 5 else play_list
        
        for play in recent_plays:
            # Handle case where play might be a string instead of dict
            if isinstance(play, str):
                context += f"Play: {play}\n"
                continue
            elif not isinstance(play, dict):
                continue
                
            quarter = play.get("quarter", "N/A")
            
            # Handle different clock formats
            clock = play.get("clock", play.get("timestamp", "0:00"))
            if isinstance(clock, int):
                # Convert seconds to MM:SS format
                minutes = clock // 60
                seconds = clock % 60
                time_str = f"{minutes}:{seconds:02d}"
            else:
                # Already in string format
                time_str = str(clock)
            
            # Handle different team field names
            team = (play.get("offense_team") or 
                   play.get("possession") or 
                   play.get("team", "Unknown"))
            
            # Handle different description field names
            play_text = (play.get("play_text") or 
                        play.get("description") or 
                        play.get("text", "No description"))
            
            context += f"Q{quarter} {time_str} - {team}: {play_text}\n"
        
        context += f"\n**TOTAL PLAYS ANALYZED:** {len(play_list)}\n"
        
        return context
    
    def _format_timestamp(self, timestamp: Dict[str, str]) -> str:
        """Format timestamp context"""
        
        if not timestamp or not isinstance(timestamp, dict):
            return "**GAME TIME:** Not specified"
        
        quarter = timestamp.get("quarter", "Unknown")
        clock = timestamp.get("clock", "Unknown")
        
        return f"**GAME TIME:** Quarter {quarter}, {clock} remaining"
    
    def _extract_key_insights(self, analysis_text: str) -> List[str]:
        """Extract key insights from the analysis"""
        
        # Handle None or empty analysis text
        if not analysis_text:
            return []
        
        # Simple keyword-based extraction
        insights = []
        
        try:
            # Look for common insight patterns
            lines = analysis_text.split('\n')
            
            for line in lines:
                line = line.strip()
                # Look for lines that start with insight indicators
                if any(starter in line.lower() for starter in [
                    'this moment reveals',
                    'notably,',
                    'significantly,',
                    'this play demonstrates',
                    'the key insight',
                    'what\'s particularly interesting'
                ]):
                    insights.append(line)
            
            # Fallback: extract sentences with strategic keywords
            if not insights:
                strategic_keywords = ['strategy', 'tactical', 'formation', 'matchup', 'momentum']
                sentences = analysis_text.split('.')
                
                for sentence in sentences:
                    if sentence and any(keyword in sentence.lower() for keyword in strategic_keywords):
                        insights.append(sentence.strip() + '.')
        
        except Exception as e:
            print(f"Error extracting insights: {e}")
            return []
        
        return insights[:5] if insights else []  # Return top 5 insights or empty list
    
    def _create_player_spotlight(
        self, 
        players: Dict[str, Any], 
        game_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Create spotlight information for identified players"""
        
        spotlights = []
        identified = players.get("identified_players", [])
        
        for player in identified:
            jersey = player.get("jersey_number")
            name = player.get("name")
            team = player.get("team")
            position = player.get("position")
            action = player.get("action")
            
            spotlight = {
                "name": name,
                "jersey": jersey,
                "team": team,
                "position": position,
                "current_action": action,
                "confidence": player.get("confidence", "medium"),
                "significance": f"Key {position} for {team} making impactful play"
            }
            
            # Add roster context if available
            if game_data.get("teams") and team:
                team_data = game_data["teams"].get(team, {})
                roster = team_data.get("players", {})
                
                # Handle both dict and list roster formats
                if isinstance(roster, dict):
                    # Dictionary format: {"9": {"name": "J.J. McCarthy", ...}}
                    roster_player = roster.get(str(jersey))
                    if roster_player and "stats" in roster_player:
                        spotlight["season_context"] = "Strong statistical performance this season"
                elif isinstance(roster, list):
                    # List format: [{"jersey": "9", "name": "J.J. McCarthy", ...}, ...]
                    for roster_player in roster:
                        if isinstance(roster_player, dict) and roster_player.get("jersey") == jersey:
                            if "stats" in roster_player:
                                spotlight["season_context"] = "Strong statistical performance this season"
                            break
            
            spotlights.append(spotlight)
        
        return spotlights

# Test function
if __name__ == "__main__":
    try:
        synthesizer = GameContextSynthesizer()
        print("Context Synthesizer initialized successfully")
        print("Ready to create comprehensive photo analysis")
    except Exception as e:
        print(f"Error initializing Context Synthesizer: {e}")
        print("Please check your ANTHROPIC_API_KEY in .env file")