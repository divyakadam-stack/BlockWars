"""
City Tactics - Game Board Logic
Handles grid management, building placement, and connection calculations.
"""
from typing import List, Tuple, Optional, Set, Dict
from copy import deepcopy
from collections import deque

from game.constants import (
    GRID_ROWS, GRID_COLS, CONNECTION_BONUS, MAX_CONNECTIONS
)
from game.player import Building, BuildingType, Move


class GameBoard:
    """Manages the dual-grid game board for both players."""
    
    def __init__(self):
        # Human player grid (left side)
        self.human_grid: List[List[Building]] = self._create_empty_grid('human')
        # AI player grid (right side)
        self.ai_grid: List[List[Building]] = self._create_empty_grid('ai')
        
        # Predefined road positions in the divider (connecting lanes)
        self.divider_roads: Set[Tuple[int, int]] = set()
        for row in range(GRID_ROWS):
            if row % 2 == 1:  # Every other row has a connecting road
                self.divider_roads.add((row, GRID_COLS))
    
    def _create_empty_grid(self, owner: str) -> List[List[Building]]:
        """Create an empty grid for a player."""
        return [
            [Building(BuildingType.EMPTY, owner) for _ in range(GRID_COLS)]
            for _ in range(GRID_ROWS)
        ]
    
    def get_grid(self, owner: str) -> List[List[Building]]:
        """Get the grid for a specific player."""
        return self.human_grid if owner == 'human' else self.ai_grid
    
    def get_cell(self, row: int, col: int, owner: str) -> Optional[Building]:
        """Get the building at a specific position."""
        grid = self.get_grid(owner)
        if 0 <= row < GRID_ROWS and 0 <= col < GRID_COLS:
            return grid[row][col]
        return None
    
    def set_cell(self, row: int, col: int, owner: str, building: Building) -> bool:
        """Set a building at a specific position."""
        grid = self.get_grid(owner)
        if 0 <= row < GRID_ROWS and 0 <= col < GRID_COLS:
            grid[row][col] = building
            return True
        return False
    
    def can_build(self, row: int, col: int, owner: str, 
                  building_type: BuildingType) -> bool:
        """Check if a building can be placed at the given position."""
        # Check bounds
        if not (0 <= row < GRID_ROWS and 0 <= col < GRID_COLS):
            return False
        
        building = self.get_cell(row, col, owner)
        if not building:
            return False
        
        # Must be empty or replacing a road with a building
        if building_type == BuildingType.ROAD:
            return building.building_type == BuildingType.EMPTY
        else:
            # Buildings can replace empty spaces or roads
            return building.building_type in [BuildingType.EMPTY, BuildingType.ROAD]
    
    def can_destroy(self, row: int, col: int, owner: str) -> bool:
        """Check if an opponent's building can be destroyed."""
        # Can only destroy on opponent's grid
        opponent = 'ai' if owner == 'human' else 'human'
        building = self.get_cell(row, col, opponent)
        
        if not building:
            return False
        
        # Cannot destroy empty tiles or roads
        return building.is_destructible()
    
    def build(self, row: int, col: int, owner: str, 
              building_type: BuildingType) -> Optional[Move]:
        """Build a structure at the specified position."""
        if not self.can_build(row, col, owner, building_type):
            return None
        
        grid = self.get_grid(owner)
        previous = grid[row][col].copy()
        
        # Create new building
        new_building = Building(building_type, owner)
        grid[row][col] = new_building
        
        # Update connections
        self._update_connections(owner)
        
        return Move(
            action='build',
            building_type=building_type,
            position=(row, col),
            owner=owner,
            cost=BUILDINGS[building_type.name.lower()]['cost'],
            previous_building=previous
        )
    
    def destroy(self, row: int, col: int, owner: str) -> Optional[Move]:
        """Destroy an opponent's building."""
        if not self.can_destroy(row, col, owner):
            return None
        
        opponent = 'ai' if owner == 'human' else 'human'
        grid = self.get_grid(opponent)
        
        previous = grid[row][col].copy()
        
        # Replace with empty
        grid[row][col] = Building(BuildingType.EMPTY, opponent)
        
        # Update connections for opponent
        self._update_connections(opponent)
        
        return Move(
            action='destroy',
            building_type=None,
            position=(row, col),
            owner=owner,
            cost=15,  # Destruction cost
            previous_building=previous
        )
    
    def undo_move(self, move: Move) -> bool:
        """Undo a previously made move."""
        if move.action == 'build':
            # Restore previous building (could be empty or road)
            grid = self.get_grid(move.owner)
            if move.previous_building:
                grid[move.position[0]][move.position[1]] = move.previous_building
            else:
                grid[move.position[0]][move.position[1]] = Building(
                    BuildingType.EMPTY, move.owner
                )
            self._update_connections(move.owner)
            return True
            
        elif move.action == 'destroy':
            # Restore opponent's building
            opponent = 'ai' if move.owner == 'human' else 'human'
            grid = self.get_grid(opponent)
            if move.previous_building:
                grid[move.position[0]][move.position[1]] = move.previous_building
            self._update_connections(opponent)
            return True
        
        return False
    
    def _get_neighbors(self, row: int, col: int) -> List[Tuple[int, int]]:
        """Get valid neighboring cell coordinates."""
        neighbors = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                neighbors.append((nr, nc))
        return neighbors
    
    def _update_connections(self, owner: str):
        """Update connection status for all buildings of a player."""
        grid = self.get_grid(owner)
        
        # Reset all connections
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                grid[row][col].connected = False
                grid[row][col].connection_count = 0
        
        # Find all road networks using BFS
        visited = [[False] * GRID_COLS for _ in range(GRID_ROWS)]
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                building = grid[row][col]
                if (building.building_type == BuildingType.ROAD and 
                    not visited[row][col]):
                    # Found a new road network
                    self._propagate_connections(grid, row, col, visited)
    
    def _propagate_connections(self, grid: List[List[Building]], 
                              start_row: int, start_col: int,
                              visited: List[List[bool]]):
        """Propagate connections through a road network using BFS."""
        queue = deque([(start_row, start_col)])
        network_buildings: Set[Tuple[int, int]] = set()
        road_cells: Set[Tuple[int, int]] = set()
        
        while queue:
            row, col = queue.popleft()
            
            if visited[row][col]:
                continue
            visited[row][col] = True
            
            building = grid[row][col]
            if building.building_type == BuildingType.ROAD:
                road_cells.add((row, col))
                
                # Check neighbors for more roads or buildings
                for nr, nc in self._get_neighbors(row, col):
                    neighbor = grid[nr][nc]
                    
                    if neighbor.building_type == BuildingType.ROAD:
                        if not visited[nr][nc]:
                            queue.append((nr, nc))
                    elif neighbor.building_type != BuildingType.EMPTY:
                        # Building connected to this road network
                        network_buildings.add((nr, nc))
                        neighbor.connected = True
                        neighbor.connection_count += 1
        
        # Limit connection count to max
        for row, col in network_buildings:
            building = grid[row][col]
            building.connection_count = min(building.connection_count, MAX_CONNECTIONS)
    
    def get_all_valid_build_positions(self, owner: str, 
                                      building_type: BuildingType) -> List[Tuple[int, int]]:
        """Get all valid positions for building."""
        valid = []
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                if self.can_build(row, col, owner, building_type):
                    valid.append((row, col))
        return valid
    
    def get_all_valid_destroy_positions(self, owner: str) -> List[Tuple[int, int]]:
        """Get all valid positions for destroying opponent buildings."""
        valid = []
        opponent = 'ai' if owner == 'human' else 'human'
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                building = self.get_cell(row, col, opponent)
                if building and building.is_destructible():
                    valid.append((row, col))
        return valid
    
    def get_building_count(self, owner: str, building_type: BuildingType = None) -> int:
        """Count buildings of a specific type (or all if None)."""
        grid = self.get_grid(owner)
        count = 0
        for row in grid:
            for building in row:
                if building_type is None:
                    if building.building_type != BuildingType.EMPTY:
                        count += 1
                elif building.building_type == building_type:
                    count += 1
        return count
    
    def get_connected_buildings(self, owner: str) -> List[Building]:
        """Get all connected buildings for a player."""
        grid = self.get_grid(owner)
        connected = []
        for row in grid:
            for building in row:
                if building.connected and building.building_type != BuildingType.ROAD:
                    connected.append(building)
        return connected
    
    def calculate_path_efficiency(self, owner: str) -> float:
        """Calculate the efficiency of road networks (0-1 scale)."""
        grid = self.get_grid(owner)
        
        total_buildings = 0
        connected_buildings = 0
        total_roads = 0
        
        for row in grid:
            for building in row:
                if building.building_type not in [BuildingType.EMPTY, BuildingType.ROAD]:
                    total_buildings += 1
                    if building.connected:
                        connected_buildings += 1
                elif building.building_type == BuildingType.ROAD:
                    total_roads += 1
        
        if total_buildings == 0:
            return 1.0  # No buildings = perfect efficiency
        
        connection_ratio = connected_buildings / total_buildings
        
        # Penalize excess roads
        road_penalty = min(total_roads / max(total_buildings, 1) * 0.2, 0.3)
        
        return max(0, connection_ratio - road_penalty)
    
    def get_adjacent_buildings(self, row: int, col: int, owner: str) -> List[Building]:
        """Get all adjacent buildings (orthogonal) to a position."""
        adjacent = []
        positions = [(row-1, col), (row+1, col), (row, col-1), (row, col+1)]
        
        for nr, nc in positions:
            if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                building = self.get_cell(nr, nc, owner)
                if building and building.building_type != BuildingType.EMPTY:
                    adjacent.append(building)
        
        return adjacent
    
    def count_adjacent_buildings_of_type(self, row: int, col: int, owner: str, 
                                        building_type: BuildingType) -> int:
        """Count adjacent buildings of a specific type."""
        count = 0
        positions = [(row-1, col), (row+1, col), (row, col-1), (row, col+1)]
        
        for nr, nc in positions:
            if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                building = self.get_cell(nr, nc, owner)
                if building and building.building_type == building_type:
                    count += 1
        
        return count
    
    def is_road_connected_to_divider(self, row: int, col: int, owner: str) -> bool:
        """Check if a road tile is connected to the main divider road."""
        if owner == 'human' and col == GRID_COLS - 1:
            return True
        elif owner == 'ai' and col == 0:
            return True
        return False
    
    def find_connected_road_network(self, row: int, col: int, owner: str) -> Set[Tuple[int, int]]:
        """Find all roads connected to the given position using BFS."""
        if self.get_cell(row, col, owner).building_type != BuildingType.ROAD:
            return set()
        
        visited = set()
        queue = deque([(row, col)])
        network = set()
        
        while queue:
            r, c = queue.popleft()
            if (r, c) in visited:
                continue
            visited.add((r, c))
            
            building = self.get_cell(r, c, owner)
            if building.building_type == BuildingType.ROAD:
                network.add((r, c))
                
                # Check adjacent positions
                for nr, nc in [(r-1, c), (r+1, c), (r, c-1), (r, c+1)]:
                    if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
                        if (nr, nc) not in visited:
                            neighbor = self.get_cell(nr, nc, owner)
                            if neighbor and neighbor.building_type == BuildingType.ROAD:
                                queue.append((nr, nc))
        
        return network
    
    def is_road_network_connected_to_divider(self, network: Set[Tuple[int, int]], owner: str) -> bool:
        """Check if a road network is connected to the main divider."""
        for r, c in network:
            if self.is_road_connected_to_divider(r, c, owner):
                return True
        return False
    
    def get_residential_scoring_opportunities(self, owner: str) -> Dict[str, List[Tuple[int, int]]]:
        """Get positions where residential buildings would score well."""
        opportunities = {'adjacent_to_park': [], 'default': []}
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                if self.get_cell(row, col, owner).building_type == BuildingType.EMPTY:
                    park_adjacent = self.count_adjacent_buildings_of_type(
                        row, col, owner, BuildingType.PARK
                    )
                    
                    if park_adjacent > 0:
                        opportunities['adjacent_to_park'].append((row, col))
                    else:
                        opportunities['default'].append((row, col))
        
        return opportunities
    
    def get_commercial_scoring_opportunities(self, owner: str) -> Dict[str, List[Tuple[int, int]]]:
        """Get positions where commercial buildings would score well."""
        opportunities = {'adjacent_to_street': [], 'default': []}
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                if self.get_cell(row, col, owner).building_type == BuildingType.EMPTY:
                    street_adjacent = self.count_adjacent_buildings_of_type(
                        row, col, owner, BuildingType.ROAD
                    )
                    
                    if street_adjacent > 0:
                        opportunities['adjacent_to_street'].append((row, col))
                    else:
                        opportunities['default'].append((row, col))
        
        return opportunities
    
    def get_unconnected_road_positions(self, owner: str) -> List[Tuple[int, int]]:
        """Get positions of roads that are not connected to the divider."""
        unconnected = []
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                building = self.get_cell(row, col, owner)
                if building.building_type == BuildingType.ROAD:
                    network = self.find_connected_road_network(row, col, owner)
                    if not self.is_road_network_connected_to_divider(network, owner):
                        unconnected.append((row, col))
        
        return unconnected
    
    def get_grid_state(self, owner: str) -> List[List[Dict]]:
        """Get a serializable representation of the grid state."""
        grid = self.get_grid(owner)
        state = []
        for row in grid:
            row_state = []
            for building in row:
                row_state.append({
                    'type': building.building_type.name,
                    'owner': building.owner,
                    'connected': building.connected,
                    'connection_count': building.connection_count,
                })
            state.append(row_state)
        return state
    
    def copy(self) -> 'GameBoard':
        """Create a deep copy of the board."""
        new_board = GameBoard()
        new_board.human_grid = [
            [building.copy() for building in row]
            for row in self.human_grid
        ]
        new_board.ai_grid = [
            [building.copy() for building in row]
            for row in self.ai_grid
        ]
        new_board.divider_roads = self.divider_roads.copy()
        return new_board
    
    def reset(self):
        """Reset the board to initial empty state."""
        self.human_grid = self._create_empty_grid('human')
        self.ai_grid = self._create_empty_grid('ai')
        self.divider_roads = set()
        for row in range(GRID_ROWS):
            if row % 2 == 1:
                self.divider_roads.add((row, GRID_COLS))


# Import at end to avoid circular dependency
from game.constants import BUILDINGS
