"""
City Tactics - AI Engine
Implements Minimax with Alpha-Beta Pruning for strategic decision making.
"""
import random
import time
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from copy import deepcopy

from game.constants import (
    BUILDINGS, ACTION_COSTS, GRID_ROWS, GRID_COLS,
    HEURISTIC_WEIGHTS, DIFFICULTY
)
from game.player import BuildingType, Move, Player
from game.board import GameBoard
from ai.pathfinding import create_pathfinder_from_board
from game.scoring import ScoringEngine


@dataclass
class AIAction:
    """Represents an AI action/decision."""
    action_type: str  # 'build', 'destroy', 'undo', 'pass'
    building_type: Optional[BuildingType] = None
    position: Optional[Tuple[int, int]] = None
    score: float = 0.0
    
    def __str__(self):
        if self.action_type == 'build':
            return f"Build {self.building_type.name} at {self.position} (score: {self.score:.2f})"
        elif self.action_type == 'destroy':
            return f"Destroy at {self.position} (score: {self.score:.2f})"
        elif self.action_type == 'undo':
            return f"Undo last move (score: {self.score:.2f})"
        else:
            return f"Pass turn (score: {self.score:.2f})"


class GameState:
    """Represents a game state for AI simulation."""
    
    def __init__(self, board: GameBoard, human: Player, ai: Player, 
                 current_turn: str = 'human'):
        self.board = board.copy()
        self.human = human.copy()
        self.ai = ai.copy()
        self.current_turn = current_turn
    
    def copy(self) -> 'GameState':
        """Create a deep copy of this state."""
        return GameState(self.board, self.human, self.ai, self.current_turn)
    
    def get_current_player(self) -> Player:
        """Get the player whose turn it is."""
        return self.human if self.current_turn == 'human' else self.ai
    
    def get_opponent(self) -> Player:
        """Get the opponent player."""
        return self.ai if self.current_turn == 'human' else self.human
    
    def switch_turn(self):
        """Switch to the other player's turn."""
        self.current_turn = 'ai' if self.current_turn == 'human' else 'human'
    
    def apply_income(self):
        """Apply income to the current player."""
        player = self.get_current_player()
        owner = self.current_turn
        
        # Calculate income from board
        income = self.board.calculate_path_efficiency(owner) * 10
        buildings = self.board.get_grid(owner)
        for row in buildings:
            for building in row:
                if building.building_type != BuildingType.EMPTY:
                    income += building.income
        
        player.add_coins(int(income))


class AIEvaluator:
    """Evaluates game states using heuristics."""
    
    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or HEURISTIC_WEIGHTS
    
    def evaluate(self, state: GameState, ai_player: Player) -> float:
        """
        Evaluate the game state from AI's perspective using new scoring system.
        
        Returns:
            Score where higher is better for AI
        """
        human = state.human
        ai = state.ai
        
        # Initialize scoring engine
        scoring = ScoringEngine()
        
        # Point balance (AI points - Human points)
        point_diff = ai.points - human.points
        point_score = point_diff * self.weights['point_balance']
        
        # Scoring opportunities
        ai_opportunities = scoring.get_scoring_opportunities('ai', state.board)
        human_opportunities = scoring.get_scoring_opportunities('human', state.board)
        
        opportunity_score = (
            ai_opportunities['total_potential'] - human_opportunities['total_potential']
        ) * self.weights['scoring_opportunities']
        
        # Penalty risks
        ai_risks = scoring.get_penalty_risks('ai', state.board)
        human_risks = scoring.get_penalty_risks('human', state.board)
        
        penalty_score = (
            human_risks['total_risk'] - ai_risks['total_risk']  # Negative is good for opponent
        ) * self.weights['penalty_avoidance']
        
        # Turn economy
        ai_turns_remaining = ai.max_turns - ai.turns_taken
        human_turns_remaining = human.max_turns - human.turns_taken
        turn_score = (ai_turns_remaining - human_turns_remaining) * self.weights['turn_economy']
        
        # Building count (legacy compatibility)
        ai_buildings = state.board.get_building_count('ai')
        human_buildings = state.board.get_building_count('human')
        building_score = (ai_buildings - human_buildings) * self.weights['building_count'] * 2
        
        # Connected structures (legacy compatibility)
        ai_connected = len(state.board.get_connected_buildings('ai'))
        human_connected = len(state.board.get_connected_buildings('human'))
        connection_score = (ai_connected - human_connected) * self.weights['connected_structures']
        
        # Path efficiency (legacy compatibility)
        ai_efficiency = state.board.calculate_path_efficiency('ai')
        human_efficiency = state.board.calculate_path_efficiency('human')
        efficiency_score = (ai_efficiency - human_efficiency) * self.weights['path_efficiency'] * 5
        
        # Disruption potential (valuable human buildings that can be destroyed)
        disruption_score = self._calculate_disruption_potential(state) * self.weights['disruption_potential']
        
        # Undo availability
        undo_score = (ai.undos_remaining - human.undos_remaining) * 1
        
        total_score = (
            point_score +
            opportunity_score +
            penalty_score +
            turn_score +
            building_score +
            connection_score +
            efficiency_score +
            disruption_score +
            undo_score
        )
        
        return total_score
    
    def _calculate_disruption_potential(self, state: GameState) -> float:
        """Calculate potential disruption value for the AI."""
        potential = 0.0
        scoring = ScoringEngine()
        
        # Find valuable human buildings that AI could destroy
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                building = state.board.get_cell(row, col, 'human')
                if building and building.is_destructible():
                    # Value based on scoring potential and connected status
                    if building.building_type in [BuildingType.HOUSE, BuildingType.OFFICE]:
                        # Calculate what this building is worth
                        score = scoring.calculate_building_score(
                            row, col, 'human', state.board, building.building_type
                        )
                        value = abs(score) if score > 0 else 2  # Default value
                        if building.connected:
                            value *= 1.5
                        potential += value
        
        # Scale by whether AI has turns remaining
        if state.ai.has_turns_remaining():
            return potential * 0.1
        return 0


class AIEngine:
    """
    Main AI engine using Minimax with Alpha-Beta Pruning.
    """
    
    def __init__(self, difficulty: str = 'medium'):
        self.difficulty = difficulty.lower()
        self.settings = DIFFICULTY.get(self.difficulty, DIFFICULTY['medium'])
        self.max_depth = self.settings['ai_depth']
        self.evaluator = AIEvaluator()
        self.nodes_evaluated = 0
        self.start_time = 0
        self.timeout = 5.0  # Max seconds to think
    
    def get_best_action(self, state: GameState) -> AIAction:
        """
        Get the best action for the AI using Minimax.
        
        Args:
            state: Current game state
            
        Returns:
            Best AIAction
        """
        self.nodes_evaluated = 0
        self.start_time = time.time()
        
        # Generate all possible actions
        actions = self._generate_actions(state)
        
        if not actions:
            return AIAction('pass', score=0)
        
        best_action = None
        best_score = float('-inf')
        alpha = float('-inf')
        beta = float('inf')
        
        # Evaluate each action using minimax
        for action in actions:
            if time.time() - self.start_time > self.timeout:
                break
            
            new_state = self._simulate_action(state, action)
            if new_state is None:
                continue
            
            # Apply income for AI's turn
            new_state.apply_income()
            new_state.switch_turn()
            
            score = self._minimax(
                new_state,
                depth=self.max_depth - 1,
                alpha=alpha,
                beta=beta,
                maximizing=False  # Human's turn next
            )
            
            action.score = score
            
            if score > best_score:
                best_score = score
                best_action = action
            
            alpha = max(alpha, score)
        
        # If no best action found, pick a random valid one
        if best_action is None and actions:
            best_action = random.choice(actions)
        
        return best_action or AIAction('pass', score=0)
    
    def _minimax(self, state: GameState, depth: int,
                 alpha: float, beta: float, maximizing: bool) -> float:
        """
        Minimax algorithm with Alpha-Beta pruning.
        
        Args:
            state: Current game state
            depth: Remaining search depth
            alpha: Alpha value for pruning
            beta: Beta value for pruning
            maximizing: True if maximizing player (AI), False if minimizing (Human)
            
        Returns:
            Evaluated score
        """
        # Check timeout
        if time.time() - self.start_time > self.timeout:
            return self.evaluator.evaluate(state, state.ai)
        
        # Terminal conditions
        if depth == 0:
            self.nodes_evaluated += 1
            return self.evaluator.evaluate(state, state.ai)
        
        # Check for game over conditions
        if self._is_game_over(state):
            return self.evaluator.evaluate(state, state.ai)
        
        actions = self._generate_actions(state)
        
        if maximizing:  # AI's turn
            max_score = float('-inf')
            
            for action in actions:
                new_state = self._simulate_action(state, action)
                if new_state is None:
                    continue
                
                new_state.apply_income()
                new_state.switch_turn()
                
                score = self._minimax(new_state, depth - 1, alpha, beta, False)
                max_score = max(max_score, score)
                alpha = max(alpha, score)
                
                if beta <= alpha:  # Beta cutoff
                    break
            
            return max_score
        
        else:  # Human's turn (minimizing)
            min_score = float('inf')
            
            for action in actions:
                new_state = self._simulate_action(state, action)
                if new_state is None:
                    continue
                
                new_state.apply_income()
                new_state.switch_turn()
                
                score = self._minimax(new_state, depth - 1, alpha, beta, True)
                min_score = min(min_score, score)
                beta = min(beta, score)
                
                if beta <= alpha:  # Alpha cutoff
                    break
            
            return min_score
    
    def _generate_actions(self, state: GameState) -> List[AIAction]:
        """Generate all possible actions for the current player."""
        actions = []
        owner = state.current_turn
        player = state.get_current_player()
        
        # Check if player has turns remaining
        if not player.has_turns_remaining():
            return [AIAction('pass', score=0)]
        
        # Build actions
        building_types = [
            BuildingType.ROAD,
            BuildingType.HOUSE,
            BuildingType.FACTORY,
            BuildingType.OFFICE,
            BuildingType.UTILITY,
            BuildingType.PARK,
            BuildingType.COMMERCIAL,
        ]
        
        for btype in building_types:
            # New system doesn't use cost, but check if valid
            if btype.name.lower() not in BUILDINGS:
                continue
            
            valid_positions = state.board.get_all_valid_build_positions(owner, btype)
            
            # Limit positions to evaluate based on difficulty
            max_positions = 10 if self.difficulty == 'easy' else 15 if self.difficulty == 'medium' else 20
            
            if len(valid_positions) > max_positions:
                # Prioritize positions near existing buildings/roads
                valid_positions = self._prioritize_positions(
                    state.board, valid_positions, owner
                )[:max_positions]
            
            for pos in valid_positions:
                actions.append(AIAction('build', btype, pos))
        
        # Destroy actions (if opponent has buildings)
        valid_destroys = state.board.get_all_valid_destroy_positions(owner)
        
        # Prioritize valuable targets
        scoring = ScoringEngine()
        for pos in valid_destroys:
            opponent = 'ai' if owner == 'human' else 'human'
            building = state.board.get_cell(pos[0], pos[1], opponent)
            
            if building and building.is_destructible():
                # Higher priority for scoring buildings
                if building.building_type in [BuildingType.HOUSE, BuildingType.OFFICE]:
                    score = scoring.calculate_building_score(
                        pos[0], pos[1], opponent, state.board, building.building_type
                    )
                    value = abs(score) if score > 0 else 2
                    if building.connected:
                        value *= 1.5
                else:
                    value = 1
                
                actions.append(AIAction('destroy', None, pos, score=value))
        
        # Undo action (if available)
        if player.can_undo():
            # Only consider undo if last action was suboptimal
            if player.moves_history:
                last_move = player.moves_history[-1]
                # Consider undo if the last move had negative impact
                scoring = ScoringEngine()
                if last_move.action == 'build' and last_move.building_type:
                    # Check if this building is causing penalties
                    if last_move.building_type == BuildingType.ROAD:
                        if not state.board.is_road_connected_to_divider(
                            last_move.position[0], last_move.position[1], owner
                        ):
                            actions.append(AIAction('undo', score=-2))
        
        # Pass action (always available)
        actions.append(AIAction('pass'))
        
        # Sort actions by preliminary score for better pruning
        return self._sort_actions(actions, state)
    
    def _prioritize_positions(self, board: GameBoard, 
                            positions: List[Tuple[int, int]], 
                            owner: str) -> List[Tuple[int, int]]:
        """Prioritize positions near existing structures."""
        scored_positions = []
        
        for pos in positions:
            score = 0
            row, col = pos
            
            # Check proximity to existing buildings and roads
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    nr, nc = row + dr, col + dc
                    if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                        building = board.get_cell(nr, nc, owner)
                        if building:
                            if building.building_type != BuildingType.EMPTY:
                                dist = abs(dr) + abs(dc)
                                score += 10 / (dist + 1)
            
            scored_positions.append((score, pos))
        
        # Sort by score descending
        scored_positions.sort(reverse=True)
        return [pos for _, pos in scored_positions]
    
    def _sort_actions(self, actions: List[AIAction], state: GameState) -> List[AIAction]:
        """Sort actions for better alpha-beta pruning efficiency."""
        scored_actions = []
        
        for action in actions:
            score = 0
            
            if action.action_type == 'build':
                # Prefer buildings over roads later in game
                building_count = state.board.get_building_count(state.current_turn)
                
                if action.building_type == BuildingType.ROAD:
                    score = 5 if building_count < 3 else 2
                else:
                    score = BUILDINGS[action.building_type.name.lower()]['income']
                    
                # Bonus for connecting to existing roads
                if action.position:
                    row, col = action.position
                    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nr, nc = row + dr, col + dc
                        neighbor = state.board.get_cell(nr, nc, state.current_turn)
                        if neighbor and neighbor.building_type == BuildingType.ROAD:
                            score += 3
                            break
            
            elif action.action_type == 'destroy':
                score = action.score  # Already calculated
            
            elif action.action_type == 'undo':
                score = 1
            
            else:  # pass
                score = 0
            
            scored_actions.append((score, action))
        
        # Sort descending (best actions first)
        scored_actions.sort(key=lambda x: x[0], reverse=True)
        return [action for _, action in scored_actions]
    
    def _simulate_action(self, state: GameState, action: AIAction) -> Optional[GameState]:
        """Simulate an action and return the new state."""
        new_state = state.copy()
        player = new_state.get_current_player()
        owner = new_state.current_turn
        
        if action.action_type == 'build':
            if not action.building_type or not action.position:
                return None
            
            move = new_state.board.build(
                action.position[0], action.position[1],
                owner, action.building_type
            )
            
            if move:
                # Simulate scoring
                scoring = ScoringEngine()
                score_change = scoring.calculate_building_score(
                    action.position[0], action.position[1], owner, 
                    new_state.board, action.building_type
                )
                player.add_points(score_change)
                player.record_move(move)
            else:
                return None
        
        elif action.action_type == 'destroy':
            if not action.position:
                return None
            
            move = new_state.board.destroy(
                action.position[0], action.position[1], owner
            )
            
            if move:
                # Simulate penalty
                scoring = ScoringEngine()
                penalty = scoring.calculate_destroy_penalty()
                player.subtract_points(abs(penalty))
                player.record_move(move)
            else:
                return None
        
        elif action.action_type == 'undo':
            if not player.can_undo():
                return None
            
            last_move = player.pop_last_move()
            if last_move:
                # Simulate penalty
                scoring = ScoringEngine()
                penalty = scoring.calculate_undo_penalty()
                player.subtract_points(abs(penalty))
                new_state.board.undo_move(last_move)
            else:
                return None
        
        return new_state
    
    def _is_game_over(self, state: GameState) -> bool:
        """Check if the game is over."""
        # Game ends when both players pass consecutively with no moves
        # Or when board is full
        human_full = state.board.get_building_count('human') >= GRID_ROWS * GRID_COLS
        ai_full = state.board.get_building_count('ai') >= GRID_ROWS * GRID_COLS
        
        return human_full and ai_full


def create_ai_engine(difficulty: str = 'medium') -> AIEngine:
    """
    Factory function to create an AI engine.
    
    Args:
        difficulty: 'easy', 'medium', or 'hard'
        
    Returns:
        Configured AIEngine instance
    """
    return AIEngine(difficulty)
