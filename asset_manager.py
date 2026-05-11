"""
City Tactics - Asset Manager System
Handles loading and management of visual assets with graceful fallbacks.
"""
import pygame
import os
import math
from typing import Dict, Optional, Tuple

from game.constants import GRID_COLS, GRID_ROWS, CELL_SIZE


class AssetManager:
    """Manages all visual assets for the game."""
    
    def __init__(self):
        self.assets_loaded = False
        self.building_icons: Dict[str, pygame.Surface] = {}
        self.ui_icons: Dict[str, pygame.Surface] = {}
        self.placeholder_color = (150, 150, 150)
        
        # Asset paths
        self.asset_path = os.path.join(os.path.dirname(__file__), '..', 'assets')
        self.buildings_path = os.path.join(self.asset_path, 'buildings')
        self.ui_path = os.path.join(self.asset_path, 'ui')
        
        # Ensure asset directories exist
        os.makedirs(self.buildings_path, exist_ok=True)
        os.makedirs(self.ui_path, exist_ok=True)
    
    def load_assets(self):
        """Load all game assets with fallbacks."""
        try:
            self._load_building_assets()
            self._load_ui_assets()
            self.assets_loaded = True
        except Exception as e:
            print(f"Warning: Failed to load assets: {e}")
            self._create_placeholder_assets()
    
    def _load_building_assets(self):
        """Load building icon assets."""
        building_types = [
            'road', 'house', 'factory', 'office', 
            'utility', 'park', 'commercial'
        ]
        
        for building_type in building_types:
            # Try to load actual image
            image_path = os.path.join(self.buildings_path, f"{building_type}.png")
            
            if os.path.exists(image_path):
                try:
                    image = pygame.image.load(image_path)
                    image = pygame.transform.scale(image, (CELL_SIZE - 4, CELL_SIZE - 4))
                    self.building_icons[building_type] = image.convert_alpha()
                    continue
                except pygame.error as e:
                    print(f"Warning: Failed to load {image_path}: {e}")
            
            # Create procedural icon as fallback
            self.building_icons[building_type] = self._create_building_icon(building_type)
    
    def _load_ui_assets(self):
        """Load UI icon assets."""
        ui_elements = ['button_build', 'button_destroy', 'button_undo', 
                      'button_pass', 'icon_points', 'icon_turns']
        
        for element in ui_elements:
            # Try to load actual image
            image_path = os.path.join(self.ui_path, f"{element}.png")
            
            if os.path.exists(image_path):
                try:
                    image = pygame.image.load(image_path)
                    self.ui_icons[element] = image.convert_alpha()
                    continue
                except pygame.error as e:
                    print(f"Warning: Failed to load {image_path}: {e}")
            
            # Create procedural icon as fallback
            self.ui_icons[element] = self._create_ui_icon(element)
    
    def _create_building_icon(self, building_type: str) -> pygame.Surface:
        """Create procedural building icon."""
        surface = pygame.Surface((CELL_SIZE - 4, CELL_SIZE - 4), pygame.SRCALPHA)
        surface.fill((0, 0, 0, 0))  # Transparent background
        
        # Define building colors
        colors = {
            'road': (120, 120, 130),
            'house': (240, 180, 100),
            'factory': (200, 120, 80),
            'office': (100, 150, 200),
            'utility': (100, 180, 100),
            'park': (80, 200, 80),
            'commercial': (200, 100, 200),
        }
        
        color = colors.get(building_type, self.placeholder_color)
        
        # Draw different shapes based on building type
        margin = 4
        size = CELL_SIZE - 8
        
        if building_type == 'road':
            # Road - simple rectangle
            pygame.draw.rect(surface, color, (margin, margin, size, size))
            pygame.draw.rect(surface, (100, 100, 110), 
                           (margin, margin, size, size), 2)
        
        elif building_type == 'house':
            # House - rectangle with triangular roof
            pygame.draw.rect(surface, color, (margin, margin + 10, size, size - 10))
            # Roof
            roof_points = [
                (margin + 5, margin + 10),
                (margin + size // 2, margin),
                (margin + size - 5, margin + 10)
            ]
            pygame.draw.polygon(surface, (180, 80, 60), roof_points)
            # Door
            pygame.draw.rect(surface, (80, 50, 40),
                           (margin + size // 2 - 4, margin + size - 15, 8, 10))
        
        elif building_type == 'factory':
            # Factory - rectangle with chimney
            pygame.draw.rect(surface, color, (margin + 5, margin + 8, size - 10, size - 12))
            # Chimney
            pygame.draw.rect(surface, (60, 60, 60),
                           (margin + size - 12, margin, 8, 12))
            # Windows
            pygame.draw.rect(surface, (100, 150, 200),
                           (margin + 10, margin + 15, 8, 8))
            pygame.draw.rect(surface, (100, 150, 200),
                           (margin + 25, margin + 15, 8, 8))
        
        elif building_type == 'office':
            # Office - modern building
            pygame.draw.rect(surface, color, (margin + 3, margin + 5, size - 6, size - 8))
            # Glass lines
            for i in range(2):
                y_pos = margin + 10 + i * 8
                pygame.draw.line(surface, (80, 120, 160),
                               (margin + 5, y_pos), 
                               (margin + size - 5, y_pos), 2)
        
        elif building_type == 'utility':
            # Utility - hexagon
            center_x = margin + size // 2
            center_y = margin + size // 2
            hex_size = size // 2 - 4
            points = []
            for i in range(6):
                angle = 3.14159 / 3 * i - 3.14159 / 2
                x = center_x + hex_size * math.cos(angle)
                y = center_y + hex_size * math.sin(angle)
                points.append((x, y))
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, (60, 140, 60), points, 2)
        
        elif building_type == 'park':
            # Park - green with trees
            pygame.draw.rect(surface, color, (margin + 5, margin + 8, size - 10, size - 12))
            # Trees
            tree_positions = [
                (margin + 10, margin + 12),
                (margin + 20, margin + 10),
                (margin + 30, margin + 14)
            ]
            for tx, ty in tree_positions:
                pygame.draw.circle(surface, (40, 120, 40), (tx, ty), 3)
                pygame.draw.circle(surface, (60, 160, 60), (tx, ty - 2), 2)
        
        elif building_type == 'commercial':
            # Commercial - shop with awning
            pygame.draw.rect(surface, color, (margin + 5, margin + 10, size - 10, size - 15))
            # Awning
            awning_points = [
                (margin + 2, margin + 10),
                (margin + size - 2, margin + 10),
                (margin + size - 5, margin + 5),
                (margin + 5, margin + 5)
            ]
            pygame.draw.polygon(surface, (160, 80, 160), awning_points)
            # Windows
            pygame.draw.rect(surface, (200, 220, 200),
                           (margin + 8, margin + 15, 6, 8))
            pygame.draw.rect(surface, (200, 220, 200),
                           (margin + 20, margin + 15, 6, 8))
        
        return surface
    
    def _create_ui_icon(self, element: str) -> pygame.Surface:
        """Create procedural UI icon."""
        size = 32
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        surface.fill((0, 0, 0, 0))
        
        if 'button' in element:
            # Button icons - colored circles
            colors = {
                'build': (80, 160, 80),
                'destroy': (180, 60, 60),
                'undo': (160, 140, 80),
                'pass': (120, 120, 120)
            }
            
            action = element.replace('button_', '')
            color = colors.get(action, (100, 100, 100))
            
            pygame.draw.circle(surface, color, (size // 2, size // 2), size // 2 - 2)
            pygame.draw.circle(surface, (255, 255, 255), (size // 2, size // 2), size // 2 - 2, 2)
            
            # Add symbol
            font = pygame.font.Font(None, 16)
            symbols = {'build': 'B', 'destroy': 'D', 'undo': 'U', 'pass': 'P'}
            symbol = symbols.get(action, '?')
            text_surf = font.render(symbol, True, (255, 255, 255))
            text_rect = text_surf.get_rect(center=(size // 2, size // 2))
            surface.blit(text_surf, text_rect)
        
        elif 'icon' in element:
            # Status icons - colored squares
            colors = {
                'points': (255, 215, 0),
                'turns': (100, 200, 255)
            }
            
            icon_type = element.replace('icon_', '')
            color = colors.get(icon_type, (150, 150, 150))
            
            pygame.draw.rect(surface, color, (4, 4, size - 8, size - 8))
            pygame.draw.rect(surface, (255, 255, 255), (4, 4, size - 8, size - 8), 2)
        
        return surface
    
    def _create_placeholder_assets(self):
        """Create placeholder assets if loading fails."""
        print("Creating placeholder assets...")
        for building_type in ['road', 'house', 'factory', 'office', 'utility', 'park', 'commercial']:
            self.building_icons[building_type] = self._create_building_icon(building_type)
        
        for ui_element in ['button_build', 'button_destroy', 'button_undo', 'button_pass', 'icon_points', 'icon_turns']:
            self.ui_icons[ui_element] = self._create_ui_icon(ui_element)
    
    def get_building_icon(self, building_type: str) -> pygame.Surface:
        """Get building icon asset."""
        return self.building_icons.get(building_type, self._create_building_icon('house'))
    
    def get_ui_icon(self, element: str) -> pygame.Surface:
        """Get UI icon asset."""
        return self.ui_icons.get(element, self._create_ui_icon('button_build'))
    
    def is_loaded(self) -> bool:
        """Check if assets are loaded."""
        return self.assets_loaded
