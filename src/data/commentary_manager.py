"""
Commentary Data Manager
Handles structured game commentary with fast timestamp-based access
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import re
from datetime import datetime, timedelta

class CommentaryManager:
    """Manages structured commentary data with fast timestamp access"""
    
    def __init__(self, data_dir: str = "data/commentary"):
        self.data_dir = Path(data_dir)
        self.commentary_cache = {}
        self.timestamp_index = {}
        self.play_index = {}
        
        # Load commentary databases
        self._load_commentary_data()
    
    def _load_commentary_data(self):
        """Load all commentary data files"""
        if not self.data_dir.exists():
            print(f"Commentary data directory not found: {self.data_dir}")
            return
        
        for json_file in self.data_dir.glob("*structured.json"):
            try:
                with open(json_file, 'r') as f:
                    commentary_data = json.load(f)
                
                game_id = commentary_data.get("game_info", {}).get("game_id", "unknown")
                self.commentary_cache[game_id] = commentary_data
                
                # Build fast access indices
                self._build_indices(game_id, commentary_data)
                
                total_plays = sum(len(quarter.get("plays", [])) for quarter in commentary_data.get("quarters", {}).values())
                print(f"✓ Loaded {total_plays} plays for game {game_id}")
                
            except Exception as e:
                print(f"Error loading {json_file}: {e}")
    
    def _build_indices(self, game_id: str, commentary_data: Dict):
        """Build fast lookup indices for timestamps and plays"""
        if game_id not in self.timestamp_index:
            self.timestamp_index[game_id] = {}
            self.play_index[game_id] = {}
        
        quarters = commentary_data.get("quarters", {})
        
        for quarter_num, quarter_data in quarters.items():
            plays = quarter_data.get("plays", [])
            
            for play in plays:
                play_id = play.get("play_id")
                timestamp = play.get("timestamp")
                timestamp_seconds = play.get("timestamp_seconds", 0)
                
                # Timestamp index
                if timestamp:
                    self.timestamp_index[game_id][timestamp] = {
                        "quarter": int(quarter_num),
                        "play_id": play_id,
                        "play_data": play
                    }
                
                # Play ID index
                if play_id:
                    self.play_index[game_id][play_id] = play
    
    def get_commentary_until_timestamp(self, game_id: str, quarter: int, clock: str) -> Dict[str, Any]:
        """
        Get all commentary until a specific timestamp
        
        Args:
            game_id: Game identifier
            quarter: Quarter number (1-4)
            clock: Time remaining in MM:SS format
        
        Returns:
            Dictionary with plays until timestamp and context
        """
        if game_id not in self.commentary_cache:
            return {"error": f"No commentary data for game {game_id}"}
        
        commentary = self.commentary_cache[game_id]
        target_seconds = self._clock_to_seconds(clock)
        
        relevant_plays = []
        game_state = {"michigan": 0, "ohio_state": 0}
        
        quarters = commentary.get("quarters", {})
        
        # Process all quarters up to target
        for q in range(1, quarter + 1):
            quarter_key = str(q)
            if quarter_key not in quarters:
                continue
            
            plays = quarters[quarter_key].get("plays", [])
            
            for play in plays:
                play_quarter = q
                play_seconds = play.get("timestamp_seconds", 0)
                
                # Include if before target time
                if (play_quarter < quarter or 
                    (play_quarter == quarter and play_seconds >= target_seconds)):
                    
                    relevant_plays.append(play)
                    
                    # Update game state
                    score_after = play.get("score_after", {})
                    if score_after:
                        game_state.update(score_after)
        
        return {
            "game_info": commentary.get("game_info", {}),
            "plays_until_moment": relevant_plays,
            "current_score": game_state,
            "total_plays": len(relevant_plays),
            "timestamp": f"Q{quarter} {clock}",
            "key_moments": self._get_key_moments_until(game_id, quarter, clock),
            "recent_plays": relevant_plays[-10:] if len(relevant_plays) >= 10 else relevant_plays,
            "scoring_plays": [p for p in relevant_plays if p.get("scoring_play", False)]
        }
    
    def get_play_by_timestamp(self, game_id: str, timestamp: str) -> Optional[Dict[str, Any]]:
        """Get specific play by timestamp"""
        if game_id not in self.timestamp_index:
            return None
        
        return self.timestamp_index[game_id].get(timestamp, {}).get("play_data")
    
    def get_plays_in_timerange(self, game_id: str, start_quarter: int, start_clock: str,
                              end_quarter: int, end_clock: str) -> List[Dict[str, Any]]:
        """Get all plays within a time range"""
        start_seconds = self._clock_to_seconds(start_clock)
        end_seconds = self._clock_to_seconds(end_clock)
        
        if game_id not in self.commentary_cache:
            return []
        
        commentary = self.commentary_cache[game_id]
        plays_in_range = []
        
        quarters = commentary.get("quarters", {})
        
        for q in range(start_quarter, end_quarter + 1):
            quarter_key = str(q)
            if quarter_key not in quarters:
                continue
            
            plays = quarters[quarter_key].get("plays", [])
            
            for play in plays:
                play_seconds = play.get("timestamp_seconds", 0)
                
                # Check if play is in range
                in_range = False
                
                if q == start_quarter and q == end_quarter:
                    # Same quarter - check both bounds
                    in_range = end_seconds <= play_seconds <= start_seconds
                elif q == start_quarter:
                    # Start quarter - check start bound
                    in_range = play_seconds <= start_seconds
                elif q == end_quarter:
                    # End quarter - check end bound  
                    in_range = play_seconds >= end_seconds
                else:
                    # Middle quarters - include all
                    in_range = True
                
                if in_range:
                    plays_in_range.append(play)
        
        return plays_in_range
    
    def get_context_around_timestamp(self, game_id: str, quarter: int, clock: str, 
                                   before_plays: int = 5, after_plays: int = 2) -> Dict[str, Any]:
        """Get context plays before and after a specific timestamp"""
        target_play = self.get_play_by_timestamp(game_id, clock)
        
        if not target_play:
            return {"error": "Timestamp not found"}
        
        target_play_id = target_play.get("play_id")
        
        if game_id not in self.commentary_cache:
            return {"error": "Game not found"}
        
        # Get all plays in order
        all_plays = []
        quarters = self.commentary_cache[game_id].get("quarters", {})
        
        for q_key in sorted(quarters.keys(), key=int):
            plays = quarters[q_key].get("plays", [])
            all_plays.extend(plays)
        
        # Find target play index
        target_index = None
        for i, play in enumerate(all_plays):
            if play.get("play_id") == target_play_id:
                target_index = i
                break
        
        if target_index is None:
            return {"error": "Target play not found"}
        
        # Get context plays
        start_idx = max(0, target_index - before_plays)
        end_idx = min(len(all_plays), target_index + after_plays + 1)
        
        context_plays = all_plays[start_idx:end_idx]
        
        return {
            "target_play": target_play,
            "context_plays": context_plays,
            "plays_before": context_plays[:target_index - start_idx],
            "plays_after": context_plays[target_index - start_idx + 1:],
            "total_context_plays": len(context_plays)
        }
    
    def _clock_to_seconds(self, clock: str) -> int:
        """Convert MM:SS clock to seconds remaining"""
        try:
            if ":" in clock:
                minutes, seconds = map(int, clock.split(":"))
                return minutes * 60 + seconds
            else:
                return int(clock)
        except:
            return 0
    
    def _get_key_moments_until(self, game_id: str, quarter: int, clock: str) -> List[Dict[str, Any]]:
        """Get key moments that occurred until the specified timestamp"""
        commentary = self.commentary_cache.get(game_id, {})
        key_moments = commentary.get("key_moments", [])
        
        target_seconds = self._clock_to_seconds(clock)
        relevant_moments = []
        
        for moment in key_moments:
            moment_quarter = moment.get("quarter", 1)
            moment_clock = moment.get("timestamp", "15:00")
            moment_seconds = self._clock_to_seconds(moment_clock)
            
            # Include if before target timestamp
            if (moment_quarter < quarter or 
                (moment_quarter == quarter and moment_seconds >= target_seconds)):
                relevant_moments.append(moment)
        
        return relevant_moments
    
    def get_player_involvement(self, game_id: str, player_name: str) -> List[Dict[str, Any]]:
        """Get all plays involving a specific player"""
        if game_id not in self.commentary_cache:
            return []
        
        commentary = self.commentary_cache[game_id]
        player_plays = []
        
        quarters = commentary.get("quarters", {})
        
        for quarter_data in quarters.values():
            plays = quarter_data.get("plays", [])
            
            for play in plays:
                players_involved = play.get("players_involved", [])
                description = play.get("description", "")
                
                # Check if player mentioned in play
                if (player_name in players_involved or 
                    player_name.lower() in description.lower()):
                    player_plays.append(play)
        
        return player_plays
    
    def get_game_summary(self, game_id: str) -> Dict[str, Any]:
        """Get comprehensive game summary"""
        if game_id not in self.commentary_cache:
            return {"error": "Game not found"}
        
        commentary = self.commentary_cache[game_id]
        game_info = commentary.get("game_info", {})
        quarters = commentary.get("quarters", {})
        
        # Calculate totals
        total_plays = sum(len(quarter.get("plays", [])) for quarter in quarters.values())
        total_michigan_points = game_info.get("final_score", {}).get("michigan", 0)
        total_ohio_state_points = game_info.get("final_score", {}).get("ohio_state", 0)
        
        # Get key stats
        scoring_plays = []
        all_plays = []
        
        for quarter_data in quarters.values():
            plays = quarter_data.get("plays", [])
            all_plays.extend(plays)
            scoring_plays.extend([p for p in plays if p.get("scoring_play", False)])
        
        # Player performance summary
        player_stats = commentary.get("player_performances", {})
        
        return {
            "game_info": game_info,
            "total_plays": total_plays,
            "final_score": {
                "michigan": total_michigan_points,
                "ohio_state": total_ohio_state_points
            },
            "scoring_plays": scoring_plays,
            "key_moments": commentary.get("key_moments", []),
            "top_performers": self._get_top_performers(player_stats),
            "quarter_summaries": {k: v.get("quarter_summary", {}) for k, v in quarters.items()}
        }
    
    def _get_top_performers(self, player_stats: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract top performing players from stats"""
        performers = []
        
        for player_name, stats in player_stats.items():
            performance_score = 0
            
            # Calculate performance score
            performance_score += stats.get("rushing_yards", 0) * 0.1
            performance_score += stats.get("receiving_yards", 0) * 0.1  
            performance_score += stats.get("passing_yards", 0) * 0.05
            performance_score += stats.get("rushing_tds", 0) * 6
            performance_score += stats.get("receiving_tds", 0) * 6
            performance_score += stats.get("passing_tds", 0) * 4
            
            performers.append({
                "name": player_name,
                "stats": stats,
                "performance_score": performance_score
            })
        
        return sorted(performers, key=lambda x: x["performance_score"], reverse=True)[:5]

# Test usage
if __name__ == "__main__":
    manager = CommentaryManager()
    
    print("=== Commentary Manager Test ===")
    
    game_id = "401525889"
    
    # Test timestamp lookup
    context = manager.get_commentary_until_timestamp(game_id, 1, "10:32")
    if context and not context.get("error"):
        print(f"\nPlays until Q1 10:32: {context['total_plays']}")
        print(f"Score: Michigan {context['current_score']['michigan']} - {context['current_score']['ohio_state']} Ohio State")
        
        print("\nRecent plays:")
        for play in context.get("recent_plays", [])[-3:]:
            print(f"  {play.get('timestamp')} - {play.get('description')}")
    
    # Test game summary
    summary = manager.get_game_summary(game_id)
    if not summary.get("error"):
        print(f"\nGame Summary:")
        print(f"Total plays: {summary['total_plays']}")
        print(f"Final: Michigan {summary['final_score']['michigan']} - {summary['final_score']['ohio_state']} Ohio State")
        print(f"Scoring plays: {len(summary['scoring_plays'])}")