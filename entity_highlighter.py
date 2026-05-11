"""
City Tactics - Entity Highlighting System
Handles highlighting of entities for undo/destroy modes with visual feedback.
"""
import pygame
from typing import List, Tuple, Optional, Set
from dataclasses import dataclass

from game.constants import (
    GRID_OFFSET_X, GRID_OFFSET_Y, CELL_SIZE,
    SCREEN_WIDTH, SCREEN_HEIGHT
)
from game.player import BuildingType


@dataclass
class HighlightedEntity:
    """Represents a highlighted entity."""
    position: Tuple[int, int]  # (row, col)
    owner: str  # 'human' or 'ai'
    building_type: BuildingType
    screen_rect: pygame.Rect


class EntityHighlighter:
    """Manages entity highlighting for various game modes."""
    
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.mode = ""  # 'undo', 'destroy', or ''
        self.highlighted_entities: List[HighlightedEntity] = []
        self.dotted_offset = 0  # For animation effect
        
        # Highlight colors
        self.undo_color = (100, 255, 100, 200)  # Green with transparency
        self.destroy_color = (255, 100, 100, 200)  # Red with transparency
        self.hover_color = (255, 255, 100, 150)  # Yellow with transparency
    
    def set_mode(self, mode: str):
        """Set highlighting mode."""
        self.mode = mode
        self.highlighted_entities = []
    
    def clear_highlights(self):
        """Clear all highlighted entities."""
        self.highlighted_entities = []
    
    def update_highlights(self, owner: str, board, mode: str):
        """Update highlighted entities based on mode and board state."""
        self.mode = mode
        self.highlighted_entities = []
        
        if mode == 'undo':
            self._highlight_undo_entities(owner, board)
        elif mode == 'destroy':
            self._highlight_destroy_entities(owner, board)
    
    def _highlight_undo_entities(self, owner: str, board):
        """Highlight player's own entities for undo."""
        grid = board.get_grid(owner)
        
        for row in range(len(grid)):
            for col in range(len(grid[row])):
                building = grid[row][col]
                if building and building.building_type != BuildingType.EMPTY:
                    screen_rect = self._get_screen_rect(row, col, owner)
                    entity = HighlightedEntity(
                        (row, col), owner, building.building_type, screen_rect
                    )
                    self.highlighted_entities.append(entity)
    
    def _highlight_destroy_entities(self, owner: str, board):
        """Highlight opponent's entities for destroy."""
        # Highlight opponent's entities
        opponent = 'ai' if owner == 'human' else 'human'
        grid = board.get_grid(opponent)
        
        for row in range(len(grid)):
            for col in range(len(grid[row])):
                building = grid[row][col]
                if building and building.is_destructible():
                    screen_rect = self._get_screen_rect(row, col, opponent)
                    entity = HighlightedEntity(
                        (row, col), opponent, building.building_type, screen_rect
                    )
                    self.highlighted_entities.append(entity)
    
    def _get_screen_rect(self, row: int, col: int, owner: str) -> pygame.Rect:
        """Get screen rectangle for a grid position."""
        if owner == 'human':
            grid_x = GRID_OFFSET_X
        else:
            # AI grid position
            grid_x = GRID_OFFSET_X + (8 * CELL_SIZE) + 40  # Divider width
        
        x = grid_x + col * CELL_SIZE
        y = GRID_OFFSET_Y + row * CELL_SIZE
        
        return pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
    
    def get_entity_at_position(self, pos: Tuple[int, int]) -> Optional[HighlightedEntity]:
        """Get highlighted entity at screen position."""
        for entity in self.highlighted_entities:
            if entity.screen_rect.collidepoint(pos):
                return entity
        return None
    
    def update(self, dt: float):
        """Update animation states."""
        # Animate dotted lines
        self.dotted_offset = (self.dotted_offset + dt * 100) % 20
    
    def draw(self, screen: pygame.Surface):
        """Draw highlighted entities with visual effects."""
        if not self.highlighted_entities:
            return
        
        # Choose highlight color based on mode
        if self.mode == 'undo':
            color = self.undo_color
        elif self.mode == 'destroy':
            color = self.destroy_color
        else:
            return
        
        for entity in self.highlighted_entities:
            self._draw_entity_highlight(screen, entity, color)
    
    def _draw_entity_highlight(self, screen: pygame.Surface, entity: HighlightedEntity, 
                           base_color: Tuple[int, int, int]):
        """Draw highlight for a single entity."""
        # Draw animated dotted outline
        outline_rect = entity.screen_rect.inflate(6, 6)
        
        # Create surface for dotted lines
        dotted_surf = pygame.Surface((outline_rect.width, outline_rect.height), pygame.SRCALPHA)
        dotted_surf.fill((0, 0, 0, 0))
        
        # Draw dotted border
        dot_size = 4
        gap_size = 6
        offset = int(self.dotted_offset) % (dot_size + gap_size)
        
        # Top edge
        for x in range(0, outline_rect.width, dot_size + gap_size):
            if x + offset < outline_rect.width:
                pygame.draw.rect(dotted_surf, base_color,
                               (x + offset, 0, dot_size, 4))
        
        # Right edge
        for y in range(0, outline_rect.height, dot_size + gap_size):
            if y + offset < outline_rect.height:
                pygame.draw.rect(dotted_surf, base_color,
                               (outline_rect.width - 4, y + offset, 4, dot_size))
        
        # Bottom edge
        for x in range(outline_rect.width - 1, -1, -(dot_size + gap_size)):
            if x - offset >= 0:
                pygame.draw.rect(dotted_surf, base_color,
                               (x - offset, outline_rect.height - 4, dot_size, 4))
        
        # Left edge
        for y in range(outline_rect.height - 1, -1, -(dot_size + gap_size)):
            if y - offset >= 0:
                pygame.draw.rect(dotted_surf, base_color,
                               (0, y - offset, 4, dot_size))
        
        # Blit dotted surface
        screen.blit(dotted_surf, outline_rect.topleft)
        
        # Draw corner indicators
        corner_size = 8
        corners = [
            (outline_rect.left, outline_rect.top),
            (outline_rect.right - corner_size, outline_rect.top),
            (outline_rect.right - corner_size, outline_rect.bottom - corner_size),
            (outline_rect.left, outline_rect.bottom - corner_size)
        ]
        
        for corner_x, corner_y in corners:
            pygame.draw.circle(screen, base_color, 
                           (corner_x + corner_size//2, corner_y + corner_size//2), 
                           corner_size//2, 2)
            pygame.draw.circle(screen, base_color, 
                           (corner_x + corner_size//2, corner_y + corner_size//2), 
                           corner_size//2 - 2, 1)
    
    def draw_hover_highlight(self, screen: pygame.Surface, entity: HighlightedEntity):
        """Draw hover highlight for specific entity."""
        # Draw bright outline for hovered entity
        hover_rect = entity.screen_rect.inflate(4, 4)
        
        # Create glow effect
        glow_surf = pygame.Surface((hover_rect.width + 10, hover_rect.height + 10), pygame.SRCALPHA)
        glow_surf.fill((0, 0, 0, 0))
        
        # Draw glow
        for i in range(3):
            alpha = 50 - i * 15
            glow_rect = pygame.Rect(i*2, i*2, 
                                 glow_rect.width - i*4, glow_rect.height - i*4)
            pygame.draw.rect(glow_surf, (*self.hover_color[:3], alpha), 
                           glow_rect, border_radius=8)
        
        screen.blit(glow_surf, (hover_rect.x - 5, hover_rect.y - 5))
        pygame.draw.rect(screen, self.hover_color, hover_rect, 3, border_radius=4)
