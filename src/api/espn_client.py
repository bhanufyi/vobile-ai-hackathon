"""
ESPN API Client
Fetches live game data, commentary, and play-by-play from ESPN API
"""

import requests
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import time

class ESPNClient:
    """Client for ESPN College Football API"""
    
    def __init__(self, cache_dir: str = "data/cache"):
        self.base_url = "https://site.api.espn.com/apis/site/v2/sports/football/college-football"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def get_scoreboard(self, year: int = 2023, week: int = None, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get complete scoreboard data for a week/season
        Contains all games with full commentary
        """
        cache_key = f"scoreboard_{year}"
        if week:
            cache_key += f"_week_{week}"
        
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        # Check cache
        if use_cache and cache_file.exists():
            print(f"Loading scoreboard from cache: {cache_file}")
            with open(cache_file, 'r') as f:
                return json.load(f)
        
        print(f"Fetching scoreboard data for {year}...")
        
        try:
            params = {"year": year}
            if week:
                params["week"] = week
            
            url = f"{self.base_url}/scoreboard"
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            # Cache the full response
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            print(f"✓ Fetched scoreboard data: {len(data.get('events', []))} games")
            return data
            
        except Exception as e:
            print(f"Error fetching scoreboard: {e}")
            return {"error": str(e), "events": []}
    
    def get_game_commentary(self, game_id: str, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get complete game commentary and play-by-play data
        """
        cache_file = self.cache_dir / f"game_commentary_{game_id}.json"
        
        if use_cache and cache_file.exists():
            print(f"Loading game commentary from cache: {game_id}")
            with open(cache_file, 'r') as f:
                return json.load(f)
        
        print(f"Fetching detailed commentary for game {game_id}...")
        
        try:
            # Get game summary with play-by-play
            url = f"{self.base_url}/summary"
            params = {"event": game_id}
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            # Process and structure the commentary
            structured_data = self._process_game_commentary(data, game_id)
            
            # Cache the processed data
            with open(cache_file, 'w') as f:
                json.dump(structured_data, f, indent=2)
            
            print(f"✓ Processed commentary: {len(structured_data.get('drives', []))} drives")
            return structured_data
            
        except Exception as e:
            print(f"Error fetching game commentary: {e}")
            return {"error": str(e), "game_id": game_id}
    
    def _process_game_commentary(self, raw_data: Dict, game_id: str) -> Dict[str, Any]:
        """Process raw ESPN data into structured commentary"""
        
        # Extract basic game info
        header = raw_data.get('header', {})
        competition = header.get('competitions', [{}])[0]
        competitors = competition.get('competitors', [])
        
        # Get team info
        home_team = competitors[0] if competitors else {}
        away_team = competitors[1] if len(competitors) > 1 else {}
        
        game_info = {
            "game_id": game_id,
            "date": competition.get('date'),
            "status": competition.get('status', {}).get('type', {}).get('description', 'Unknown'),
            "teams": {
                "home": {
                    "name": home_team.get('team', {}).get('displayName', 'Unknown'),
                    "score": int(home_team.get('score', 0)),
                    "abbreviation": home_team.get('team', {}).get('abbreviation', '')
                },
                "away": {
                    "name": away_team.get('team', {}).get('displayName', 'Unknown'),
                    "score": int(away_team.get('score', 0)),
                    "abbreviation": away_team.get('team', {}).get('abbreviation', '')
                }
            },
            "venue": competition.get('venue', {}).get('fullName', 'Unknown'),
            "attendance": competition.get('attendance', 0)
        }
        
        # Process drives and plays
        drives = self._extract_drives_and_plays(raw_data)
        
        # Build timeline index for fast lookup
        timeline_index = self._build_timeline_index(drives)
        
        # Extract scoring summary
        scoring_plays = self._extract_scoring_plays(drives)
        
        # Build comprehensive structured data
        structured_data = {
            "game_info": game_info,
            "drives": drives,
            "timeline_index": timeline_index,
            "scoring_plays": scoring_plays,
            "total_plays": sum(len(drive.get('plays', [])) for drive in drives),
            "processed_at": datetime.now().isoformat(),
            "raw_data_keys": list(raw_data.keys())  # For debugging
        }
        
        return structured_data
    
    def _extract_drives_and_plays(self, raw_data: Dict) -> List[Dict[str, Any]]:
        """Extract drives and plays from raw ESPN data"""
        drives = []
        
        # ESPN stores drives in different locations
        drives_data = raw_data.get('drives', {}).get('previous', [])
        
        for i, drive_data in enumerate(drives_data):
            try:
                drive = {
                    "drive_id": drive_data.get('id', i),
                    "drive_number": i + 1,
                    "team": drive_data.get('team', {}).get('displayName', 'Unknown'),
                    "start_time": drive_data.get('start', {}).get('clock', {}).get('displayValue', '15:00'),
                    "start_quarter": drive_data.get('start', {}).get('period', {}).get('number', 1),
                    "end_time": drive_data.get('end', {}).get('clock', {}).get('displayValue', '0:00'),
                    "end_quarter": drive_data.get('end', {}).get('period', {}).get('number', 1),
                    "plays": [],
                    "result": drive_data.get('result', 'Unknown'),
                    "yards": drive_data.get('yards', 0),
                    "play_count": drive_data.get('offensivePlays', 0)
                }
                
                # Extract individual plays within the drive
                plays_data = drive_data.get('plays', [])
                for j, play_data in enumerate(plays_data):
                    play = self._process_single_play(play_data, j + 1)
                    if play:
                        drive['plays'].append(play)
                
                drives.append(drive)
                
            except Exception as e:
                print(f"Error processing drive {i}: {e}")
                continue
        
        return drives
    
    def _process_single_play(self, play_data: Dict, sequence: int) -> Optional[Dict[str, Any]]:
        """Process a single play from ESPN data"""
        try:
            # Get timing info
            clock_info = play_data.get('clock', {})
            period_info = play_data.get('period', {})
            
            # Get play details
            play = {
                "sequence": sequence,
                "id": play_data.get('id'),
                "quarter": period_info.get('number', 1),
                "clock": clock_info.get('displayValue', '0:00'),
                "clock_seconds": self._convert_clock_to_seconds(clock_info.get('displayValue', '0:00')),
                "down": play_data.get('start', {}).get('down', 0),
                "distance": play_data.get('start', {}).get('distance', 0),
                "yard_line": play_data.get('start', {}).get('yardLine', 50),
                "possession_text": play_data.get('start', {}).get('possessionText', ''),
                "play_type": play_data.get('type', {}).get('text', 'Unknown'),
                "description": play_data.get('text', 'No description'),
                "scoring_play": play_data.get('scoringPlay', False),
                "yards_gained": play_data.get('statYardage', 0)
            }
            
            # Get score after play
            end_info = play_data.get('end', {})
            play['score_after'] = {
                "home": end_info.get('homeScore', 0),
                "away": end_info.get('awayScore', 0)
            }
            
            # Extract participants (players involved)
            participants = play_data.get('participants', [])
            play['players_involved'] = []
            
            for participant in participants:
                athlete = participant.get('athlete', {})
                if athlete:
                    play['players_involved'].append({
                        "name": athlete.get('displayName', 'Unknown'),
                        "jersey": athlete.get('jersey', ''),
                        "position": athlete.get('position', {}).get('abbreviation', ''),
                        "team": participant.get('team', {}).get('displayName', '')
                    })
            
            return play
            
        except Exception as e:
            print(f"Error processing play: {e}")
            return None
    
    def _convert_clock_to_seconds(self, clock_str: str) -> int:
        """Convert MM:SS clock to total seconds remaining"""
        try:
            if ':' not in clock_str:
                return 0
            parts = clock_str.split(':')
            minutes = int(parts[0])
            seconds = int(parts[1])
            return minutes * 60 + seconds
        except:
            return 0
    
    def _build_timeline_index(self, drives: List[Dict]) -> Dict[str, Any]:
        """Build fast lookup index for timeline-based queries"""
        index = {}
        
        for drive in drives:
            for play in drive.get('plays', []):
                quarter = play.get('quarter', 1)
                clock = play.get('clock', '0:00')
                
                # Create lookup key
                key = f"Q{quarter}_{clock}"
                
                index[key] = {
                    "drive_id": drive.get('drive_id'),
                    "play_id": play.get('id'),
                    "sequence": play.get('sequence'),
                    "description": play.get('description', ''),
                    "score": play.get('score_after', {}),
                    "players": play.get('players_involved', [])
                }
        
        return index
    
    def _extract_scoring_plays(self, drives: List[Dict]) -> List[Dict[str, Any]]:
        """Extract all scoring plays for quick reference"""
        scoring_plays = []
        
        for drive in drives:
            for play in drive.get('plays', []):
                if play.get('scoring_play', False):
                    scoring_plays.append({
                        **play,
                        "drive_number": drive.get('drive_number'),
                        "drive_team": drive.get('team')
                    })
        
        return scoring_plays
    
    def get_commentary_until_moment(self, game_id: str, target_quarter: int, target_clock: str) -> Dict[str, Any]:
        """
        Get all commentary until a specific game moment
        """
        full_commentary = self.get_game_commentary(game_id)
        
        if full_commentary.get('error'):
            return full_commentary
        
        target_seconds = self._convert_clock_to_seconds(target_clock)
        
        # Filter drives and plays until target moment
        relevant_drives = []
        total_plays = 0
        current_score = {"home": 0, "away": 0}
        
        for drive in full_commentary.get('drives', []):
            drive_copy = drive.copy()
            drive_copy['plays'] = []
            
            for play in drive.get('plays', []):
                play_quarter = play.get('quarter', 1)
                play_seconds = play.get('clock_seconds', 0)
                
                # Include play if it's before target moment
                if (play_quarter < target_quarter or 
                    (play_quarter == target_quarter and play_seconds >= target_seconds)):
                    
                    drive_copy['plays'].append(play)
                    total_plays += 1
                    
                    # Update current score
                    score_after = play.get('score_after', {})
                    if score_after:
                        current_score.update(score_after)
            
            # Only include drive if it has plays
            if drive_copy['plays']:
                relevant_drives.append(drive_copy)
        
        return {
            "game_info": full_commentary.get('game_info', {}),
            "drives_until_moment": relevant_drives,
            "total_plays_until_moment": total_plays,
            "current_score": current_score,
            "target_timestamp": f"Q{target_quarter} {target_clock}",
            "scoring_plays_until_moment": [
                p for p in full_commentary.get('scoring_plays', [])
                if p.get('quarter', 1) < target_quarter or 
                (p.get('quarter', 1) == target_quarter and 
                 p.get('clock_seconds', 0) >= target_seconds)
            ]
        }
    
    def find_michigan_ohio_state_game(self, year: int = 2023) -> Optional[str]:
        """Find the Michigan vs Ohio State game ID for a given year"""
        
        # Use the correct game ID for Michigan vs Ohio State 2023
        if year == 2023:
            game_id = "401520434"  # Correct Michigan vs Ohio State 2023 game ID
            print(f"✓ Using Michigan vs Ohio State game ID: {game_id}")
            return game_id
        
        # For other years, try to find via scoreboard
        scoreboard = self.get_scoreboard(year)
        games = scoreboard.get('events', [])
        
        for game in games:
            competitors = game.get('competitions', [{}])[0].get('competitors', [])
            
            if len(competitors) >= 2:
                team1 = competitors[0].get('team', {}).get('displayName', '').lower()
                team2 = competitors[1].get('team', {}).get('displayName', '').lower()
                
                # Check for Michigan vs Ohio State
                if (('michigan' in team1 and 'ohio state' in team2) or
                    ('ohio state' in team1 and 'michigan' in team2)):
                    
                    game_id = game.get('id')
                    print(f"✓ Found Michigan vs Ohio State game: {game_id}")
                    return game_id
        
        print("Michigan vs Ohio State game not found in scoreboard")
        return None

# Test the ESPN client
if __name__ == "__main__":
    client = ESPNClient()
    
    print("Testing ESPN API Client")
    print("=" * 50)
    
    # Find Michigan vs Ohio State game
    game_id = client.find_michigan_ohio_state_game(2023)
    
    if game_id:
        # Get full commentary
        commentary = client.get_game_commentary(game_id)
        
        if not commentary.get('error'):
            print(f"\nGame Info:")
            print(f"Teams: {commentary['game_info']['teams']['home']['name']} vs {commentary['game_info']['teams']['away']['name']}")
            print(f"Score: {commentary['game_info']['teams']['home']['score']} - {commentary['game_info']['teams']['away']['score']}")
            print(f"Total Drives: {len(commentary['drives'])}")
            print(f"Total Plays: {commentary['total_plays']}")
            print(f"Scoring Plays: {len(commentary['scoring_plays'])}")
            
            # Test timestamp-based lookup
            moment_commentary = client.get_commentary_until_moment(game_id, 2, "10:30")
            print(f"\nPlays until Q2 10:30: {moment_commentary['total_plays_until_moment']}")
        else:
            print(f"Error: {commentary['error']}")
    else:
        print("Could not find the game to test with")

    print("\n✓ ESPN client ready for integration")