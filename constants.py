"""
City Tactics - Game Constants
Contains all configuration values, colors, and game rules.
"""

# =============================================================================
# WINDOW & DISPLAY SETTINGS
# =============================================================================
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 800
FPS = 60
TITLE = "City Tactics - Urban Strategy Game"

# =============================================================================
# GRID SETTINGS
# =============================================================================
GRID_COLS = 8
GRID_ROWS = 8
CELL_SIZE = 70
GRID_OFFSET_X = 100
GRID_OFFSET_Y = 120

# Divider settings
DIVIDER_WIDTH = 40
DIVIDER_LANE_OFFSET = 20

# Calculate grid positions
HUMAN_GRID_X = GRID_OFFSET_X
AI_GRID_X = GRID_OFFSET_X + (GRID_COLS * CELL_SIZE) + DIVIDER_WIDTH

# =============================================================================
# COLORS - Cartoon Style Palette
# =============================================================================
# Background colors
BG_COLOR = (135, 180, 120)  # Grass green
ROAD_COLOR = (80, 80, 90)  # Asphalt gray
DIVIDER_COLOR = (100, 100, 110)  # Road divider
DIVIDER_LINE = (220, 200, 80)  # Yellow center line

# Grid colors
GRID_LINE_COLOR = (180, 180, 180)
GRID_BG_HUMAN = (200, 210, 180)
GRID_BG_AI = (180, 200, 210)
GRID_HIGHLIGHT = (255, 255, 150, 128)
GRID_SELECT = (100, 200, 255, 180)
GRID_INVALID = (255, 100, 100, 180)

# UI colors
PANEL_BG = (60, 60, 70)
PANEL_BORDER = (120, 120, 130)
BUTTON_BUILD = (80, 160, 80)
BUTTON_BUILD_HOVER = (100, 200, 100)
BUTTON_DESTROY = (180, 60, 60)
BUTTON_DESTROY_HOVER = (220, 80, 80)
BUTTON_UNDO = (160, 140, 80)
BUTTON_UNDO_HOVER = (200, 180, 100)
BUTTON_DISABLED = (100, 100, 100)

# Text colors
TEXT_WHITE = (255, 255, 255)
TEXT_BLACK = (40, 40, 40)
TEXT_GOLD = (255, 215, 0)
TEXT_SILVER = (200, 200, 200)

# Building colors - Cartoon style
HOUSE_COLOR = (240, 180, 100)  # Warm orange
HOUSE_ROOF = (180, 80, 60)  # Red roof
FACTORY_COLOR = (200, 120, 80)  # Brick orange
FACTORY_ROOF = (100, 100, 110)  # Gray roof
OFFICE_COLOR = (100, 150, 200)  # Blue glass
OFFICE_ACCENT = (80, 120, 160)  # Darker blue
UTILITY_COLOR = (100, 180, 100)  # Green
UTILITY_ACCENT = (60, 140, 60)  # Darker green
ROAD_TILE_COLOR = (120, 120, 130)
# New building colors
PARK_COLOR = (80, 200, 80)  # Green park
PARK_ACCENT = (60, 160, 60)  # Darker green
COMMERCIAL_COLOR = (200, 100, 200)  # Purple commercial
COMMERCIAL_ACCENT = (160, 80, 160)  # Darker purple

# =============================================================================
# GAMEPLAY CONSTANTS
# =============================================================================
STARTING_POINTS = 50  # New scoring system
MAX_UNDOS = 3
TURNS_PER_PLAYER = 10  # Each player gets exactly 10 turns

# Building costs and income (legacy compatibility)
BUILDINGS = {
    'road': {'cost': 5, 'income': 1, 'name': 'Road'},
    'house': {'cost': 15, 'income': 3, 'name': 'House'},
    'factory': {'cost': 25, 'income': 5, 'name': 'Factory'},
    'office': {'cost': 30, 'income': 7, 'name': 'Office'},
    'utility': {'cost': 20, 'income': 4, 'name': 'Utility Center'},
    'park': {'cost': 10, 'income': 0, 'name': 'Park'},
    'commercial': {'cost': 20, 'income': 0, 'name': 'Commercial Area'},
}

# New scoring system
SCORING = {
    'residential_adjacent_park': 3,
    'residential_default': 2,
    'commercial_adjacent_street': 3,
    'commercial_default': 2,
    'street_unconnected': -1,
    'undo_penalty': -1,
    'destroy_penalty': -1,
}

# Action costs (legacy - now using points instead)
ACTION_COSTS = {
    'build': 0,  # No cost - uses scoring system
    'destroy': 0,  # No cost - uses penalty system
    'undo': 0,  # No cost - uses penalty system
}

# Income settings
BASE_INCOME = 2  # Base income per turn
CONNECTION_BONUS = 1  # Additional income per connected building
MAX_CONNECTIONS = 4  # Max connections for bonus calculation

# =============================================================================
# DIFFICULTY SETTINGS
# =============================================================================
DIFFICULTY = {
    'easy': {
        'ai_depth': 2,
        'ai_delay': 1.5,
        'income_multiplier': 1.0,
    },
    'medium': {
        'ai_depth': 3,
        'ai_delay': 1.0,
        'income_multiplier': 1.0,
    },
    'hard': {
        'ai_depth': 4,
        'ai_delay': 0.5,
        'income_multiplier': 1.0,
    }
}

# =============================================================================
# UI DIMENSIONS
# =============================================================================
HUD_HEIGHT = 80
PANEL_HEIGHT = 120
BUTTON_WIDTH = 140
BUTTON_HEIGHT = 60
BUTTON_SPACING = 20

# Building selector
SELECTOR_WIDTH = 400
SELECTOR_HEIGHT = 80
SELECTOR_BUTTON_SIZE = 60

# =============================================================================
# ANIMATION SETTINGS
# =============================================================================
ANIMATION_SPEED = 0.15
COIN_POPUP_DURATION = 1.5
PARTICLE_COUNT = 8

# =============================================================================
# AI SETTINGS
# =============================================================================
AI_TIMEOUT = 5.0  # Max time for AI to think
HEURISTIC_WEIGHTS = {
    'point_balance': 2.0,  # Updated from coin_balance
    'connected_structures': 1.5,
    'path_efficiency': 1.0,
    'disruption_potential': 0.8,
    'building_count': 0.5,
    'scoring_opportunities': 2.5,  # New weight for scoring potential
    'penalty_avoidance': 1.2,  # New weight for avoiding penalties
    'turn_economy': 1.8,  # New weight for turn efficiency
}
