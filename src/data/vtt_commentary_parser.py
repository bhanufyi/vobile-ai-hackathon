"""
YouTube VTT Commentary Parser and Game Time Aligner
Parses VTT subtitles and aligns them with actual game timestamps
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json

class VTTCommentaryParser:
    """Parse VTT commentary and align with game time"""
    
    def __init__(self, game_start_time: str = "12:14:00"):
        """
        Initialize parser with game start time
        
        Args:
            game_start_time: Game start time in "HH:MM:SS" format (EST)
        """
        self.game_start_time = game_start_time
        self.game_start_datetime = datetime.strptime(f"2023-11-25 {game_start_time}", "%Y-%m-%d %H:%M:%S")
        
        # Game timing constants (typical college football)
        self.quarter_length = 15 * 60  # 15 minutes per quarter in seconds
        self.halftime_length = 20 * 60  # 20 minute halftime
        
        # Commentary segments cache
        self.parsed_segments = []
        self.game_time_index = {}
        
    def parse_vtt_file(self, vtt_file_path: str) -> List[Dict[str, Any]]:
        """
        Parse VTT file into structured commentary segments
        
        Args:
            vtt_file_path: Path to VTT file
            
        Returns:
            List of commentary segments with timestamps and text
        """
        print(f"Parsing VTT file: {vtt_file_path}")
        
        segments = []
        
        try:
            with open(vtt_file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # Split into blocks (separated by double newlines)
            blocks = re.split(r'\n\s*\n', content)
            
            for block in blocks:
                if not block.strip() or block.startswith('WEBVTT'):
                    continue
                
                lines = block.strip().split('\n')
                
                # Look for timestamp line (format: 00:00:01.240 --> 00:00:04.789)
                timestamp_pattern = r'(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})'
                
                for i, line in enumerate(lines):
                    match = re.search(timestamp_pattern, line)
                    if match:
                        start_time = match.group(1)
                        end_time = match.group(2)
                        
                        # Get the text content (lines after timestamp)
                        text_lines = []
                        for j in range(i + 1, len(lines)):
                            text_line = lines[j].strip()
                            if text_line and not text_line.startswith('align:'):
                                # Clean up the text (remove timing tags)
                                clean_text = re.sub(r'<\d{2}:\d{2}:\d{2}\.\d{3}><c>[^<]*</c>', '', text_line)
                                clean_text = re.sub(r'<[^>]*>', '', clean_text)
                                text_lines.append(clean_text.strip())
                        
                        if text_lines:
                            segment = {
                                'video_start': start_time,
                                'video_end': end_time,
                                'video_start_seconds': self._time_to_seconds(start_time),
                                'video_end_seconds': self._time_to_seconds(end_time),
                                'text': ' '.join(text_lines),
                                'duration': self._time_to_seconds(end_time) - self._time_to_seconds(start_time)
                            }
                            
                            # Add game time alignment
                            game_time_info = self._align_to_game_time(segment['video_start_seconds'])
                            segment.update(game_time_info)
                            
                            segments.append(segment)
                        break
            
            print(f"✓ Parsed {len(segments)} commentary segments")
            self.parsed_segments = segments
            self._build_game_time_index()
            
            return segments
            
        except Exception as e:
            print(f"Error parsing VTT file: {e}")
            return []
    
    def _time_to_seconds(self, time_str: str) -> float:
        """Convert HH:MM:SS.mmm to seconds"""
        try:
            # Handle format: 00:00:01.240
            parts = time_str.split(':')
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds_parts = parts[2].split('.')
            seconds = int(seconds_parts[0])
            milliseconds = int(seconds_parts[1]) if len(seconds_parts) > 1 else 0
            
            total_seconds = hours * 3600 + minutes * 60 + seconds + milliseconds / 1000
            return total_seconds
        except:
            return 0.0
    
    def _align_to_game_time(self, video_seconds: float) -> Dict[str, Any]:
        """
        Align video timestamp to actual game time
        
        This is where we map broadcast time to game quarters/clock
        """
        
        # Estimate game progression based on video time
        # This is a rough estimation that would need refinement based on actual game flow
        
        # Assume first ~30 minutes of broadcast is pre-game
        pregame_duration = 30 * 60  # 30 minutes
        
        if video_seconds < pregame_duration:
            return {
                'game_quarter': 'pregame',
                'game_clock': 'unknown',
                'game_clock_seconds': 0,
                'estimated_game_time': 'pregame',
                'confidence': 'low'
            }
        
        # Game time estimation (rough)
        game_seconds = video_seconds - pregame_duration
        
        # Account for timeouts, breaks, etc. (game takes ~3.5 hours for 60 minutes)
        actual_game_ratio = 60 / (3.5 * 60)  # actual game time / broadcast time
        estimated_game_seconds = game_seconds * actual_game_ratio
        
        # Map to quarters
        if estimated_game_seconds < self.quarter_length:
            quarter = 1
            clock_seconds = self.quarter_length - (estimated_game_seconds % self.quarter_length)
        elif estimated_game_seconds < 2 * self.quarter_length:
            quarter = 2
            clock_seconds = self.quarter_length - ((estimated_game_seconds - self.quarter_length) % self.quarter_length)
        elif estimated_game_seconds < 2 * self.quarter_length + self.halftime_length:
            return {
                'game_quarter': 'halftime',
                'game_clock': 'halftime',
                'game_clock_seconds': 0,
                'estimated_game_time': 'halftime',
                'confidence': 'medium'
            }
        elif estimated_game_seconds < 3 * self.quarter_length + self.halftime_length:
            quarter = 3
            clock_seconds = self.quarter_length - ((estimated_game_seconds - 2 * self.quarter_length - self.halftime_length) % self.quarter_length)
        elif estimated_game_seconds < 4 * self.quarter_length + self.halftime_length:
            quarter = 4
            clock_seconds = self.quarter_length - ((estimated_game_seconds - 3 * self.quarter_length - self.halftime_length) % self.quarter_length)
        else:
            return {
                'game_quarter': 'overtime',
                'game_clock': 'unknown',
                'game_clock_seconds': 0,
                'estimated_game_time': 'overtime',
                'confidence': 'low'
            }
        
        # Format clock as MM:SS
        minutes = int(clock_seconds // 60)
        seconds = int(clock_seconds % 60)
        clock_display = f"{minutes:02d}:{seconds:02d}"
        
        return {
            'game_quarter': quarter,
            'game_clock': clock_display,
            'game_clock_seconds': int(clock_seconds),
            'estimated_game_time': f"Q{quarter} {clock_display}",
            'confidence': 'medium'  # This is rough estimation
        }
    
    def _build_game_time_index(self):
        """Build index for fast game time lookups"""
        self.game_time_index = {}
        
        for segment in self.parsed_segments:
            if segment.get('game_quarter') and segment['game_quarter'] not in ['pregame', 'halftime', 'overtime']:
                key = f"Q{segment['game_quarter']}_{segment['game_clock']}"
                if key not in self.game_time_index:
                    self.game_time_index[key] = []
                self.game_time_index[key].append(segment)
    
    def get_commentary_at_game_time(
        self, 
        quarter: int, 
        clock: str,
        context_window: int = 60
    ) -> Dict[str, Any]:
        """
        Get commentary at specific game time with context
        
        Args:
            quarter: Game quarter (1-4)
            clock: Game clock in MM:SS format
            context_window: Seconds of context before/after
            
        Returns:
            Commentary context for that game moment
        """
        
        target_key = f"Q{quarter}_{clock}"
        target_seconds = self._clock_to_game_seconds(quarter, clock)
        
        # Find segments around the target time
        relevant_segments = []
        
        for segment in self.parsed_segments:
            if segment.get('game_quarter') == quarter:
                segment_seconds = self._clock_to_game_seconds(
                    segment['game_quarter'], 
                    segment['game_clock']
                )
                
                # Include if within context window
                if abs(segment_seconds - target_seconds) <= context_window:
                    relevant_segments.append(segment)
        
        # Sort by game time
        relevant_segments.sort(key=lambda x: x.get('game_clock_seconds', 0), reverse=True)
        
        # Find the closest segments
        exact_matches = self.game_time_index.get(target_key, [])
        before_segments = [s for s in relevant_segments if s.get('game_clock_seconds', 0) >= target_seconds][-5:]
        after_segments = [s for s in relevant_segments if s.get('game_clock_seconds', 0) < target_seconds][:5:]
        
        return {
            'target_time': f"Q{quarter} {clock}",
            'exact_commentary': exact_matches,
            'commentary_before': before_segments,
            'commentary_after': after_segments,
            'context_summary': self._summarize_commentary_context(relevant_segments),
            'total_segments': len(relevant_segments)
        }
    
    def _clock_to_game_seconds(self, quarter: int, clock: str) -> int:
        """Convert game quarter and clock to total seconds"""
        try:
            if ':' not in clock:
                return 0
            
            minutes, seconds = map(int, clock.split(':'))
            clock_seconds = minutes * 60 + seconds
            
            # Calculate total game seconds
            if quarter == 1:
                return self.quarter_length - clock_seconds
            elif quarter == 2:
                return self.quarter_length + (self.quarter_length - clock_seconds)
            elif quarter == 3:
                return 2 * self.quarter_length + self.halftime_length + (self.quarter_length - clock_seconds)
            elif quarter == 4:
                return 3 * self.quarter_length + self.halftime_length + (self.quarter_length - clock_seconds)
            
            return 0
        except:
            return 0
    
    def _summarize_commentary_context(self, segments: List[Dict]) -> str:
        """Create a summary of commentary context"""
        if not segments:
            return "No commentary available for this time period."
        
        # Combine text from segments
        commentary_text = " ".join([seg.get('text', '') for seg in segments[:10]])  # Limit to prevent overflow
        
        # Basic summary (could be enhanced with LLM)
        return commentary_text[:500] + "..." if len(commentary_text) > 500 else commentary_text
    
    def save_parsed_commentary(self, output_file: str):
        """Save parsed commentary to JSON file"""
        output_data = {
            'metadata': {
                'game_start_time': self.game_start_time,
                'total_segments': len(self.parsed_segments),
                'parsed_at': datetime.now().isoformat()
            },
            'segments': self.parsed_segments,
            'game_time_index': {k: len(v) for k, v in self.game_time_index.items()}
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Saved parsed commentary to {output_file}")
    
    def get_quarter_summary(self, quarter: int) -> Dict[str, Any]:
        """Get summary of commentary for a specific quarter"""
        quarter_segments = [
            seg for seg in self.parsed_segments 
            if seg.get('game_quarter') == quarter
        ]
        
        if not quarter_segments:
            return {'quarter': quarter, 'segments': 0, 'summary': 'No commentary found'}
        
        # Sort by game time
        quarter_segments.sort(key=lambda x: x.get('game_clock_seconds', 0), reverse=True)
        
        # Key moments (look for exciting words/phrases)
        exciting_keywords = ['touchdown', 'interception', 'fumble', 'sack', 'score', 'field goal', 'turnover']
        key_moments = []
        
        for segment in quarter_segments:
            text_lower = segment.get('text', '').lower()
            if any(keyword in text_lower for keyword in exciting_keywords):
                key_moments.append({
                    'time': segment.get('estimated_game_time'),
                    'text': segment.get('text')[:200],
                    'confidence': segment.get('confidence')
                })
        
        return {
            'quarter': quarter,
            'total_segments': len(quarter_segments),
            'key_moments': key_moments[:5],  # Top 5 moments
            'duration_covered': f"{len(quarter_segments) * 3:.0f} seconds of commentary",  # Rough estimate
            'sample_commentary': quarter_segments[:3]  # First 3 segments as sample
        }

# Test the VTT parser
if __name__ == "__main__":
    parser = VTTCommentaryParser(game_start_time="12:14:00")
    
    # Test parsing
    vtt_file = "/Users/bhanuprasadcherukuvada/game-photo-analyser/game-commentary.vtt"
    
    if Path(vtt_file).exists():
        segments = parser.parse_vtt_file(vtt_file)
        
        if segments:
            print(f"\n✅ Successfully parsed {len(segments)} commentary segments")
            
            # Show sample
            print("\n📋 Sample Commentary Segments:")
            for i, segment in enumerate(segments[:3]):
                print(f"Segment {i+1}:")
                print(f"  Video Time: {segment['video_start']} - {segment['video_end']}")
                print(f"  Game Time: {segment.get('estimated_game_time', 'Unknown')}")
                print(f"  Text: {segment['text'][:100]}...")
                print()
            
            # Test game time lookup
            print("🔍 Testing Game Time Lookup:")
            context = parser.get_commentary_at_game_time(2, "10:00")
            print(f"Commentary around Q2 10:00: {len(context['exact_commentary'])} exact, {len(context['commentary_before'])} before")
            
            # Save to file
            parser.save_parsed_commentary("data/commentary/vtt_commentary_parsed.json")
            
        else:
            print("❌ No segments parsed")
    else:
        print(f"❌ VTT file not found: {vtt_file}")