"""
City Tactics - Scoring Engine
Handles all scoring calculations, adjacency checks, and penalty assessments.
"""
from typing import List, Tuple, Dict, Set, Optional
from collections import defaultdict

from game.constants import (
    GRID_ROWS, GRID_COLS, SCORING,
    ROAD_TILE_COLOR, PARK_COLOR, COMMERCIAL_COLOR
)
from game.player import BuildingType, Building


class ScoringEngine:
    """Handles all scoring calculations for the new gameplay rules."""
    
    def __init__(self):
        self.score_history: Dict[str, List[int]] = {'human': [], 'ai': []}
        self.turn_scores: Dict[str, List[Tuple[str, int]]] = {'human': [], 'ai': []}
    
    def calculate_building_score(self, row: int, col: int, owner: str,
                                board, building_type: BuildingType) -> int:
        """
        Calculate score for placing a building based on adjacency rules.
        
        Args:
            row, col: Position of the building
            owner: Player who owns the building
            board: GameBoard instance
            building_type: Type of building being placed
            
        Returns:
            Score change (positive or negative)
        """
        if building_type == BuildingType.HOUSE:
            return self._calculate_residential_score(row, col, owner, board)
        elif building_type == BuildingType.OFFICE:
            return self._calculate_commercial_score(row, col, owner, board)
        elif building_type == BuildingType.ROAD:
            return self._calculate_street_penalty(row, col, owner, board)
        else:
            # Other buildings (factory, utility, park, commercial) don't score directly
            return 0
    
    def _calculate_residential_score(self, row: int, col: int, owner: str, board) -> int:
        """Calculate score for residential buildings."""
        adjacent_parks = self._count_adjacent_buildings(
            row, col, owner, board, BuildingType.PARK
        )
        
        if adjacent_parks > 0:
            return SCORING['residential_adjacent_park']
        else:
            return SCORING['residential_default']
    
    def _calculate_commercial_score(self, row: int, col: int, owner: str, board) -> int:
        """Calculate score for commercial buildings."""
        adjacent_streets = self._count_adjacent_buildings(
            row, col, owner, board, BuildingType.ROAD
        )
        
        if adjacent_streets > 0:
            return SCORING['commercial_adjacent_street']
        else:
            return SCORING['commercial_default']
    
    def _calculate_street_penalty(self, row: int, col: int, owner: str, board) -> int:
        """Calculate penalty for unconnected streets."""
        if self._is_connected_to_main_road(row, col, owner, board):
            return 0
        else:
            return SCORING['street_unconnected']
    
    def _count_adjacent_buildings(self, row: int, col: int, owner: str,
                                 board, target_type: BuildingType) -> int:
        """Count adjacent buildings of a specific type."""
        count = 0
        neighbors = self._get_adjacent_positions(row, col)
        
        for nr, nc in neighbors:
            if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                building = board.get_cell(nr, nc, owner)
                if building and building.building_type == target_type:
                    count += 1
        
        return count
    
    def _get_adjacent_positions(self, row: int, col: int) -> List[Tuple[int, int]]:
        """Get orthogonal adjacent positions."""
        return [
            (row - 1, col),  # North
            (row + 1, col),  # South
            (row, col - 1),  # West
            (row, col + 1),  # East
        ]
    
    def _is_connected_to_main_road(self, row: int, col: int, owner: str, board) -> bool:
        """Check if a road is connected to the main road network."""
        # Use BFS to check connectivity to any existing road network
        from collections import deque
        
        visited = set()
        queue = deque([(row, col)])
        
        while queue:
            r, c = queue.popleft()
            if (r, c) in visited:
                continue
            visited.add((r, c))
            
            # Check if this position connects to main road (divider)
            if self._connects_to_divider(r, c, owner, board):
                return True
            
            # Check neighbors
            for nr, nc in self._get_adjacent_positions(r, c):
                if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                    building = board.get_cell(nr, nc, owner)
                    if building and building.building_type == BuildingType.ROAD:
                        if (nr, nc) not in visited:
                            queue.append((nr, nc))
        
        return False
    
    def _connects_to_divider(self, row: int, col: int, owner: str, board) -> bool:
        """Check if a road position connects to the central divider."""
        # Roads in the rightmost column (for human) or leftmost column (for AI)
        # connect to the divider
        if owner == 'human' and col == GRID_COLS - 1:
            return True
        elif owner == 'ai' and col == 0:
            return True
        return False
    
    def calculate_undo_penalty(self) -> int:
        """Calculate penalty for undoing a move."""
        return SCORING['undo_penalty']
    
    def calculate_destroy_penalty(self) -> int:
        """Calculate penalty for destroying opponent's building."""
        return SCORING['destroy_penalty']
    
    def calculate_total_score(self, owner: str, board) -> int:
        """
        Calculate total score for a player based on all buildings on board.
        
        Args:
            owner: Player to calculate score for
            board: GameBoard instance
            
        Returns:
            Total score
        """
        total = 0
        grid = board.get_grid(owner)
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                building = grid[row][col]
                if building.building_type != BuildingType.EMPTY:
                    # Calculate base score for this building
                    score = self.calculate_building_score(
                        row, col, owner, board, building.building_type
                    )
                    total += score
        
        return total
    
    def get_scoring_opportunities(self, owner: str, board) -> Dict[str, int]:
        """
        Get potential scoring opportunities for AI evaluation.
        
        Args:
            owner: Player to evaluate
            board: GameBoard instance
            
        Returns:
            Dictionary of scoring opportunities
        """
        opportunities = {
            'residential_park_adjacent': 0,
            'commercial_street_adjacent': 0,
            'unconnected_street_penalty': 0,
            'total_potential': 0
        }
        
        grid = board.get_grid(owner)
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                if grid[row][col].building_type == BuildingType.EMPTY:
                    # Check potential for residential placement
                    park_adjacent = self._count_adjacent_buildings(
                        row, col, owner, board, BuildingType.PARK
                    )
                    if park_adjacent > 0:
                        opportunities['residential_park_adjacent'] += SCORING['residential_adjacent_park']
                    else:
                        opportunities['residential_park_adjacent'] += SCORING['residential_default']
                    
                    # Check potential for commercial placement
                    street_adjacent = self._count_adjacent_buildings(
                        row, col, owner, board, BuildingType.ROAD
                    )
                    if street_adjacent > 0:
                        opportunities['commercial_street_adjacent'] += SCORING['commercial_adjacent_street']
                    else:
                        opportunities['commercial_street_adjacent'] += SCORING['commercial_default']
                    
                    # Check if road would be unconnected
                    if not self._is_connected_to_main_road(row, col, owner, board):
                        opportunities['unconnected_street_penalty'] += SCORING['street_unconnected']
        
        opportunities['total_potential'] = (
            opportunities['residential_park_adjacent'] +
            opportunities['commercial_street_adjacent'] +
            opportunities['unconnected_street_penalty']
        )
        
        return opportunities
    
    def get_penalty_risks(self, owner: str, board) -> Dict[str, int]:
        """
        Get potential penalty risks for AI evaluation.
        
        Args:
            owner: Player to evaluate
            board: GameBoard instance
            
        Returns:
            Dictionary of penalty risks
        """
        risks = {
            'unconnected_roads': 0,
            'undo_risk': 0,
            'destroy_risk': 0,
            'total_risk': 0
        }
        
        grid = board.get_grid(owner)
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                building = grid[row][col]
                if building.building_type == BuildingType.ROAD:
                    if not self._is_connected_to_main_road(row, col, owner, board):
                        risks['unconnected_roads'] += SCORING['street_unconnected']
        
        risks['total_risk'] = (
            risks['unconnected_roads'] +
            risks['undo_risk'] +
            risks['destroy_risk']
        )
        
        return risks
    
    def record_score_change(self, owner: str, action: str, score_change: int):
        """Record a score change for history tracking."""
        self.turn_scores[owner].append((action, score_change))
    
    def finalize_turn_scores(self, owner: str, board):
        """Finalize and store scores for a turn."""
        total_score = self.calculate_total_score(owner, board)
        self.score_history[owner].append(total_score)
        self.turn_scores[owner] = []  # Reset for next turn
    
    def get_score_summary(self, owner: str) -> Dict[str, int]:
        """Get a summary of scores for a player."""
        if not self.score_history[owner]:
            return {'current': 0, 'total': 0, 'turn_count': 0}
        
        current_score = self.score_history[owner][-1] if self.score_history[owner] else 0
        total_score = sum(self.score_history[owner])
        
        return {
            'current': current_score,
            'total': total_score,
            'turn_count': len(self.score_history[owner])
        }
    
    def reset(self):
        """Reset scoring engine for new game."""
        self.score_history = {'human': [], 'ai': []}
        self.turn_scores = {'human': [], 'ai': []}
