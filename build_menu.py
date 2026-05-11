"""
City Tactics - Build Menu System
Floating build menu with visual structure options and placement preview.
"""
import pygame
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass

from game.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, PANEL_BG, PANEL_BORDER,
    TEXT_WHITE, TEXT_BLACK, BUTTON_BUILD, BUTTON_BUILD_HOVER,
    BUILDINGS, GRID_COLS, GRID_ROWS, CELL_SIZE
)
from game.player import BuildingType
from ui.components import Button


@dataclass
class BuildOption:
    """Represents a buildable structure option."""
    name: str
    building_type: BuildingType
    dimensions: Tuple[int, int]  # (width, height) in grid cells
    color: Tuple[int, int, int]
    icon_color: Tuple[int, int, int]
    description: str


class BuildMenu:
    """Floating build menu with visual structure options."""
    
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.visible = False
        self.position = (0, 0)
        self.selected_option: Optional[BuildOption] = None
        self.preview_position: Optional[Tuple[int, int]] = None
        self.preview_valid = False
        
        # Build options with dimensions
        self.build_options = [
            BuildOption(
                "Shop", BuildingType.COMMERCIAL, (1, 1),
                (200, 100, 200), (200, 100, 200),
                "Small commercial building"
            ),
            BuildOption(
                "House", BuildingType.HOUSE, (2, 2),
                (240, 180, 100), (240, 180, 100),
                "Residential building"
            ),
            BuildOption(
                "Park", BuildingType.PARK, (3, 2),
                (80, 200, 80), (80, 200, 80),
                "Recreational green space"
            ),
            BuildOption(
                "Street Block", BuildingType.ROAD, (1, 1),
                (120, 120, 130), (120, 120, 130),
                "Road connection"
            ),
        ]
        
        # UI elements
        self.menu_width = 400
        self.menu_height = 300
        self.option_height = 60
        self.buttons: List[Button] = []
        
        self._create_buttons()
    
    def _create_buttons(self):
        """Create buttons for build options."""
        self.buttons = []
        start_y = 80
        
        for i, option in enumerate(self.build_options):
            button_rect = pygame.Rect(
                self.position[0] + 20,
                self.position[1] + start_y + i * (self.option_height + 10),
                self.menu_width - 40,
                self.option_height
            )
            
            button = Button(
                button_rect,
                lambda opt=option: self._select_option(opt),
                option.name,
                BUTTON_BUILD,
                BUTTON_BUILD_HOVER
            )
            self.buttons.append(button)
    
    def _select_option(self, option: BuildOption):
        """Select a build option."""
        self.selected_option = option
        self.visible = False
    
    def show(self, position: Tuple[int, int]):
        """Show the build menu at specified position."""
        self.position = position
        self.visible = True
        self.selected_option = None
        self._create_buttons()
    
    def hide(self):
        """Hide the build menu."""
        self.visible = False
        self.selected_option = None
        self.preview_position = None
    
    def update_preview(self, grid_pos: Tuple[int, int], owner: str, board) -> bool:
        """Update placement preview position and validity."""
        if not self.selected_option:
            self.preview_position = None
            self.preview_valid = False
            return False
        
        self.preview_position = grid_pos
        self.preview_valid = self._is_placement_valid(grid_pos, owner, board)
        return self.preview_valid
    
    def _is_placement_valid(self, grid_pos: Tuple[int, int], owner: str, board) -> bool:
        """Check if placement is valid."""
        if not self.selected_option:
            return False
        
        row, col = grid_pos
        width, height = self.selected_option.dimensions
        
        # Check bounds
        if (row < 0 or col < 0 or 
            row + height > GRID_ROWS or col + width > GRID_COLS):
            return False
        
        # Check for overlaps
        for r in range(row, row + height):
            for c in range(col, col + width):
                building = board.get_cell(r, c, owner)
                if building and building.building_type != BuildingType.EMPTY:
                    return False
        
        return True
    
    def handle_click(self, pos: Tuple[int, int]) -> Optional[BuildOption]:
        """Handle mouse click on menu."""
        if not self.visible:
            return None
        
        for button in self.buttons:
            if button.is_clicked(pos):
                button.on_click()
                return self.selected_option
        
        # Check if clicked outside menu (close)
        menu_rect = pygame.Rect(
            self.position[0], self.position[1],
            self.menu_width, self.menu_height
        )
        if not menu_rect.collidepoint(pos):
            self.hide()
        
        return None
    
    def draw(self, screen: pygame.Surface):
        """Draw the build menu."""
        if not self.visible:
            return
        
        # Menu background
        menu_rect = pygame.Rect(
            self.position[0], self.position[1],
            self.menu_width, self.menu_height
        )
        
        # Draw shadow
        shadow_rect = menu_rect.copy()
        shadow_rect.x += 5
        shadow_rect.y += 5
        pygame.draw.rect(screen, (50, 50, 50), shadow_rect, border_radius=10)
        
        # Draw background
        pygame.draw.rect(screen, PANEL_BG, menu_rect, border_radius=10)
        pygame.draw.rect(screen, PANEL_BORDER, menu_rect, 3, border_radius=10)
        
        # Title
        font_large = pygame.font.Font(None, 28)
        title_surf = font_large.render("BUILD STRUCTURES", True, TEXT_WHITE)
        title_rect = title_surf.get_rect(
            centerx=self.position[0] + self.menu_width // 2,
            y=self.position[1] + 25
        )
        screen.blit(title_surf, title_rect)
        
        # Draw buttons
        for button in self.buttons:
            button.draw(screen)
        
        # Draw option details
        if self.selected_option:
            self._draw_option_details(screen)
    
    def _draw_option_details(self, screen: pygame.Surface):
        """Draw details for selected option."""
        if not self.selected_option:
            return
        
        # Details panel
        details_y = self.position[1] + self.menu_height + 10
        details_rect = pygame.Rect(
            self.position[0], details_y,
            self.menu_width, 80
        )
        
        pygame.draw.rect(screen, PANEL_BG, details_rect, border_radius=5)
        pygame.draw.rect(screen, PANEL_BORDER, details_rect, 2, border_radius=5)
        
        font_small = pygame.font.Font(None, 20)
        
        # Name and dimensions
        dim_text = f"Size: {self.selected_option.dimensions[0]}x{self.selected_option.dimensions[1]}"
        name_surf = font_small.render(self.selected_option.name, True, TEXT_WHITE)
        dim_surf = font_small.render(dim_text, True, TEXT_WHITE)
        desc_surf = font_small.render(self.selected_option.description, True, TEXT_WHITE)
        
        screen.blit(name_surf, (self.position[0] + 10, details_y + 10))
        screen.blit(dim_surf, (self.position[0] + 10, details_y + 35))
        screen.blit(desc_surf, (self.position[0] + 10, details_y + 60))
    
    def draw_placement_preview(self, screen: pygame.Surface, board_offset: Tuple[int, int]):
        """Draw placement preview on grid."""
        if not self.selected_option or not self.preview_position:
            return
        
        row, col = self.preview_position
        width, height = self.selected_option.dimensions
        
        # Calculate pixel position
        x = board_offset[0] + col * CELL_SIZE
        y = board_offset[1] + row * CELL_SIZE
        preview_width = width * CELL_SIZE
        preview_height = height * CELL_SIZE
        
        # Preview color based on validity
        if self.preview_valid:
            preview_color = (*self.selected_option.color, 128)  # Semi-transparent green
            border_color = (100, 255, 100)
        else:
            preview_color = (*self.selected_option.color, 64)   # Semi-transparent red
            border_color = (255, 100, 100)
        
        # Draw preview rectangle
        preview_surf = pygame.Surface((preview_width, preview_height))
        preview_surf.set_alpha(128)
        preview_surf.fill(self.selected_option.color)
        
        screen.blit(preview_surf, (x, y))
        pygame.draw.rect(screen, border_color, 
                       (x, y, preview_width, preview_height), 3)
        
        # Draw grid pattern for multi-tile structures
        if width > 1 or height > 1:
            for r in range(height):
                for c in range(width):
                    cell_x = x + c * CELL_SIZE
                    cell_y = y + r * CELL_SIZE
                    pygame.draw.rect(screen, border_color,
                                   (cell_x, cell_y, CELL_SIZE, CELL_SIZE), 1)
