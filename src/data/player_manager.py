"""
Player Data Manager
Handles comprehensive player database with jersey numbers, stats, and identification details
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import re

class PlayerDataManager:
    """Manages comprehensive player data for fast lookup and identification"""
    
    def __init__(self, data_dir: str = "data/players"):
        self.data_dir = Path(data_dir)
        self.player_cache = {}
        self.jersey_lookup = {}
        self.team_data = {}
        
        # Load all available team data
        self._load_player_databases()
    
    def _load_player_databases(self):
        """Load all player database files"""
        if not self.data_dir.exists():
            print(f"Player data directory not found: {self.data_dir}")
            return
        
        # Load all JSON files in player data directory
        for json_file in self.data_dir.glob("*.json"):
            try:
                with open(json_file, 'r') as f:
                    team_data = json.load(f)
                
                team_name = team_data.get("team", "Unknown")
                year = team_data.get("year", 2023)
                
                # Store team data
                team_key = f"{team_name}_{year}"
                self.team_data[team_key] = team_data
                
                # Build jersey lookup for fast access
                self._build_jersey_lookup(team_data, team_key)
                
                print(f"✓ Loaded {len(team_data.get('players', {}))} players for {team_name} {year}")
                
            except Exception as e:
                print(f"Error loading {json_file}: {e}")
    
    def _build_jersey_lookup(self, team_data: Dict, team_key: str):
        """Build fast jersey number lookup index"""
        team_name = team_data.get("team", "Unknown")
        players = team_data.get("players", {})
        
        for jersey, player_data in players.items():
            lookup_key = f"{team_name}_{jersey}"
            
            # Enhanced player data with team context
            enhanced_data = {
                **player_data,
                "jersey_number": jersey,
                "team": team_name,
                "team_key": team_key,
                "team_colors": team_data.get("colors", {}),
                "year": team_data.get("year", 2023)
            }
            
            self.jersey_lookup[lookup_key] = enhanced_data
            
            # Also store by just jersey for cross-team lookup
            if jersey not in self.player_cache:
                self.player_cache[jersey] = []
            self.player_cache[jersey].append(enhanced_data)
    
    def get_player_by_jersey(self, team: str, jersey: str) -> Optional[Dict[str, Any]]:
        """Get player by team and jersey number"""
        lookup_key = f"{team}_{jersey}"
        return self.jersey_lookup.get(lookup_key)
    
    def get_all_players_by_jersey(self, jersey: str) -> List[Dict[str, Any]]:
        """Get all players with given jersey number (across teams)"""
        return self.player_cache.get(jersey, [])
    
    def get_team_roster(self, team: str, year: int = 2023) -> Dict[str, Any]:
        """Get complete team roster"""
        team_key = f"{team}_{year}"
        return self.team_data.get(team_key, {})
    
    def search_players(self, 
                      name: Optional[str] = None,
                      position: Optional[str] = None, 
                      jersey: Optional[str] = None,
                      team: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search players by various criteria"""
        results = []
        
        for player_data in self.jersey_lookup.values():
            match = True
            
            # Name search (partial match)
            if name and name.lower() not in player_data.get("name", "").lower():
                match = False
            
            # Position exact match
            if position and player_data.get("position", "").upper() != position.upper():
                match = False
            
            # Jersey exact match
            if jersey and player_data.get("jersey_number") != jersey:
                match = False
            
            # Team exact match
            if team and player_data.get("team", "").lower() != team.lower():
                match = False
            
            if match:
                results.append(player_data)
        
        return results
    
    def get_key_players(self, team: str, positions: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Get key players for a team, optionally filtered by position"""
        roster = self.get_team_roster(team)
        players = roster.get("players", {})
        
        key_players = []
        
        for jersey, player_data in players.items():
            # Filter by position if specified
            if positions and player_data.get("position") not in positions:
                continue
            
            # Add jersey number and team info
            enhanced_data = {
                **player_data,
                "jersey_number": jersey,
                "team": team,
                "team_colors": roster.get("colors", {})
            }
            
            key_players.append(enhanced_data)
        
        # Sort by some relevance metric (e.g., stats if available)
        key_players.sort(key=self._player_relevance_score, reverse=True)
        
        return key_players
    
    def _player_relevance_score(self, player: Dict[str, Any]) -> float:
        """Calculate relevance score for sorting players"""
        stats = player.get("stats_2023", {})
        position = player.get("position", "")
        
        # Position-based relevance
        position_weights = {
            "QB": 10, "RB": 9, "WR": 8, "TE": 7,
            "DE": 6, "DT": 6, "LB": 6, "CB": 7, "S": 6,
            "OT": 5, "OG": 4, "C": 5,
            "K": 2, "P": 2, "LS": 1
        }
        
        base_score = position_weights.get(position, 3)
        
        # Add stats-based bonus
        stats_bonus = 0
        if "rushing_yards" in stats:
            stats_bonus += min(stats["rushing_yards"] / 100, 5)
        if "passing_yards" in stats:
            stats_bonus += min(stats["passing_yards"] / 500, 5)
        if "receiving_yards" in stats:
            stats_bonus += min(stats["receiving_yards"] / 200, 5)
        if "tackles" in stats:
            stats_bonus += min(stats["tackles"] / 20, 3)
        if "sacks" in stats:
            stats_bonus += stats.get("sacks", 0) * 0.5
        
        return base_score + stats_bonus
    
    def get_team_colors_and_uniform_info(self, team: str) -> Dict[str, Any]:
        """Get team colors and uniform information for visual identification"""
        roster = self.get_team_roster(team)
        return roster.get("colors", {})
    
    def find_similar_jerseys(self, jersey: str) -> List[Dict[str, Any]]:
        """Find players with similar jersey numbers (for identification ambiguity)"""
        similar = []
        
        # Look for single digit differences
        if jersey.isdigit():
            jersey_num = int(jersey)
            
            for check_jersey in self.player_cache.keys():
                if check_jersey.isdigit():
                    check_num = int(check_jersey)
                    
                    # Similar numbers (off by 1, or same last digit)
                    if (abs(jersey_num - check_num) == 1 or 
                        jersey_num % 10 == check_num % 10):
                        similar.extend(self.player_cache[check_jersey])
        
        return similar
    
    def get_matchup_context(self, michigan_jerseys: List[str], ohio_state_jerseys: List[str]) -> Dict[str, Any]:
        """Get contextual matchup information for identified players"""
        michigan_players = [self.get_player_by_jersey("Michigan", j) for j in michigan_jerseys if self.get_player_by_jersey("Michigan", j)]
        ohio_state_players = [self.get_player_by_jersey("Ohio State", j) for j in ohio_state_jerseys if self.get_player_by_jersey("Ohio State", j)]
        
        return {
            "michigan_players": michigan_players,
            "ohio_state_players": ohio_state_players,
            "position_matchups": self._analyze_position_matchups(michigan_players, ohio_state_players),
            "key_storylines": self._generate_storylines(michigan_players, ohio_state_players)
        }
    
    def _analyze_position_matchups(self, michigan_players: List[Dict], ohio_state_players: List[Dict]) -> List[Dict[str, Any]]:
        """Analyze interesting position matchups"""
        matchups = []
        
        # Group by position
        michigan_by_pos = {}
        ohio_state_by_pos = {}
        
        for player in michigan_players:
            pos = player.get("position", "")
            if pos not in michigan_by_pos:
                michigan_by_pos[pos] = []
            michigan_by_pos[pos].append(player)
        
        for player in ohio_state_players:
            pos = player.get("position", "")
            if pos not in ohio_state_by_pos:
                ohio_state_by_pos[pos] = []
            ohio_state_by_pos[pos].append(player)
        
        # Identify key matchups
        offense_defense_matchups = [
            ("QB", "DE"), ("QB", "LB"),
            ("RB", "LB"), ("RB", "S"),
            ("WR", "CB"), ("WR", "S"),
            ("TE", "LB"), ("TE", "S")
        ]
        
        for off_pos, def_pos in offense_defense_matchups:
            michigan_off = michigan_by_pos.get(off_pos, [])
            michigan_def = michigan_by_pos.get(def_pos, [])
            ohio_state_off = ohio_state_by_pos.get(off_pos, [])
            ohio_state_def = ohio_state_by_pos.get(def_pos, [])
            
            # Michigan offense vs Ohio State defense
            for mich_player in michigan_off:
                for osu_player in ohio_state_def:
                    matchups.append({
                        "type": "offense_vs_defense",
                        "offensive_player": mich_player,
                        "defensive_player": osu_player,
                        "significance": self._matchup_significance(mich_player, osu_player)
                    })
            
            # Ohio State offense vs Michigan defense  
            for osu_player in ohio_state_off:
                for mich_player in michigan_def:
                    matchups.append({
                        "type": "offense_vs_defense", 
                        "offensive_player": osu_player,
                        "defensive_player": mich_player,
                        "significance": self._matchup_significance(osu_player, mich_player)
                    })
        
        return sorted(matchups, key=lambda x: x["significance"], reverse=True)[:5]
    
    def _matchup_significance(self, offensive_player: Dict, defensive_player: Dict) -> float:
        """Calculate significance score for a matchup"""
        # Base on player stats and position importance
        off_stats = offensive_player.get("stats_2023", {})
        def_stats = defensive_player.get("stats_2023", {})
        
        significance = 5.0  # Base score
        
        # Offensive production
        significance += (off_stats.get("rushing_yards", 0) + 
                        off_stats.get("receiving_yards", 0) + 
                        off_stats.get("passing_yards", 0) * 0.2) / 100
        
        # Defensive impact
        significance += (def_stats.get("tackles", 0) * 0.1 + 
                        def_stats.get("sacks", 0) * 0.5 +
                        def_stats.get("interceptions", 0) * 0.8)
        
        return significance
    
    def _generate_storylines(self, michigan_players: List[Dict], ohio_state_players: List[Dict]) -> List[str]:
        """Generate key storylines based on identified players"""
        storylines = []
        
        # Star player storylines
        for player in michigan_players + ohio_state_players:
            stats = player.get("stats_2023", {})
            name = player.get("name", "Unknown")
            position = player.get("position", "")
            team = player.get("team", "")
            
            # High production storylines
            if stats.get("rushing_yards", 0) > 1000:
                storylines.append(f"{name} ({team} {position}) - 1000+ yard rusher this season")
            
            if stats.get("receiving_yards", 0) > 800:
                storylines.append(f"{name} ({team} {position}) - Elite receiver with 800+ yards")
            
            if stats.get("passing_yards", 0) > 3000:
                storylines.append(f"{name} ({team} {position}) - 3000+ yard passer leading the offense")
            
            # Defensive impact
            if stats.get("interceptions", 0) >= 5:
                storylines.append(f"{name} ({team} {position}) - Ball hawk with {stats['interceptions']} interceptions")
        
        return storylines[:5]  # Return top 5 storylines

# Test and usage example
if __name__ == "__main__":
    manager = PlayerDataManager()
    
    print("=== Player Data Manager Test ===")
    
    # Test jersey lookup
    blake_corum = manager.get_player_by_jersey("Michigan", "2")
    if blake_corum:
        print(f"\nFound: #{blake_corum['jersey_number']} {blake_corum['name']} ({blake_corum['position']})")
        print(f"Stats: {blake_corum.get('stats_2023', {}).get('rushing_yards', 0)} rushing yards")
    
    # Test search
    print("\nSearching for running backs:")
    rbs = manager.search_players(position="RB")
    for rb in rbs[:3]:
        print(f"  {rb['team']} #{rb['jersey_number']} {rb['name']}")
    
    # Test team colors
    michigan_colors = manager.get_team_colors_and_uniform_info("Michigan")
    print(f"\nMichigan colors: {michigan_colors}")
    
    # Test key players
    print(f"\nMichigan key players:")
    key_players = manager.get_key_players("Michigan")[:5]
    for player in key_players:
        print(f"  #{player['jersey_number']} {player['name']} ({player['position']})")