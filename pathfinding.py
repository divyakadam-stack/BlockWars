"""
City Tactics - A* Pathfinding Algorithm
Optimized pathfinding for road placement and connection optimization.
"""
import heapq
from typing import List, Tuple, Optional, Set, Dict
from dataclasses import dataclass, field

from game.constants import GRID_ROWS, GRID_COLS
from game.player import BuildingType


@dataclass(order=True)
class Node:
    """A node in the A* search graph."""
    f_score: float
    position: Tuple[int, int] = field(compare=False)
    g_score: float = field(compare=False, default=0)
    parent: Optional['Node'] = field(compare=False, default=None)
    
    def __hash__(self):
        return hash(self.position)
    
    def __eq__(self, other):
        if isinstance(other, Node):
            return self.position == other.position
        return False


class Pathfinder:
    """A* pathfinding implementation for optimal road placement."""
    
    def __init__(self, grid_data: List[List[Tuple[BuildingType, str]]]):
        """
        Initialize pathfinder with grid data.
        
        Args:
            grid_data: 2D list of (building_type, owner) tuples
        """
        self.grid = grid_data
        self.rows = len(grid_data)
        self.cols = len(grid_data[0]) if grid_data else 0
    
    def heuristic(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> float:
        """
        Calculate Manhattan distance heuristic.
        
        Args:
            pos1: Starting position (row, col)
            pos2: Goal position (row, col)
            
        Returns:
            Manhattan distance
        """
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
    
    def get_neighbors(self, pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """
        Get valid neighboring positions.
        
        Args:
            pos: Current position (row, col)
            
        Returns:
            List of valid neighbor positions
        """
        row, col = pos
        neighbors = []
        
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                neighbors.append((nr, nc))
        
        return neighbors
    
    def get_move_cost(self, pos: Tuple[int, int], 
                      target_owner: str,
                      allow_building_through_empty: bool = True) -> float:
        """
        Calculate the cost to move to a position.
        
        Args:
            pos: Position to evaluate
            target_owner: The owner of the path we're building for
            allow_building_through_empty: Whether we can plan through empty cells
            
        Returns:
            Cost value (lower is better)
        """
        if not (0 <= pos[0] < self.rows and 0 <= pos[1] < self.cols):
            return float('inf')
        
        building_type, owner = self.grid[pos[0]][pos[1]]
        
        # Already a road - best case, no cost
        if building_type == BuildingType.ROAD and owner == target_owner:
            return 0.5
        
        # Empty space - can build road here (cost = road cost)
        if building_type == BuildingType.EMPTY and allow_building_through_empty:
            return 5.0  # Cost to build a road
        
        # Has a building - cannot build through
        if building_type not in [BuildingType.EMPTY, BuildingType.ROAD]:
            return float('inf')
        
        # Opponent's road or empty - cannot use
        if owner != target_owner:
            return float('inf')
        
        return 5.0
    
    def find_path(self, 
                  start: Tuple[int, int], 
                  goal: Tuple[int, int],
                  target_owner: str,
                  allow_building: bool = True) -> Optional[List[Tuple[int, int]]]:
        """
        Find optimal path using A* algorithm.
        
        Args:
            start: Starting position (row, col)
            goal: Goal position (row, col)
            target_owner: Owner of the path to build
            allow_building: Whether to include empty cells as buildable
            
        Returns:
            List of positions forming the path, or None if no path found
        """
        if start == goal:
            return [start]
        
        # Validate positions
        if not (0 <= start[0] < self.rows and 0 <= start[1] < self.cols):
            return None
        if not (0 <= goal[0] < self.rows and 0 <= goal[1] < self.cols):
            return None
        
        # Check if goal is blocked
        goal_type, goal_owner = self.grid[goal[0]][goal[1]]
        if goal_type not in [BuildingType.EMPTY, BuildingType.ROAD]:
            return None  # Can't path to a non-road/empty cell
        
        open_set: List[Node] = []
        closed_set: Set[Tuple[int, int]] = set()
        
        start_node = Node(
            f_score=self.heuristic(start, goal),
            position=start,
            g_score=0
        )
        heapq.heappush(open_set, start_node)
        
        # For faster lookup of nodes in open_set
        open_set_positions: Dict[Tuple[int, int], Node] = {start: start_node}
        
        while open_set:
            current = heapq.heappop(open_set)
            del open_set_positions[current.position]
            
            if current.position == goal:
                # Reconstruct path
                path = []
                node = current
                while node:
                    path.append(node.position)
                    node = node.parent
                return path[::-1]
            
            closed_set.add(current.position)
            
            for neighbor_pos in self.get_neighbors(current.position):
                if neighbor_pos in closed_set:
                    continue
                
                move_cost = self.get_move_cost(neighbor_pos, target_owner, allow_building)
                if move_cost == float('inf'):
                    continue
                
                tentative_g = current.g_score + move_cost
                
                neighbor_node = open_set_positions.get(neighbor_pos)
                
                if neighbor_node is None:
                    # Create new node
                    neighbor = Node(
                        f_score=tentative_g + self.heuristic(neighbor_pos, goal),
                        position=neighbor_pos,
                        g_score=tentative_g,
                        parent=current
                    )
                    heapq.heappush(open_set, neighbor)
                    open_set_positions[neighbor_pos] = neighbor
                elif tentative_g < neighbor_node.g_score:
                    # Found better path to this node
                    neighbor_node.g_score = tentative_g
                    neighbor_node.f_score = tentative_g + self.heuristic(neighbor_pos, goal)
                    neighbor_node.parent = current
                    # Re-heapify
                    heapq.heapify(open_set)
        
        return None  # No path found
    
    def find_nearest_road(self, 
                          building_pos: Tuple[int, int],
                          target_owner: str) -> Optional[Tuple[int, int]]:
        """
        Find the nearest existing road to a building using BFS.
        
        Args:
            building_pos: Position of the building (row, col)
            target_owner: Owner of the building/road
            
        Returns:
            Position of nearest road, or None if no road exists
        """
        from collections import deque
        
        visited = [[False] * self.cols for _ in range(self.rows)]
        queue = deque([building_pos])
        visited[building_pos[0]][building_pos[1]] = True
        
        while queue:
            pos = queue.popleft()
            
            # Check if this is a road
            building_type, owner = self.grid[pos[0]][pos[1]]
            if building_type == BuildingType.ROAD and owner == target_owner:
                return pos
            
            # Add neighbors
            for neighbor in self.get_neighbors(pos):
                nr, nc = neighbor
                if not visited[nr][nc]:
                    n_type, n_owner = self.grid[nr][nc]
                    # Can traverse through empty or own roads
                    if n_type == BuildingType.EMPTY or (n_type == BuildingType.ROAD and n_owner == target_owner):
                        visited[nr][nc] = True
                        queue.append(neighbor)
        
        return None
    
    def find_all_buildings(self, owner: str) -> List[Tuple[int, int, BuildingType]]:
        """
        Find all buildings owned by a player.
        
        Args:
            owner: Player owner to search for
            
        Returns:
            List of (row, col, building_type) tuples
        """
        buildings = []
        for row in range(self.rows):
            for col in range(self.cols):
                building_type, building_owner = self.grid[row][col]
                if building_owner == owner and building_type not in [BuildingType.EMPTY, BuildingType.ROAD]:
                    buildings.append((row, col, building_type))
        return buildings
    
    def calculate_connection_plan(self, owner: str) -> List[Tuple[int, int]]:
        """
        Calculate optimal road placement to connect all buildings.
        
        Args:
            owner: Player owner
            
        Returns:
            List of positions where roads should be built
        """
        buildings = self.find_all_buildings(owner)
        if len(buildings) <= 1:
            return []
        
        # Find minimum spanning tree-like connections
        roads_needed = []
        connected: Set[Tuple[int, int]] = set()
        
        # Start with first building
        if buildings:
            connected.add(buildings[0][:2])
        
        # Greedy approach: connect nearest unconnected buildings
        unconnected = set(b[:2] for b in buildings[1:])
        
        while unconnected:
            best_path = None
            best_cost = float('inf')
            best_target = None
            
            for target in unconnected:
                for source in connected:
                    path = self.find_path(source, target, owner, allow_building=True)
                    if path:
                        # Calculate cost (only cells that need new roads)
                        cost = sum(
                            1 for pos in path 
                            if self.grid[pos[0]][pos[1]][0] == BuildingType.EMPTY
                        )
                        if cost < best_cost:
                            best_cost = cost
                            best_path = path
                            best_target = target
            
            if best_path and best_target:
                # Add empty cells in path as road placements
                for pos in best_path:
                    if self.grid[pos[0]][pos[1]][0] == BuildingType.EMPTY:
                        roads_needed.append(pos)
                
                connected.add(best_target)
                unconnected.remove(best_target)
            else:
                # Cannot connect remaining buildings
                break
        
        return roads_needed
    
    def get_path_efficiency_score(self, owner: str) -> float:
        """
        Calculate efficiency score based on how well buildings are connected.
        
        Args:
            owner: Player owner
            
        Returns:
            Efficiency score (0.0 to 1.0)
        """
        buildings = self.find_all_buildings(owner)
        if not buildings:
            return 1.0
        
        connected_count = 0
        total_distance_score = 0.0
        
        for row, col, _ in buildings:
            nearest_road = self.find_nearest_road((row, col), owner)
            if nearest_road:
                connected_count += 1
                # Distance penalty (closer is better)
                distance = self.heuristic((row, col), nearest_road)
                total_distance_score += 1.0 / (1.0 + distance * 0.1)
        
        if len(buildings) == 0:
            return 1.0
        
        connection_ratio = connected_count / len(buildings)
        avg_distance_score = total_distance_score / len(buildings)
        
        return connection_ratio * 0.7 + avg_distance_score * 0.3


def create_pathfinder_from_board(board, owner: str) -> Pathfinder:
    """
    Create a Pathfinder instance from a GameBoard.
    
    Args:
        board: GameBoard instance
        owner: Player owner ('human' or 'ai')
        
    Returns:
        Pathfinder instance
    """
    grid = board.get_grid(owner)
    grid_data = []
    
    for row in grid:
        row_data = []
        for building in row:
            row_data.append((building.building_type, building.owner))
        grid_data.append(row_data)
    
    return Pathfinder(grid_data)
