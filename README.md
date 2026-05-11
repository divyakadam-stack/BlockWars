# City Tactics - Urban Strategy Game

A competitive turn-based 2-player strategy game inspired by city-building board games. Built with Python and Pygame.

## Game Concept

- **Human vs AI** gameplay on a split dual-grid board
- Build roads and structures (House, Factory, Office, Utility Center)
- Earn passive income from connected buildings
- Disrupt opponent's development strategically
- Use Minimax AI with Alpha-Beta Pruning and A* pathfinding

## Features

- **Grid-based board**: 8x8 per side with central road divider
- **Turn-based gameplay**: Build, destroy, or undo actions
- **Multiple building types**: Each with unique costs and income rates
- **Connection system**: Roads connect buildings for bonus income
- **Smart AI**: Uses Minimax with Alpha-Beta pruning for strategic decisions
- **A* Pathfinding**: Optimizes road placement for maximum efficiency
- **Difficulty levels**: Easy, Medium, Hard with varying AI depth
- **Polished UI**: Cartoon-style graphics with smooth animations

## Installation

### Requirements
- Python 3.7 or higher
- Pygame 2.5.0 or higher

### Setup

1. **Clone or extract the game files**

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Run the game**:
```bash
python main.py
```

## How to Play

### Basic Controls
- **BUILD**: Click BUILD button → Select building type → Click on your grid
- **DESTROY**: Click DESTROY button → Click on AI's buildings
- **UNDO**: Revert your last move (costs 5 coins, limited to 3 uses)
- **PASS**: Skip your turn

### Keyboard Shortcuts
- **ESC**: Cancel current action / Pass turn
- **R**: Restart game
- **D**: Change difficulty
- **Q**: Quit game
- **B**: Quick build mode
- **X**: Quick destroy mode
- **U**: Quick undo

### Buildings

| Building | Cost | Income | Description |
|----------|------|--------|-------------|
| Road | 5 | 1 | Connects buildings for bonus income |
| House | 15 | 3 | Basic residential building |
| Factory | 25 | 5 | Industrial production building |
| Office | 30 | 7 | Commercial office building |
| Utility | 20 | 4 | Support infrastructure |

### Game Rules

1. Each player starts with **50 coins**
2. Earn **base income + building income** each turn
3. **Connected buildings** earn bonus income
4. **Destroying** opponent buildings costs 15 coins
5. **Undo** costs 5 coins and has limited uses
6. Game ends after **30 turns** or when board is full
7. Highest score wins!

### Strategy Tips

- Build roads first to connect future buildings
- Protect your connected structures from destruction
- Time your destroys when opponent has valuable connected buildings
- Use undo sparingly for expensive mistakes
- Balance building count vs efficiency

## Project Structure

```
city_tactics/
├── main.py                 # Game entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── game/
│   ├── __init__.py
│   ├── constants.py       # Game configuration
│   ├── player.py          # Player and building classes
│   ├── board.py           # Grid management
│   └── engine.py          # Game logic and state
├── ai/
│   ├── __init__.py
│   ├── ai_engine.py       # Minimax with Alpha-Beta
│   └── pathfinding.py     # A* implementation
├── ui/
│   ├── __init__.py
│   ├── renderer.py        # Main rendering
│   └── components.py      # UI components
├── assets/                # (For future asset loading)
└── sounds/               # (For future sound effects)
```

## AI Implementation

The AI uses several advanced techniques:

1. **Minimax Algorithm**: Evaluates future game states
2. **Alpha-Beta Pruning**: Optimizes search by pruning unpromising branches
3. **Heuristic Evaluation**: Considers coin balance, connections, efficiency, disruption
4. **A* Pathfinding**: Finds optimal road placement for connecting buildings

### Difficulty Levels

- **Easy**: AI depth 2, slower thinking, less aggressive
- **Medium**: AI depth 3, balanced strategy
- **Hard**: AI depth 4, aggressive optimization

## Technical Details

### Built With
- **Python 3.x** - Core language
- **Pygame 2.5+** - Graphics and input handling
- **OOP Design** - Modular, extensible architecture

### Architecture
- **Separation of Concerns**: Game logic, AI, and UI are independent
- **State Management**: Clean game state transitions
- **Event-Driven**: Responsive input handling
- **Optimized Drawing**: Efficient rendering pipeline

## Development

### Running Tests
```bash
# Syntax check
python -m py_compile main.py

# Import check
python -c "from game.engine import GameEngine; print('OK')"
```

### Extending the Game

To add new buildings:
1. Add building type to `BuildingType` enum in `game/player.py`
2. Add stats to `BUILDINGS` dict in `game/constants.py`
3. Add drawing logic in `ui/renderer.py`

To modify AI behavior:
1. Adjust `HEURISTIC_WEIGHTS` in `game/constants.py`
2. Modify evaluation in `ai/ai_engine.py`

## License

This project is open source. Feel free to modify and distribute.

## Credits

Created for desktop strategy game enthusiasts.

Enjoy the game!
