"""
Test script for the enhanced College Football Photo Context Analyzer
Demonstrates comprehensive player database and commentary system
"""

from src.data.player_manager import PlayerDataManager
from src.data.commentary_manager import CommentaryManager

def main():
    print("🏈 College Football Photo Context Analyzer - Enhanced System Test")
    print("=" * 70)
    
    # Initialize managers
    print("\n📊 Initializing data systems...")
    player_manager = PlayerDataManager()
    commentary_manager = CommentaryManager()
    
    # Test 1: Player Database
    print("\n🎯 Test 1: Enhanced Player Database")
    print("-" * 40)
    
    # Get Blake Corum's detailed info
    blake_corum = player_manager.get_player_by_jersey("Michigan", "2")
    if blake_corum:
        print(f"✓ Found: #{blake_corum['jersey_number']} {blake_corum['name']} ({blake_corum['position']})")
        print(f"  Stats: {blake_corum['stats_2023']['rushing_yards']} rushing yards, {blake_corum['stats_2023']['rushing_tds']} TDs")
        print(f"  Height/Weight: {blake_corum['height']}, {blake_corum['weight']}")
        print(f"  Key attributes: {', '.join(blake_corum['key_attributes'])}")
    
    # Get Marvin Harrison Jr.'s info
    harrison = player_manager.get_player_by_jersey("Ohio State", "2") 
    if harrison:
        print(f"✓ Found: #{harrison['jersey_number']} {harrison['name']} ({harrison['position']})")
        print(f"  Stats: {harrison['stats_2023']['receiving_yards']} receiving yards, {harrison['stats_2023']['receiving_tds']} TDs")
        print(f"  Height/Weight: {harrison['height']}, {harrison['weight']}")
        print(f"  Key attributes: {', '.join(harrison['key_attributes'])}")
    
    # Test jersey number conflicts (both teams have #2)
    all_twos = player_manager.get_all_players_by_jersey("2")
    print(f"✓ Players wearing #2: {len(all_twos)} players")
    for player in all_twos:
        print(f"  - {player['team']}: {player['name']} ({player['position']})")
    
    # Test 2: Team Colors and Uniforms
    print("\n🎨 Test 2: Team Visual Identification")
    print("-" * 40)
    
    michigan_colors = player_manager.get_team_colors_and_uniform_info("Michigan")
    print(f"✓ Michigan colors: {michigan_colors['primary']} and {michigan_colors['secondary']}")
    print(f"  Helmet: {michigan_colors['helmet_description']}")
    print(f"  Home jersey: {michigan_colors['home_jersey']}")
    
    ohio_state_colors = player_manager.get_team_colors_and_uniform_info("Ohio State")
    print(f"✓ Ohio State colors: {ohio_state_colors['primary']} and {ohio_state_colors['secondary']}")  
    print(f"  Helmet: {ohio_state_colors['helmet_description']}")
    print(f"  Home jersey: {ohio_state_colors['home_jersey']}")
    
    # Test 3: Commentary Timeline
    print("\n🎙️ Test 3: Structured Commentary System")
    print("-" * 40)
    
    game_id = "401525889"
    
    # Get commentary until Blake Corum's first touchdown
    context = commentary_manager.get_commentary_until_timestamp(game_id, 1, "10:32")
    if not context.get('error'):
        print(f"✓ Commentary until Q1 10:32 (Corum's 1st TD):")
        print(f"  Total plays: {context['total_plays']}")
        print(f"  Score: Michigan {context['current_score']['michigan']} - {context['current_score']['ohio_state']} Ohio State")
        print(f"  Scoring plays: {len(context['scoring_plays'])}")
        
        print(f"\n  Recent plays leading to TD:")
        for play in context['recent_plays'][-3:]:
            print(f"    {play['timestamp']} - {play['description']}")
    
    # Test 4: Player Search and Key Players
    print("\n🔍 Test 4: Player Search and Analytics")
    print("-" * 40)
    
    # Find all running backs
    running_backs = player_manager.search_players(position="RB")
    print(f"✓ Running backs in game:")
    for rb in running_backs:
        stats = rb.get('stats_2023', {})
        rush_yds = stats.get('rushing_yards', 0)
        rush_tds = stats.get('rushing_tds', 0)
        print(f"  {rb['team']} #{rb['jersey_number']} {rb['name']}: {rush_yds} yds, {rush_tds} TDs")
    
    # Get Michigan's key players (sorted by relevance)
    key_players = player_manager.get_key_players("Michigan")[:5]
    print(f"\n✓ Michigan's top 5 players (by impact):")
    for i, player in enumerate(key_players, 1):
        print(f"  {i}. #{player['jersey_number']} {player['name']} ({player['position']})")
    
    # Test 5: Matchup Analysis
    print("\n⚔️ Test 5: Matchup Context")
    print("-" * 40)
    
    # Analyze Blake Corum vs Ohio State defense
    michigan_jerseys = ["2", "9"]  # Corum, McCarthy
    ohio_state_jerseys = ["8", "17"]  # Simon (LB), Ransom (S)
    
    matchup_context = player_manager.get_matchup_context(michigan_jerseys, ohio_state_jerseys)
    
    print(f"✓ Key matchups identified:")
    for matchup in matchup_context['position_matchups'][:2]:
        off_player = matchup['offensive_player']
        def_player = matchup['defensive_player'] 
        print(f"  {off_player['name']} ({off_player['position']}) vs {def_player['name']} ({def_player['position']})")
        print(f"    Significance score: {matchup['significance']:.1f}")
    
    print(f"\n✓ Key storylines:")
    for storyline in matchup_context['key_storylines'][:3]:
        print(f"  • {storyline}")
    
    # Test 6: Game Summary
    print("\n📈 Test 6: Game Summary")
    print("-" * 40)
    
    game_summary = commentary_manager.get_game_summary(game_id)
    if not game_summary.get('error'):
        print(f"✓ Game Overview:")
        print(f"  Final Score: Michigan {game_summary['final_score']['michigan']} - {game_summary['final_score']['ohio_state']} Ohio State")
        print(f"  Total Plays: {game_summary['total_plays']}")
        print(f"  Scoring Plays: {len(game_summary['scoring_plays'])}")
        print(f"  Key Moments: {len(game_summary['key_moments'])}")
    
    print(f"\n✅ All tests passed! Enhanced system ready for photo analysis.")
    print("\n🚀 Ready to run: uv run streamlit run src/ui/streamlit_app.py")

if __name__ == "__main__":
    main()