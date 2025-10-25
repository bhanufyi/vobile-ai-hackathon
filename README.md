# College Football Photo Context Analyzer 🏈

A comprehensive system that analyzes college football game photos by combining Claude Vision AI with the College Football Data API to provide rich contextual analysis including player identification, game statistics, and tactical insights.

## Features

- **🔍 Advanced Player Identification**: Uses Claude Vision to identify players by jersey numbers, team colors, and positions
- **📊 Rich Game Context**: Integrates with College Football Data API for real-time roster and game statistics
- **🎯 Comprehensive Analysis**: Synthesizes visual analysis with game data for detailed insights
- **🖥️ Interactive Interface**: User-friendly Streamlit web application
- **⚡ Real-time Processing**: Fast analysis with caching for improved performance

## Quick Start

### Prerequisites

- Python 3.9 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Anthropic API key
- College Football Data API key (optional - falls back to mock data)

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd game-photo-analyser
```

2. **Install uv (if not already installed):**
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

3. **Set up the project with uv:**
```bash
# Create virtual environment and install dependencies
uv sync

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

4. **Configure environment variables:**
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your API keys
# Required:
ANTHROPIC_API_KEY=your_anthropic_key_here

# Optional (uses mock data if not provided):
COLLEGE_FOOTBALL_API_KEY=KJSdUhJdfOr5na8JKW3bLA5w2l68EN79Tivx72/o3dok6KxT4njyWV9Xq3BCN4RL
```

5. **Run the application:**
```bash
# Start the Streamlit app
uv run streamlit run src/ui/streamlit_app.py

# Or using Python directly
python -m streamlit run src/ui/streamlit_app.py
```

6. **Open your browser:**
   - Navigate to `http://localhost:8501`
   - Upload a college football photo
   - Get comprehensive analysis!

## Project Structure

```
game-photo-analyser/
├── src/
│   ├── api/
│   │   ├── __init__.py
│   │   └── cfb_client.py           # College Football Data API client
│   ├── vision/
│   │   ├── __init__.py
│   │   └── player_identifier.py    # Claude Vision player identification
│   ├── synthesis/
│   │   ├── __init__.py
│   │   └── context_synthesizer.py  # Context synthesis and analysis
│   └── ui/
│       ├── __init__.py
│       └── streamlit_app.py        # Web interface
├── data/
│   ├── cache/                      # API response cache
│   ├── sample_photos/              # Sample images for testing
│   └── players/                    # Player data storage
├── tests/                          # Unit tests
├── pyproject.toml                  # Project dependencies and configuration
├── .env.example                    # Environment variables template
├── .gitignore
└── README.md
```

## How It Works

### 1. Photo Upload
Users upload college football game photos through the Streamlit interface.

### 2. Player Identification
- **Visual Analysis**: Claude Vision analyzes the photo to identify:
  - Jersey numbers (front, back, shoulders)
  - Team colors and uniforms
  - Player positions and formations
  - Actions and movements

### 3. Game Context Integration
- **API Data**: Fetches comprehensive game data from College Football Data API:
  - Team rosters with player details
  - Game statistics and information
  - Play-by-play data (optional)
  - Historical context

### 4. Context Synthesis
- **Comprehensive Analysis**: Combines visual and contextual data:
  - Detailed play breakdown
  - Player performance context
  - Tactical analysis
  - Game situation assessment
  - Strategic insights

### 5. Rich Output
- **Multi-layered Results**:
  - Identified players with confidence scores
  - Scene analysis and play type
  - Comprehensive narrative analysis
  - Key insights and player spotlights

## API Integration

### College Football Data API

The application integrates with the College Football Data API to fetch:

- **Game Players**: `/games/players?id={game_id}`
- **Play-by-Play**: `/plays?gameId={game_id}&year={year}`
- **Team Rosters**: `/roster?team={team}&year={year}`
- **Game Information**: `/games?id={game_id}`

### Anthropic Claude API

Uses Claude-3.5-Sonnet for:
- Advanced computer vision analysis
- Player identification and tracking
- Context synthesis and narrative generation
- Tactical analysis and insights

## Configuration Options

### Game Settings
- **Game ID**: ESPN Game ID (default: Michigan vs Ohio State 2023)
- **Season**: Year for roster data
- **Teams**: Automatic detection from game data

### Analysis Settings
- **Play Context**: Include/exclude play-by-play data
- **Confidence Threshold**: Minimum confidence for player identification
- **Timestamp**: Optional game timestamp for context

### Advanced Features
- **Caching**: Automatic API response caching for performance
- **Mock Data**: Fallback data when APIs are unavailable
- **Error Handling**: Graceful degradation and error recovery

## Development

### Running Tests
```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src
```

### Code Quality
```bash
# Format code
uv run black src/

# Lint code
uv run ruff check src/

# Type checking
uv run mypy src/
```

### Adding Dependencies
```bash
# Add new dependency
uv add package_name

# Add development dependency
uv add --dev package_name
```

## Example Usage

### Basic Analysis
1. Upload a college football game photo
2. Select game ID (default: Michigan vs Ohio State 2023)
3. Click "Analyze Photo"
4. View comprehensive results across multiple tabs

### Advanced Analysis
1. Configure specific game timestamp
2. Enable play-by-play context
3. Adjust confidence thresholds
4. Get detailed tactical analysis

## Sample Output

```
🎬 THE MOMENT
Blake Corum (#2, Michigan RB) powers through the Ohio State defensive line 
in a crucial 3rd and short situation. The offensive line creates a gap 
between the guard and center, with Corum showing excellent vision to hit 
the hole at full speed.

⚡ THE CONTEXT
With Michigan leading 14-10 in the 3rd quarter, this play represents a 
critical moment in the rivalry game. Corum has been Michigan's offensive 
catalyst, averaging 5.2 yards per carry entering this drive.

🔥 THE STAKES
This conversion keeps Michigan's scoring drive alive and potentially extends 
their lead in a defensive battle. The crowd energy and player intensity 
suggest this moment could shift game momentum.
```

## Troubleshooting

### Common Issues

**API Key Errors:**
- Ensure `ANTHROPIC_API_KEY` is set in `.env`
- Verify API key permissions and usage limits

**Photo Analysis Failures:**
- Check image format (JPG, PNG supported)
- Ensure good image quality and visible jersey numbers
- Verify sufficient lighting and clear player visibility

**Game Data Issues:**
- Confirm valid ESPN Game ID
- Check College Football Data API key if using real data
- Fallback to mock data is automatic

### Performance Optimization

- **Caching**: Results are automatically cached for repeated analyses
- **Image Size**: Optimal image size is 1024x768 or higher
- **Batch Processing**: For multiple photos, process sequentially

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make changes and add tests
4. Run quality checks: `uv run black . && uv run ruff check .`
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- **Claude AI**: Advanced vision and language processing
- **College Football Data API**: Comprehensive game and player data
- **Streamlit**: Interactive web application framework
- **Michigan vs Ohio State**: The greatest rivalry in college football

---

**🏈 Ready to analyze some college football action? Upload your first photo and see the magic happen!**