"""
City Tactics - Game Engine
Core game loop, state management, and turn handling.
"""
import random
from typing import Optional, Tuple, List, Dict, Any, Callable
from enum import Enum, auto
from dataclasses import dataclass

import pygame

from game.constants import (
    BUILDINGS, ACTION_COSTS, BASE_INCOME, GRID_ROWS, GRID_COLS,
    DIFFICULTY, TURNS_PER_PLAYER
)
from game.player import Player, BuildingType, Move, Building
from game.board import GameBoard
from game.scoring import ScoringEngine
from ai.ai_engine import create_ai_engine, GameState, AIAction
from ai.pathfinding import create_pathfinder_from_board


class GamePhase(Enum):
    """Game phase states."""
    SETUP = auto()
    HUMAN_TURN = auto()
    AI_TURN = auto()
    ANIMATING = auto()
    GAME_OVER = auto()
    PAUSED = auto()


class ActionMode(Enum):
    """Current player action mode."""
    NONE = auto()
    BUILD = auto()
    DESTROY = auto()
    BUILDING_SELECT = auto()


@dataclass
class GameEvent:
    """Represents a game event for notification system."""
    event_type: str
    data: Dict[str, Any]
    

class GameEngine:
    """
    Main game engine managing all game logic and state.
    """
    
    def __init__(self, difficulty: str = 'medium'):
        # Initialize Pygame
        pygame.init()
        
        # Game state
        self.phase = GamePhase.SETUP
        self.board = GameBoard()
        self.human = Player('HUMAN', is_ai=False)
        self.ai = Player('AI', is_ai=True)
        
        # Turn management
        self.current_turn = 'human'
        self.turn_number = 1
        self.consecutive_passes = 0
        self.action_taken_this_turn = False  # Track if action was taken
        
        # Action state
        self.action_mode = ActionMode.NONE
        self.selected_building_type: Optional[BuildingType] = None
        self.selected_position: Optional[Tuple[int, int]] = None
        self.hovered_cell: Optional[Tuple[int, int, str]] = None  # row, col, owner
        
        # AI
        self.ai_engine = create_ai_engine(difficulty)
        self.ai_thinking = False
        self.ai_action_pending: Optional[AIAction] = None
        self.ai_think_start_time = 0
        
        # Scoring system
        self.scoring_engine = ScoringEngine()
        
        # Animation and effects
        self.particles: List[Dict] = []
        self.point_popups: List[Dict] = []  # Changed from coin_popups
        
        # Event callbacks
        self.event_callbacks: List[Callable] = []
        
        # Difficulty settings
        self.difficulty = difficulty
        self.settings = DIFFICULTY[difficulty]
        
        # Game over condition
        self.winner: Optional[str] = None
        self.game_over_reason = ""
        
        # Message log
        self.messages: List[str] = []
        self.max_messages = 5
        
        # Initialize game
        self._start_game()
    
    def _start_game(self):
        """Initialize a new game."""
        self.phase = GamePhase.HUMAN_TURN
        self.current_turn = 'human'
        self.turn_number = 1
        self.consecutive_passes = 0
        self.action_taken_this_turn = False
        self.winner = None
        self.messages = ["Game started! Human's turn."]
        
        # Reset players
        self.human.reset()
        self.ai.reset()
        
        # Reset board
        self.board.reset()
        
        # Reset scoring
        self.scoring_engine.reset()
        
        # Initialize scores
        self._update_scores()
    
    def _update_scores(self):
        """Update scores for all players based on current board state."""
        # Calculate scores for both players
        human_score = self.scoring_engine.calculate_total_score('human', self.board)
        ai_score = self.scoring_engine.calculate_total_score('ai', self.board)
        
        # Update player points
        self.human.points = human_score
        self.ai.points = ai_score
        
        return human_score, ai_score
    
    def _add_point_popup(self, owner: str, amount: int):
        """Add a point popup animation."""
        self.point_popups.append({
            'owner': owner,
            'amount': amount,
            'time': 1.5,
            'max_time': 1.5
        })
    
    def _add_message(self, message: str):
        """Add a message to the log."""
        self.messages.append(message)
        if len(self.messages) > self.max_messages:
            self.messages.pop(0)
    
    def _add_point_popup(self, owner: str, amount: int):
        """Add a point popup animation."""
        self.point_popups.append({
            'owner': owner,
            'amount': amount,
            'time': 1.5,
            'max_time': 1.5
        })
    
    def update(self, dt: float):
        """Update game state (called every frame)."""
        # Update animations
        self._update_animations(dt)
        
        # Handle AI turn
        if self.phase == GamePhase.AI_TURN and not self.ai_thinking:
            self._process_ai_turn()
        
        # Check for AI timeout
        if self.ai_thinking:
            elapsed = pygame.time.get_ticks() - self.ai_think_start_time
            if elapsed > self.settings['ai_delay'] * 1000 and self.ai_action_pending:
                self._execute_ai_action()
    
    def _update_animations(self, dt: float):
        """Update animation states."""
        # Update point popups
        for popup in self.point_popups[:]:
            popup['time'] -= dt
            if popup['time'] <= 0:
                self.point_popups.remove(popup)
    
    def _process_ai_turn(self):
        """Start AI thinking process."""
        self.ai_thinking = True
        self.ai_think_start_time = pygame.time.get_ticks()
        
        # Create game state for AI
        state = GameState(self.board, self.human, self.ai, 'ai')
        
        # Get AI decision
        self.ai_action_pending = self.ai_engine.get_best_action(state)
    
    def _execute_ai_action(self):
        """Execute the AI's chosen action."""
        if not self.ai_action_pending:
            self.ai_thinking = False
            self._end_turn()
            return
        
        action = self.ai_action_pending
        self.ai_action_pending = None
        self.ai_thinking = False
        
        if action.action_type == 'build':
            self._execute_build('ai', action.position, action.building_type)
        
        elif action.action_type == 'destroy':
            self._execute_destroy('ai', action.position)
        
        elif action.action_type == 'undo':
            self._execute_undo('ai')
        
        else:  # pass
            self._add_message("AI passed its turn.")
            self.consecutive_passes += 1
        
        self._end_turn()
    
    def _execute_build(self, owner: str, position: Tuple[int, int], 
                       building_type: BuildingType) -> bool:
        """Execute a build action."""
        player = self.human if owner == 'human' else self.ai
        
        # Check if player has turns remaining
        if not player.has_turns_remaining():
            return False
        
        # Check for multi-tile building placement
        row, col = position
        
        # Get building dimensions from build menu or defaults
        if hasattr(self, 'build_menu') and self.build_menu.selected_option:
            dimensions = self.build_menu.selected_option.dimensions
        else:
            # Default dimensions for legacy building types
            dimensions = {
                BuildingType.ROAD: (1, 1),
                BuildingType.HOUSE: (1, 1),
                BuildingType.FACTORY: (1, 1),
                BuildingType.OFFICE: (1, 1),
                BuildingType.UTILITY: (1, 1),
                BuildingType.PARK: (3, 2),
                BuildingType.COMMERCIAL: (1, 1),
            }.get(building_type, (1, 1))
        
        width, height = dimensions
        
        # Check bounds for multi-tile buildings
        if (row < 0 or col < 0 or 
            row + height > GRID_ROWS or col + width > GRID_COLS):
            return False
        
        # Check for overlaps
        for r in range(row, row + height):
            for c in range(col, col + width):
                building = self.board.get_cell(r, c, owner)
                if building and building.building_type != BuildingType.EMPTY:
                    return False
        
        # Place the building
        success = False
        for r in range(row, row + height):
            for c in range(col, col + width):
                if r == row and c == col:
                    # Primary position
                    move = self.board.build(r, c, owner, building_type)
                else:
                    # Additional tiles for multi-tile buildings
                    move = self.board.build(r, c, owner, BuildingType.EMPTY)
                
                if move:
                    success = True
        
        if success:
            # Calculate score for this building
            score_change = self.scoring_engine.calculate_building_score(
                row, col, owner, self.board, building_type
            )
            
            # Apply score change
            player.add_points(score_change)
            
            # Record move for primary position
            primary_move = self.board.get_cell(row, col, owner)
            if primary_move:
                player.record_move(primary_move)
            
            # Record scoring change
            self.scoring_engine.record_score_change(
                owner, f'build_{building_type.name}', score_change
            )
            
            self._add_message(
                f"{owner.upper()} built {building_type.name} at ({row}, {col}) {'+' if score_change >= 0 else ''}{score_change} points"
            )
            if score_change != 0:
                self._add_point_popup(owner, score_change)
            
            self.consecutive_passes = 0
            self.action_taken_this_turn = True
            return True
        
        return False
    
    def _execute_destroy(self, owner: str, position: Tuple[int, int]) -> bool:
        """Execute a destroy action."""
        player = self.human if owner == 'human' else self.ai
        
        # Check if player has turns remaining
        if not player.has_turns_remaining():
            return False
        
        move = self.board.destroy(position[0], position[1], owner)
        
        if move:
            # Apply destroy penalty
            penalty = self.scoring_engine.calculate_destroy_penalty()
            player.subtract_points(abs(penalty))
            player.record_move(move)
            
            # Record penalty
            self.scoring_engine.record_score_change(owner, 'destroy', penalty)
            
            opponent = 'AI' if owner == 'human' else 'HUMAN'
            self._add_message(
                f"{owner.upper()} destroyed {opponent}'s building at ({position[0]}, {position[1]})! {penalty} points"
            )
            self._add_point_popup(owner, penalty)
            
            self.consecutive_passes = 0
            self.action_taken_this_turn = True
            return True
        
        return False
    
    def _execute_undo(self, owner: str) -> bool:
        """Execute an undo action."""
        player = self.human if owner == 'human' else self.ai
        
        # Check if player has turns remaining
        if not player.has_turns_remaining():
            return False
        
        if not player.can_undo():
            return False
        
        last_move = player.pop_last_move()
        
        if last_move:
            # Apply undo penalty
            penalty = self.scoring_engine.calculate_undo_penalty()
            player.subtract_points(abs(penalty))
            
            # Undo on board
            self.board.undo_move(last_move)
            
            # Record penalty
            self.scoring_engine.record_score_change(owner, 'undo', penalty)
            
            self._add_message(f"{owner.upper()} undid their last move! {penalty} points")
            self._add_point_popup(owner, penalty)
            
            self.action_taken_this_turn = True
            return True
        
        return False
    
    def _end_turn(self):
        """End the current turn and switch players."""
        # Use a turn for current player
        current_player = self.human if self.current_turn == 'human' else self.ai
        if self.action_taken_this_turn:
            current_player.use_turn()
        
        # Update scores
        self._update_scores()
        
        # Check win conditions
        if self._check_game_over():
            return
        
        # Switch turns
        if self.current_turn == 'human':
            self.current_turn = 'ai'
            self.phase = GamePhase.AI_TURN
        else:
            self.current_turn = 'human'
            self.phase = GamePhase.HUMAN_TURN
            self.turn_number += 1
        
        # Reset action tracking
        self.action_taken_this_turn = False
    
    def _check_game_over(self) -> bool:
        """Check if the game has ended."""
        # Game ends when both players have used all turns
        if not self.human.has_turns_remaining() and not self.ai.has_turns_remaining():
            self._determine_winner("All turns completed!")
            return True
        
        # Game ends if both players pass consecutively
        if self.consecutive_passes >= 2:
            self._determine_winner("Both players passed!")
            return True
        
        return False
    
    def _determine_winner(self, reason: str):
        """Determine the winner based on current state."""
        self.human.update_score()
        self.ai.update_score()
        
        if self.human.score > self.ai.score:
            self.winner = 'human'
        elif self.ai.score > self.human.score:
            self.winner = 'ai'
        else:
            self.winner = 'draw'
        
        self.game_over_reason = reason
        self.phase = GamePhase.GAME_OVER
        self._add_message(f"GAME OVER: {reason}")
    
    # ============ Player Action Methods ============
    
    def set_action_mode(self, mode: ActionMode, building_type: BuildingType = None):
        """Set the current action mode for the human player."""
        self.action_mode = mode
        self.selected_building_type = building_type
        self.selected_position = None
    
    def handle_cell_click(self, row: int, col: int, owner: str) -> bool:
        """Handle a cell click event."""
        if self.phase != GamePhase.HUMAN_TURN:
            return False
        
        # Check if player has already taken an action this turn
        if self.action_taken_this_turn:
            self._add_message("You can only take one action per turn!")
            return False
        
        if owner != 'human' and self.action_mode != ActionMode.DESTROY:
            return False
        
        if self.action_mode == ActionMode.BUILD:
            if self.selected_building_type:
                # Check for multi-tile building placement
                success = self._execute_build('human', (row, col), self.selected_building_type)
                if success:
                    self.action_mode = ActionMode.NONE
                    self.selected_building_type = None
                return success
        
        elif self.action_mode == ActionMode.DESTROY:
            if owner == 'ai':
                success = self._execute_destroy('human', (row, col))
                if success:
                    self.action_mode = ActionMode.NONE
                return success
        
        return False
    
    def handle_undo(self) -> bool:
        """Handle undo request from human player."""
        if self.phase != GamePhase.HUMAN_TURN:
            return False
        
        # Check if player has already taken an action this turn
        if self.action_taken_this_turn:
            self._add_message("You can only take one action per turn!")
            return False
        
        return self._execute_undo('human')
    
    def handle_pass(self):
        """Handle pass turn request."""
        if self.phase == GamePhase.HUMAN_TURN:
            self._add_message("HUMAN passed their turn.")
            self.consecutive_passes += 1
            self.action_taken_this_turn = True
            self._end_turn()
    
    def reset_game(self, difficulty: str = None):
        """Reset the game with optional new difficulty."""
        if difficulty:
            self.difficulty = difficulty
            self.settings = DIFFICULTY[difficulty]
            self.ai_engine = create_ai_engine(difficulty)
        
        self._start_game()
    
    # ============ Query Methods ============
    
    def get_valid_moves(self) -> List[Tuple[int, int]]:
        """Get list of valid move positions for current action mode."""
        if self.action_mode == ActionMode.BUILD and self.selected_building_type:
            return self.board.get_all_valid_build_positions('human', self.selected_building_type)
        elif self.action_mode == ActionMode.DESTROY:
            return self.board.get_all_valid_destroy_positions('human')
        return []
    
    def is_valid_move(self, row: int, col: int, owner: str) -> bool:
        """Check if a move is valid at the given position."""
        if self.action_mode == ActionMode.BUILD and self.selected_building_type:
            return self.board.can_build(row, col, 'human', self.selected_building_type)
        elif self.action_mode == ActionMode.DESTROY:
            return owner == 'ai' and self.board.can_destroy(row, col, 'human')
        return False
    
    def get_player_stats(self, owner: str) -> Dict[str, Any]:
        """Get statistics for a player."""
        player = self.human if owner == 'human' else self.ai
        player.update_score()
        return player.get_stats()
    
    def get_cell_info(self, row: int, col: int, owner: str) -> Optional[Dict]:
        """Get information about a cell."""
        building = self.board.get_cell(row, col, owner)
        if not building:
            return None
        
        return {
            'type': building.building_type.name,
            'owner': building.owner,
            'connected': building.connected,
            'income': building.income,
            'cost': building.cost,
            'color': building.color,
            'accent': building.accent_color,
        }
    
    def get_game_state(self) -> Dict[str, Any]:
        """Get complete game state for serialization."""
        return {
            'phase': self.phase.name,
            'turn': self.current_turn,
            'turn_number': self.turn_number,
            'human': self.get_player_stats('human'),
            'ai': self.get_player_stats('ai'),
            'winner': self.winner,
            'messages': self.messages,
        }
