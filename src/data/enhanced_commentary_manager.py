"""
Enhanced Commentary Manager
Combines ESPN play-by-play data with YouTube VTT commentary for rich context
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

from .vtt_commentary_parser import VTTCommentaryParser
from .commentary_storage import CommentaryStorage

class EnhancedCommentaryManager:
    """Manages both ESPN structured data and YouTube commentary"""
    
    def __init__(self, vtt_file_path: str = None):
        """Initialize with optional VTT file path"""
        self.espn_storage = CommentaryStorage()
        self.vtt_parser = VTTCommentaryParser(game_start_time="12:14:00")
        
        # Load VTT commentary if available
        self.vtt_commentary = {}
        if vtt_file_path and Path(vtt_file_path).exists():
            self.load_vtt_commentary(vtt_file_path)
        
        # Try to load pre-parsed commentary
        parsed_vtt_file = "data/commentary/vtt_commentary_parsed.json"
        if Path(parsed_vtt_file).exists():
            self.load_parsed_vtt_commentary(parsed_vtt_file)
    
    def load_vtt_commentary(self, vtt_file_path: str):
        """Load and parse VTT commentary file"""
        print(f"Loading VTT commentary from: {vtt_file_path}")
        
        segments = self.vtt_parser.parse_vtt_file(vtt_file_path)
        
        if segments:
            print(f"✓ Loaded {len(segments)} commentary segments")
            
            # Save parsed data for future use
            output_file = "data/commentary/vtt_commentary_parsed.json"
            Path("data/commentary").mkdir(parents=True, exist_ok=True)
            self.vtt_parser.save_parsed_commentary(output_file)
            
            # Parser already builds the lookup structure
            pass
        else:
            print("❌ Failed to parse VTT commentary")
    
    def load_parsed_vtt_commentary(self, parsed_file: str):
        """Load pre-parsed VTT commentary"""
        try:
            with open(parsed_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.vtt_parser.parsed_segments = data.get('segments', [])
            self.vtt_parser._build_game_time_index()
            
            print(f"✓ Loaded {len(self.vtt_parser.parsed_segments)} pre-parsed commentary segments")
            
        except Exception as e:
            print(f"Error loading parsed VTT: {e}")
    
    def get_enhanced_commentary_context(
        self,
        game_id: str,
        quarter: int,
        clock: str,
        context_window: int = 90
    ) -> Dict[str, Any]:
        """
        Get rich commentary context combining ESPN data and YouTube commentary
        
        Args:
            game_id: ESPN game ID
            quarter: Game quarter (1-4)
            clock: Game clock in MM:SS format
            context_window: Seconds of context around target time
            
        Returns:
            Enhanced commentary with both structured data and rich narration
        """
        
        # Get ESPN structured data
        espn_context = self.espn_storage.get_commentary_until_timestamp(game_id, quarter, clock)
        
        # Get VTT commentary context
        vtt_context = self.vtt_parser.get_commentary_at_game_time(quarter, clock, context_window)
        
        # Combine and enhance
        enhanced_context = self._combine_commentary_sources(espn_context, vtt_context, quarter, clock)
        
        return enhanced_context
    
    def _combine_commentary_sources(
        self,
        espn_context: Dict[str, Any],
        vtt_context: Dict[str, Any], 
        quarter: int,
        clock: str
    ) -> Dict[str, Any]:
        """Combine ESPN and VTT commentary into enhanced context"""
        
        target_time = f"Q{quarter} {clock}"
        
        # Build enhanced context
        enhanced = {
            'target_moment': {
                'quarter': quarter,
                'clock': clock,
                'timestamp': target_time
            },
            
            # ESPN structured data
            'espn_data': {
                'available': not espn_context.get('error'),
                'current_score': espn_context.get('current_score', {}),
                'total_plays': espn_context.get('total_plays', 0),
                'recent_plays': espn_context.get('recent_context', []),
                'scoring_plays': espn_context.get('scoring_plays_until', []),
                'key_moments': espn_context.get('key_moments_until', [])
            },
            
            # YouTube commentary
            'live_commentary': {
                'available': len(vtt_context.get('exact_commentary', [])) > 0 or len(vtt_context.get('commentary_before', [])) > 0,
                'exact_moment': vtt_context.get('exact_commentary', []),
                'leading_up': vtt_context.get('commentary_before', [])[:5],
                'following': vtt_context.get('commentary_after', [])[:3],
                'context_summary': vtt_context.get('context_summary', ''),
                'total_segments': vtt_context.get('total_segments', 0)
            },
            
            # Enhanced analysis
            'moment_analysis': self._analyze_moment_context(espn_context, vtt_context, quarter, clock),
            
            # Quick access info
            'quick_context': {
                'score_at_moment': espn_context.get('current_score', {'home': '?', 'away': '?'}),
                'game_situation': self._determine_game_situation(espn_context, quarter, clock),
                'commentary_highlights': self._extract_commentary_highlights(vtt_context),
                'key_players_mentioned': self._extract_player_mentions(vtt_context)
            }
        }
        
        return enhanced
    
    def _analyze_moment_context(
        self,
        espn_context: Dict[str, Any],
        vtt_context: Dict[str, Any],
        quarter: int,
        clock: str
    ) -> Dict[str, Any]:
        """Analyze the significance of this moment"""
        
        analysis = {
            'game_stage': self._determine_game_stage(quarter, clock),
            'momentum': 'unknown',
            'stakes': 'unknown',
            'context_quality': 'medium'
        }
        
        # Analyze game stage
        if quarter <= 2:
            analysis['game_stage'] = 'early_game' if quarter == 1 else 'first_half_end' if ':' in clock and int(clock.split(':')[0]) < 5 else 'first_half'
        elif quarter == 3:
            analysis['game_stage'] = 'third_quarter'
        else:
            minutes_left = int(clock.split(':')[0]) if ':' in clock else 15
            if minutes_left <= 5:
                analysis['game_stage'] = 'final_moments'
            else:
                analysis['game_stage'] = 'fourth_quarter'
        
        # Determine stakes based on score and time
        current_score = espn_context.get('current_score', {})
        if current_score and isinstance(current_score.get('home'), int) and isinstance(current_score.get('away'), int):
            score_diff = abs(current_score['home'] - current_score['away'])
            
            if quarter >= 4 and score_diff <= 7:
                analysis['stakes'] = 'very_high'
            elif quarter >= 3 and score_diff <= 14:
                analysis['stakes'] = 'high'
            elif score_diff <= 3:
                analysis['stakes'] = 'high'
            else:
                analysis['stakes'] = 'medium'
        
        # Assess commentary excitement level
        commentary_text = ' '.join([
            seg.get('text', '') for seg in vtt_context.get('commentary_before', [])
        ]).lower()
        
        exciting_words = ['touchdown', 'incredible', 'amazing', 'breaks free', 'big play', 'wow', 'spectacular']
        excitement_level = sum(1 for word in exciting_words if word in commentary_text)
        
        if excitement_level >= 3:
            analysis['momentum'] = 'high_excitement'
        elif excitement_level >= 1:
            analysis['momentum'] = 'building'
        else:
            analysis['momentum'] = 'steady'
        
        # Overall context quality
        has_espn = not espn_context.get('error')
        has_commentary = len(vtt_context.get('commentary_before', [])) > 0
        
        if has_espn and has_commentary:
            analysis['context_quality'] = 'excellent'
        elif has_espn or has_commentary:
            analysis['context_quality'] = 'good'
        else:
            analysis['context_quality'] = 'limited'
        
        return analysis
    
    def _determine_game_stage(self, quarter: int, clock: str) -> str:
        """Determine what stage of the game this represents"""
        if quarter == 1:
            return "opening_quarter"
        elif quarter == 2:
            minutes_left = int(clock.split(':')[0]) if ':' in clock else 15
            return "first_half_final_minutes" if minutes_left <= 5 else "second_quarter"
        elif quarter == 3:
            return "third_quarter"
        elif quarter == 4:
            minutes_left = int(clock.split(':')[0]) if ':' in clock else 15
            if minutes_left <= 2:
                return "final_two_minutes"
            elif minutes_left <= 5:
                return "fourth_quarter_crunch_time"
            else:
                return "fourth_quarter"
        else:
            return "overtime"
    
    def _determine_game_situation(self, espn_context: Dict[str, Any], quarter: int, clock: str) -> str:
        """Determine the current game situation"""
        recent_plays = espn_context.get('recent_context', [])
        
        if recent_plays:
            last_play = recent_plays[-1]
            play_desc = last_play.get('description', '').lower()
            
            if 'touchdown' in play_desc:
                return 'scoring_drive'
            elif 'interception' in play_desc or 'fumble' in play_desc:
                return 'turnover_situation'
            elif 'sack' in play_desc:
                return 'defensive_pressure'
            elif 'field goal' in play_desc:
                return 'field_goal_attempt'
        
        # Based on field position
        if recent_plays:
            yard_line = recent_plays[-1].get('yard_line', 50)
            if yard_line <= 20:
                return 'red_zone'
            elif yard_line <= 35:
                return 'scoring_position'
        
        return 'regular_play'
    
    def _extract_commentary_highlights(self, vtt_context: Dict[str, Any]) -> List[str]:
        """Extract key highlights from commentary"""
        highlights = []
        
        all_commentary = (
            vtt_context.get('exact_commentary', []) +
            vtt_context.get('commentary_before', [])[:3]
        )
        
        for segment in all_commentary:
            # Handle case where segment might be a string instead of dict
            if isinstance(segment, dict):
                text = segment.get('text', '').strip()
            elif isinstance(segment, str):
                text = segment.strip()
            else:
                continue
                
            if len(text) > 20:  # Meaningful length
                # Look for exciting moments
                if any(word in text.lower() for word in ['touchdown', 'incredible', 'breaks free', 'amazing']):
                    highlights.append(text[:150] + "..." if len(text) > 150 else text)
        
        return highlights[:3]  # Top 3 highlights
    
    def _extract_player_mentions(self, vtt_context: Dict[str, Any]) -> List[str]:
        """Extract player names mentioned in commentary"""
        mentioned_players = set()
        
        # Common Michigan/Ohio State player names from 2023
        known_players = [
            'McCarthy', 'Corum', 'Edwards', 'Wilson', 'Harrison', 'Henderson', 
            'Stroud', 'Egbuka', 'Marvin Harrison', 'JJ McCarthy', 'Blake Corum'
        ]
        
        all_commentary = (
            vtt_context.get('exact_commentary', []) +
            vtt_context.get('commentary_before', [])[:5]
        )
        
        for segment in all_commentary:
            # Handle case where segment might be a string instead of dict
            if isinstance(segment, dict):
                text = segment.get('text', '')
            elif isinstance(segment, str):
                text = segment
            else:
                continue
                
            for player in known_players:
                if player.lower() in text.lower():
                    mentioned_players.add(player)
        
        return list(mentioned_players)[:5]  # Top 5 mentioned
    
    def get_game_summary_with_commentary(self, game_id: str) -> Dict[str, Any]:
        """Get comprehensive game summary with both data sources"""
        
        # Get ESPN summary
        espn_summary = self.espn_storage.get_game_summary(game_id)
        
        # Get quarter summaries from VTT
        quarter_summaries = {}
        for quarter in [1, 2, 3, 4]:
            quarter_summaries[f"Q{quarter}"] = self.vtt_parser.get_quarter_summary(quarter)
        
        return {
            'game_overview': espn_summary.get('game_info', {}),
            'total_plays': espn_summary.get('total_plays', 0),
            'scoring_plays': espn_summary.get('scoring_plays', []),
            'espn_key_moments': espn_summary.get('key_moments', []),
            'quarter_commentary': quarter_summaries,
            'commentary_stats': {
                'total_vtt_segments': len(self.vtt_parser.parsed_segments),
                'coverage_quality': self._assess_coverage_quality()
            }
        }
    
    def _assess_coverage_quality(self) -> str:
        """Assess the quality of available commentary coverage"""
        vtt_segments = len(self.vtt_parser.parsed_segments)
        
        if vtt_segments > 5000:
            return 'excellent'
        elif vtt_segments > 2000:
            return 'good'
        elif vtt_segments > 500:
            return 'fair'
        else:
            return 'limited'

# Test the enhanced commentary manager
if __name__ == "__main__":
    print("🏈 Testing Enhanced Commentary Manager")
    print("=" * 50)
    
    # Initialize with VTT file
    vtt_file = "/Users/bhanuprasadcherukuvada/game-photo-analyser/game-commentary.vtt"
    manager = EnhancedCommentaryManager(vtt_file_path=vtt_file)
    
    # Test enhanced context
    print("\\n🔍 Testing Enhanced Commentary Context:")
    context = manager.get_enhanced_commentary_context("401520434", 2, "10:30")
    
    print(f"Target: {context['target_moment']['timestamp']}")
    print(f"ESPN Data Available: {context['espn_data']['available']}")
    print(f"Live Commentary Available: {context['live_commentary']['available']}")
    print(f"Context Quality: {context['moment_analysis']['context_quality']}")
    print(f"Game Stakes: {context['moment_analysis']['stakes']}")
    print(f"Commentary Segments: {context['live_commentary']['total_segments']}")
    
    # Show sample commentary
    if context['live_commentary']['leading_up']:
        print("\\n📺 Sample Live Commentary:")
        for i, segment in enumerate(context['live_commentary']['leading_up'][:2]):
            print(f"  {i+1}. {segment.get('estimated_game_time', 'Unknown')}: {segment.get('text', '')[:100]}...")
    
    # Test game summary
    print("\\n📊 Game Summary with Commentary:")
    summary = manager.get_game_summary_with_commentary("401520434")
    print(f"Commentary Coverage Quality: {summary['commentary_stats']['coverage_quality']}")
    print(f"Total VTT Segments: {summary['commentary_stats']['total_vtt_segments']}")
    
    print("\\n✅ Enhanced Commentary Manager ready!")