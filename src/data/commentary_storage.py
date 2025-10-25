"""
Commentary Storage System
Manages structured storage and retrieval of ESPN commentary data
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import hashlib

class CommentaryStorage:
    """Manages structured storage of game commentary data"""
    
    def __init__(self, storage_dir: str = "data/commentary"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for organization
        (self.storage_dir / "espn_raw").mkdir(exist_ok=True)
        (self.storage_dir / "processed").mkdir(exist_ok=True)
        (self.storage_dir / "summaries").mkdir(exist_ok=True)
        
        # Index file for quick lookup
        self.index_file = self.storage_dir / "game_index.json"
        self.index = self._load_index()
    
    def _load_index(self) -> Dict[str, Any]:
        """Load game index for fast lookups"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {"games": {}, "last_updated": None}
    
    def _save_index(self):
        """Save game index"""
        self.index["last_updated"] = datetime.now().isoformat()
        with open(self.index_file, 'w') as f:
            json.dump(self.index, f, indent=2)
    
    def store_espn_commentary(
        self, 
        game_id: str, 
        commentary_data: Dict[str, Any],
        overwrite: bool = False
    ) -> bool:
        """
        Store ESPN commentary data with processing
        
        Args:
            game_id: ESPN game ID
            commentary_data: Raw ESPN commentary data
            overwrite: Whether to overwrite existing data
        
        Returns:
            Success status
        """
        raw_file = self.storage_dir / "espn_raw" / f"{game_id}.json"
        processed_file = self.storage_dir / "processed" / f"{game_id}_processed.json"
        
        # Check if already exists
        if not overwrite and raw_file.exists():
            print(f"Commentary for game {game_id} already exists (use overwrite=True)")
            return False
        
        try:
            # Store raw data
            with open(raw_file, 'w') as f:
                json.dump(commentary_data, f, indent=2)
            
            # Process and store structured version
            processed_data = self._process_commentary_for_storage(game_id, commentary_data)
            
            with open(processed_file, 'w') as f:
                json.dump(processed_data, f, indent=2)
            
            # Update index
            self._update_index(game_id, commentary_data, processed_data)
            
            print(f"✓ Stored commentary for game {game_id}")
            return True
            
        except Exception as e:
            print(f"Error storing commentary for game {game_id}: {e}")
            return False
    
    def _process_commentary_for_storage(
        self, 
        game_id: str, 
        raw_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process raw ESPN data into optimized storage format"""
        
        # Extract game metadata
        game_info = raw_data.get('game_info', {})
        drives = raw_data.get('drives', [])
        
        # Build timeline for fast timestamp lookups
        timeline = []
        play_lookup = {}
        quarter_summaries = {1: [], 2: [], 3: [], 4: []}
        
        for drive in drives:
            for play in drive.get('plays', []):
                quarter = play.get('quarter', 1)
                clock = play.get('clock', '0:00')
                clock_seconds = play.get('clock_seconds', 0)
                
                # Create timeline entry
                timeline_entry = {
                    "sequence": play.get('sequence'),
                    "quarter": quarter,
                    "clock": clock,
                    "clock_seconds": clock_seconds,
                    "play_id": play.get('id'),
                    "description": play.get('description', ''),
                    "play_type": play.get('play_type', 'Unknown'),
                    "team": drive.get('team', 'Unknown'),
                    "scoring": play.get('scoring_play', False),
                    "score_after": play.get('score_after', {}),
                    "yard_line": play.get('yard_line', 50),
                    "down": play.get('down', 0),
                    "distance": play.get('distance', 0)
                }
                
                timeline.append(timeline_entry)
                
                # Add to play lookup
                if play.get('id'):
                    play_lookup[play['id']] = {
                        **timeline_entry,
                        "drive_number": drive.get('drive_number'),
                        "players_involved": play.get('players_involved', [])
                    }
                
                # Add to quarter summary
                if quarter in quarter_summaries:
                    quarter_summaries[quarter].append(timeline_entry)
        
        # Sort timeline by game time
        timeline.sort(key=lambda x: (x['quarter'], -x['clock_seconds']))
        
        # Create timestamp index for O(1) lookups
        timestamp_index = {}
        for i, play in enumerate(timeline):
            key = f"Q{play['quarter']}_{play['clock']}"
            if key not in timestamp_index:
                timestamp_index[key] = []
            timestamp_index[key].append(i)
        
        # Extract key moments and turning points
        key_moments = self._identify_key_moments(timeline)
        
        # Build processed structure
        processed = {
            "metadata": {
                "game_id": game_id,
                "processed_at": datetime.now().isoformat(),
                "teams": game_info.get('teams', {}),
                "final_score": {
                    "home": game_info.get('teams', {}).get('home', {}).get('score', 0),
                    "away": game_info.get('teams', {}).get('away', {}).get('score', 0)
                },
                "total_plays": len(timeline),
                "total_drives": len(drives),
                "venue": game_info.get('venue', 'Unknown')
            },
            "timeline": timeline,
            "timestamp_index": timestamp_index,
            "play_lookup": play_lookup,
            "quarter_summaries": quarter_summaries,
            "key_moments": key_moments,
            "scoring_plays": [p for p in timeline if p.get('scoring')],
            "search_hash": self._create_search_hash(timeline)
        }
        
        return processed
    
    def _identify_key_moments(self, timeline: List[Dict]) -> List[Dict]:
        """Identify key moments and turning points in the game"""
        key_moments = []
        
        prev_score = {"home": 0, "away": 0}
        
        for play in timeline:
            current_score = play.get('score_after', {})
            
            # Check for scoring plays
            if play.get('scoring'):
                key_moments.append({
                    "type": "scoring_play",
                    "timestamp": f"Q{play['quarter']} {play['clock']}",
                    "description": play['description'],
                    "significance": "high",
                    "score_change": current_score
                })
            
            # Check for big plays (placeholder - would need more analysis)
            if any(keyword in play.get('description', '').lower() 
                   for keyword in ['touchdown', 'interception', 'fumble', 'sack']):
                key_moments.append({
                    "type": "big_play",
                    "timestamp": f"Q{play['quarter']} {play['clock']}",
                    "description": play['description'],
                    "significance": "medium"
                })
            
            prev_score = current_score
        
        # Sort by significance and limit
        key_moments.sort(key=lambda x: {"high": 3, "medium": 2, "low": 1}.get(x.get('significance', 'low'), 1), reverse=True)
        
        return key_moments[:20]  # Keep top 20 moments
    
    def _create_search_hash(self, timeline: List[Dict]) -> str:
        """Create hash for quick change detection"""
        content = json.dumps(timeline, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()
    
    def _update_index(
        self, 
        game_id: str, 
        raw_data: Dict[str, Any], 
        processed_data: Dict[str, Any]
    ):
        """Update the game index with new data"""
        
        game_info = processed_data.get('metadata', {})
        
        self.index['games'][game_id] = {
            "game_id": game_id,
            "teams": game_info.get('teams', {}),
            "final_score": game_info.get('final_score', {}),
            "total_plays": game_info.get('total_plays', 0),
            "venue": game_info.get('venue', 'Unknown'),
            "stored_at": datetime.now().isoformat(),
            "has_raw_data": True,
            "has_processed_data": True,
            "search_hash": processed_data.get('search_hash')
        }
        
        self._save_index()
    
    def get_commentary_until_timestamp(
        self, 
        game_id: str, 
        quarter: int, 
        clock: str
    ) -> Dict[str, Any]:
        """
        Get all commentary until a specific timestamp
        Optimized version with O(log n) lookup
        """
        processed_data = self.load_processed_commentary(game_id)
        
        if not processed_data:
            return {"error": f"No commentary data found for game {game_id}"}
        
        timeline = processed_data.get('timeline', [])
        target_seconds = self._clock_to_seconds(clock)
        
        # Find all plays until the timestamp
        relevant_plays = []
        current_score = {"home": 0, "away": 0}
        
        for play in timeline:
            play_quarter = play.get('quarter', 1)
            play_seconds = play.get('clock_seconds', 0)
            
            # Include if before target time
            if (play_quarter < quarter or 
                (play_quarter == quarter and play_seconds >= target_seconds)):
                
                relevant_plays.append(play)
                
                # Update current score
                score_after = play.get('score_after', {})
                if score_after:
                    current_score.update(score_after)
        
        # Get relevant key moments
        key_moments = [
            moment for moment in processed_data.get('key_moments', [])
            if self._is_moment_before_timestamp(moment, quarter, clock)
        ]
        
        return {
            "game_info": processed_data.get('metadata', {}),
            "plays_until_moment": relevant_plays,
            "current_score": current_score,
            "total_plays": len(relevant_plays),
            "timestamp": f"Q{quarter} {clock}",
            "key_moments_until": key_moments,
            "scoring_plays_until": [
                p for p in relevant_plays if p.get('scoring')
            ],
            "recent_context": relevant_plays[-10:] if len(relevant_plays) >= 10 else relevant_plays
        }
    
    def _clock_to_seconds(self, clock: str) -> int:
        """Convert MM:SS to seconds remaining"""
        try:
            if ':' not in clock:
                return 0
            parts = clock.split(':')
            return int(parts[0]) * 60 + int(parts[1])
        except:
            return 0
    
    def _is_moment_before_timestamp(
        self, 
        moment: Dict, 
        target_quarter: int, 
        target_clock: str
    ) -> bool:
        """Check if a key moment occurred before the target timestamp"""
        try:
            timestamp = moment.get('timestamp', '')
            if not timestamp.startswith('Q'):
                return False
            
            parts = timestamp.replace('Q', '').split(' ')
            moment_quarter = int(parts[0])
            moment_clock = parts[1] if len(parts) > 1 else '0:00'
            
            moment_seconds = self._clock_to_seconds(moment_clock)
            target_seconds = self._clock_to_seconds(target_clock)
            
            return (moment_quarter < target_quarter or 
                    (moment_quarter == target_quarter and moment_seconds >= target_seconds))
        except:
            return False
    
    def load_processed_commentary(self, game_id: str) -> Optional[Dict[str, Any]]:
        """Load processed commentary data"""
        processed_file = self.storage_dir / "processed" / f"{game_id}_processed.json"
        
        if not processed_file.exists():
            return None
        
        try:
            with open(processed_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading processed commentary for {game_id}: {e}")
            return None
    
    def get_game_summary(self, game_id: str) -> Dict[str, Any]:
        """Get high-level game summary"""
        processed_data = self.load_processed_commentary(game_id)
        
        if not processed_data:
            return {"error": f"No data found for game {game_id}"}
        
        metadata = processed_data.get('metadata', {})
        
        return {
            "game_info": metadata,
            "total_plays": metadata.get('total_plays', 0),
            "scoring_plays": processed_data.get('scoring_plays', []),
            "key_moments": processed_data.get('key_moments', [])[:10],
            "quarter_breakdown": {
                f"Q{q}": len(plays) 
                for q, plays in processed_data.get('quarter_summaries', {}).items()
            }
        }
    
    def search_plays(self, game_id: str, **criteria) -> List[Dict[str, Any]]:
        """Search plays by various criteria"""
        processed_data = self.load_processed_commentary(game_id)
        
        if not processed_data:
            return []
        
        timeline = processed_data.get('timeline', [])
        results = []
        
        for play in timeline:
            match = True
            
            # Filter by criteria
            for key, value in criteria.items():
                if key == 'quarter' and play.get('quarter') != value:
                    match = False
                    break
                elif key == 'team' and value.lower() not in play.get('team', '').lower():
                    match = False
                    break
                elif key == 'play_type' and value.lower() not in play.get('play_type', '').lower():
                    match = False
                    break
                elif key == 'scoring' and play.get('scoring') != value:
                    match = False
                    break
                elif key == 'description' and value.lower() not in play.get('description', '').lower():
                    match = False
                    break
            
            if match:
                results.append(play)
        
        return results
    
    def list_available_games(self) -> List[Dict[str, Any]]:
        """List all available games in storage"""
        return list(self.index.get('games', {}).values())

# Test the commentary storage system
if __name__ == "__main__":
    storage = CommentaryStorage()
    
    print("Commentary Storage System Test")
    print("=" * 50)
    
    # List available games
    games = storage.list_available_games()
    print(f"Available games: {len(games)}")
    
    for game in games:
        print(f"  {game['game_id']}: {game.get('teams', {}).get('home', {}).get('name', 'Unknown')} vs {game.get('teams', {}).get('away', {}).get('name', 'Unknown')}")
    
    print("\n✓ Commentary storage system ready")