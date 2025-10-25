"""
Tests for College Football Data API client
"""

import pytest
from unittest.mock import Mock, patch
import json
from pathlib import Path

from src.api.cfb_client import CollegeFootballDataClient


class TestCollegeFootballDataClient:
    """Test cases for CFB API client"""
    
    def setup_method(self):
        """Setup for each test"""
        self.client = CollegeFootballDataClient(api_key="test_key")
        self.test_game_id = "401525889"
    
    def test_initialization(self):
        """Test client initialization"""
        assert self.client.api_key == "test_key"
        assert self.client.base_url == "https://api.collegefootballdata.com"
        assert "Authorization" in self.client.headers
    
    @patch('src.api.cfb_client.requests.get')
    def test_get_game_players_success(self, mock_get):
        """Test successful player data fetch"""
        # Mock API response
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = [
            {
                "id": "player1",
                "name": "Blake Corum",
                "jersey": "2", 
                "position": "RB",
                "team": "Michigan",
                "stats": {}
            }
        ]
        mock_get.return_value = mock_response
        
        result = self.client.get_game_players(self.test_game_id, use_cache=False)
        
        assert "teams" in result
        assert "players" in result
        assert "Michigan" in result["teams"]
        assert len(result["players"]) == 1
        
        player = result["players"][0]
        assert player["name"] == "Blake Corum"
        assert player["jersey"] == "2"
        assert player["position"] == "RB"
    
    @patch('src.api.cfb_client.requests.get')
    def test_get_game_players_api_error(self, mock_get):
        """Test API error handling"""
        mock_get.side_effect = Exception("API Error")
        
        result = self.client.get_game_players(self.test_game_id, use_cache=False)
        
        # Should fall back to mock data
        assert "teams" in result
        assert "note" in result
        assert "Mock data" in result["note"]
    
    def test_process_player_data(self):
        """Test player data processing"""
        raw_data = [
            {
                "id": "player1",
                "name": "Blake Corum",
                "jersey": "2",
                "position": "RB", 
                "team": "Michigan"
            },
            {
                "id": "player2",
                "name": "Marvin Harrison Jr.",
                "jersey": "2",
                "position": "WR",
                "team": "Ohio State"
            }
        ]
        
        result = self.client._process_player_data(raw_data)
        
        assert len(result["teams"]) == 2
        assert "Michigan" in result["teams"]
        assert "Ohio State" in result["teams"]
        assert len(result["players"]) == 2
        assert result["total_players"] == 2
    
    def test_mock_data_structure(self):
        """Test mock data has correct structure"""
        mock_data = self.client._get_mock_player_data(self.test_game_id)
        
        assert "teams" in mock_data
        assert "players" in mock_data
        assert "total_players" in mock_data
        assert "Michigan" in mock_data["teams"]
        assert "Ohio State" in mock_data["teams"]
        
        # Check player structure
        michigan_players = mock_data["teams"]["Michigan"]["players"]
        assert len(michigan_players) > 0
        
        player = michigan_players[0]
        assert "name" in player
        assert "jersey" in player
        assert "position" in player
        assert "team" in player


@pytest.fixture
def mock_api_client():
    """Fixture providing a mocked API client"""
    return CollegeFootballDataClient(api_key="test_key")