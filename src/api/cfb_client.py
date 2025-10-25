"""
College Football Data API Client
Fetches game data, player data, and play-by-play information
"""

import os
import json
import requests
from pathlib import Path
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv

load_dotenv()

class CollegeFootballDataClient:
    """Client for College Football Data API"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("COLLEGE_FOOTBALL_API_KEY")
        self.base_url = "https://api.collegefootballdata.com"
        self.cache_dir = Path("data/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup headers
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }
    
    def get_game_players(self, game_id: str, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get player data for a specific game
        
        Args:
            game_id: ESPN game ID (e.g., "401525889" for Michigan vs Ohio State 2023)
            use_cache: Whether to use cached data if available
        
        Returns:
            Dictionary with player data
        """
        cache_file = self.cache_dir / f"players_{game_id}.json"
        
        # Check cache first
        if use_cache and cache_file.exists():
            print("Loading player data from cache...")
            with open(cache_file, 'r') as f:
                return json.load(f)
        
        print(f"Fetching player data for game {game_id}...")
        
        try:
            url = f"{self.base_url}/games/players"
            params = {"id": game_id}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Process and structure the data
            processed_data = self._process_player_data(data)
            
            # Cache the result
            with open(cache_file, 'w') as f:
                json.dump(processed_data, f, indent=2)
            
            print(f"✓ Successfully fetched player data")
            return processed_data
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching player data: {e}")
            return self._get_mock_player_data(game_id)
    
    def get_game_info(self, game_id: str, use_cache: bool = True) -> Dict[str, Any]:
        """Get basic game information"""
        cache_file = self.cache_dir / f"game_info_{game_id}.json"
        
        if use_cache and cache_file.exists():
            with open(cache_file, 'r') as f:
                return json.load(f)
        
        try:
            # Try games endpoint first
            url = f"{self.base_url}/games"
            params = {"id": game_id}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            return data
            
        except Exception as e:
            print(f"Error fetching game info: {e}")
            return {"error": str(e)}
    
    def get_play_by_play(self, game_id: str, use_cache: bool = True) -> Dict[str, Any]:
        """Get play-by-play data for a game"""
        cache_file = self.cache_dir / f"plays_{game_id}.json"
        
        if use_cache and cache_file.exists():
            with open(cache_file, 'r') as f:
                return json.load(f)
        
        try:
            url = f"{self.base_url}/plays"
            params = {
                "gameId": game_id,
                "year": 2023  # Assuming 2023 season
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Process the plays
            processed_plays = self._process_play_data(data)
            
            with open(cache_file, 'w') as f:
                json.dump(processed_plays, f, indent=2)
            
            return processed_plays
            
        except Exception as e:
            print(f"Error fetching play-by-play: {e}")
            return self._get_mock_play_data()
    
    def get_team_roster(self, team: str, year: int = 2023) -> Dict[str, Any]:
        """Get team roster information"""
        try:
            url = f"{self.base_url}/roster"
            params = {"team": team, "year": year}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            print(f"Error fetching roster for {team}: {e}")
            return []
    
    def _process_player_data(self, data: List[Dict]) -> Dict[str, Any]:
        """Process raw player data into structured format"""
        if not data:
            return {"teams": {}, "players": []}
        
        # Group players by team
        teams = {}
        all_players = []
        
        for player_data in data:
            team_name = player_data.get("team", "Unknown")
            
            if team_name not in teams:
                teams[team_name] = {
                    "name": team_name,
                    "players": []
                }
            
            player_info = {
                "id": player_data.get("id"),
                "name": player_data.get("name"),
                "jersey": player_data.get("jersey"),
                "position": player_data.get("position"),
                "team": team_name,
                "stats": player_data.get("stats", {})
            }
            
            teams[team_name]["players"].append(player_info)
            all_players.append(player_info)
        
        return {
            "teams": teams,
            "players": all_players,
            "total_players": len(all_players)
        }
    
    def _process_play_data(self, data: List[Dict]) -> Dict[str, Any]:
        """Process play-by-play data"""
        if not data:
            return {"plays": [], "total_plays": 0}
        
        processed_plays = []
        
        for i, play in enumerate(data):
            play_info = {
                "id": play.get("id"),
                "sequence": i + 1,
                "quarter": play.get("period"),
                "clock": play.get("clock", {}).get("minutes", 0) * 60 + play.get("clock", {}).get("seconds", 0),
                "down": play.get("down"),
                "distance": play.get("distance"),
                "yard_line": play.get("yardLine"),
                "play_type": play.get("playType"),
                "play_text": play.get("playText"),
                "offense_team": play.get("offense"),
                "defense_team": play.get("defense"),
                "scoring": play.get("ppa", 0) > 0  # Using PPA as scoring indicator
            }
            
            processed_plays.append(play_info)
        
        return {
            "plays": processed_plays,
            "total_plays": len(processed_plays)
        }
    
    def _get_mock_player_data(self, game_id: str) -> Dict[str, Any]:
        """Mock player data for Michigan vs Ohio State 2023"""
        return {
            "teams": {
                "Michigan": {
                    "name": "Michigan",
                    "players": [
                        {"id": "mich_2", "name": "Blake Corum", "jersey": "2", "position": "RB", "team": "Michigan"},
                        {"id": "mich_9", "name": "J.J. McCarthy", "jersey": "9", "position": "QB", "team": "Michigan"},
                        {"id": "mich_4", "name": "Roman Wilson", "jersey": "4", "position": "WR", "team": "Michigan"},
                        {"id": "mich_0", "name": "Colston Loveland", "jersey": "0", "position": "TE", "team": "Michigan"},
                        {"id": "mich_1", "name": "Will Johnson", "jersey": "1", "position": "CB", "team": "Michigan"}
                    ]
                },
                "Ohio State": {
                    "name": "Ohio State",
                    "players": [
                        {"id": "osu_2", "name": "Marvin Harrison Jr.", "jersey": "2", "position": "WR", "team": "Ohio State"},
                        {"id": "osu_4", "name": "Emeka Egbuka", "jersey": "4", "position": "WR", "team": "Ohio State"},
                        {"id": "osu_3", "name": "Miyan Williams", "jersey": "3", "position": "RB", "team": "Ohio State"},
                        {"id": "osu_32", "name": "TreVeyon Henderson", "jersey": "32", "position": "RB", "team": "Ohio State"}
                    ]
                }
            },
            "players": [],
            "total_players": 9,
            "note": "Mock data - API unavailable"
        }
    
    def _get_mock_play_data(self) -> Dict[str, Any]:
        """Mock play-by-play data"""
        return {
            "plays": [
                {
                    "sequence": 1,
                    "quarter": 1,
                    "clock": 900,  # 15:00 in seconds
                    "play_text": "Blake Corum rush up the middle for 5 yards",
                    "play_type": "rush",
                    "offense_team": "Michigan",
                    "defense_team": "Ohio State",
                    "down": 1,
                    "distance": 10,
                    "scoring": False
                },
                {
                    "sequence": 2,
                    "quarter": 1,
                    "clock": 845,  # 14:05
                    "play_text": "J.J. McCarthy pass complete to Roman Wilson for 15 yards",
                    "play_type": "pass",
                    "offense_team": "Michigan",
                    "defense_team": "Ohio State",
                    "down": 2,
                    "distance": 5,
                    "scoring": False
                }
            ],
            "total_plays": 2,
            "note": "Mock data - API unavailable"
        }

# Test the client
if __name__ == "__main__":
    client = CollegeFootballDataClient()
    
    # Test with Michigan vs Ohio State 2023
    game_id = "401525889"
    
    print("Testing College Football Data API Client")
    print("=" * 50)
    
    # Test player data
    players = client.get_game_players(game_id)
    print(f"Player data: {len(players.get('players', []))} total players")
    
    # Test play-by-play
    plays = client.get_play_by_play(game_id)
    print(f"Play data: {plays.get('total_plays', 0)} total plays")
    
    print("\nSample player data:")
    if players.get('teams'):
        for team_name, team_data in players['teams'].items():
            print(f"{team_name}: {len(team_data['players'])} players")
            for player in team_data['players'][:3]:  # Show first 3
                print(f"  #{player['jersey']} {player['name']} ({player['position']})")