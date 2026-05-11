"""
City Tactics - UI Renderer
Handles all visual rendering including grid, buildings, UI components, and animations.
"""
import math
from typing import Tuple, Optional, List, Dict, Any

import pygame
from pygame import Surface, Rect
from pygame.math import Vector2

from game.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE,
    GRID_ROWS, GRID_COLS, CELL_SIZE,
    GRID_OFFSET_X, GRID_OFFSET_Y,
    HUMAN_GRID_X, AI_GRID_X,
    DIVIDER_WIDTH, DIVIDER_LANE_OFFSET,
    BG_COLOR, ROAD_COLOR, DIVIDER_COLOR, DIVIDER_LINE,
    GRID_LINE_COLOR, GRID_BG_HUMAN, GRID_BG_AI,
    GRID_HIGHLIGHT, GRID_SELECT, GRID_INVALID,
    PANEL_BG, PANEL_BORDER,
    BUTTON_BUILD, BUTTON_BUILD_HOVER,
    BUTTON_DESTROY, BUTTON_DESTROY_HOVER,
    BUTTON_UNDO, BUTTON_UNDO_HOVER,
    BUTTON_DISABLED,
    TEXT_WHITE, TEXT_BLACK, TEXT_GOLD, TEXT_SILVER,
    HOUSE_COLOR, FACTORY_COLOR, OFFICE_COLOR, UTILITY_COLOR,
    ROAD_TILE_COLOR,
    BUTTON_WIDTH, BUTTON_HEIGHT, BUTTON_SPACING,
    HUD_HEIGHT, SELECTOR_WIDTH, SELECTOR_BUTTON_SIZE,
    BUILDINGS, ACTION_COSTS
)
from game.player import BuildingType
from game.engine import GameEngine, GamePhase, ActionMode
from ui.build_menu import BuildMenu
from ui.confirmation_dialog import ConfirmationDialog, UndoDialog, DestroyDialog
from ui.turn_timer import TurnTimer
from ui.entity_highlighter import EntityHighlighter
from ui.asset_manager import AssetManager


class UIRenderer:
    """Main UI renderer for the game."""
    
    def __init__(self, engine: GameEngine):
        self.engine = engine
        
        # Initialize display
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        
        # Initialize new UI systems
        self.asset_manager = AssetManager()
        self.asset_manager.load_assets()
        
        self.build_menu = BuildMenu(self.screen)
        self.confirmation_dialog = ConfirmationDialog(self.screen)
        self.undo_dialog = UndoDialog(self.screen)
        self.destroy_dialog = DestroyDialog(self.screen)
        self.turn_timer = TurnTimer(self.screen)
        self.entity_highlighter = EntityHighlighter(self.screen)
        
        # UI state
        self.showing_build_menu = False
        self.showing_dialog = False
        self.current_dialog = None
        
        # UI State
        self.hovered_button: Optional[str] = None
        self.hovered_cell: Optional[Tuple[int, int, str]] = None
        
        # Button definitions
        self.buttons = self._create_buttons()
        
        # Building selector buttons
        self.building_buttons = self._create_building_buttons()
        
        # Particles
        self.particles: List[Dict] = []
    
    def _create_buttons(self) -> Dict[str, Rect]:
        """Create action button rectangles."""
        buttons = {}
        
        # Bottom panel buttons
        panel_y = SCREEN_HEIGHT - 100
        start_x = (SCREEN_WIDTH - (4 * BUTTON_WIDTH + 3 * BUTTON_SPACING)) // 2
        
        buttons['build'] = Rect(start_x, panel_y, BUTTON_WIDTH, BUTTON_HEIGHT)
        buttons['destroy'] = Rect(start_x + BUTTON_WIDTH + BUTTON_SPACING, panel_y, 
                                   BUTTON_WIDTH, BUTTON_HEIGHT)
        buttons['undo'] = Rect(start_x + 2 * (BUTTON_WIDTH + BUTTON_SPACING), panel_y,
                               BUTTON_WIDTH, BUTTON_HEIGHT)
        buttons['pass'] = Rect(start_x + 3 * (BUTTON_WIDTH + BUTTON_SPACING), panel_y,
                               BUTTON_WIDTH, BUTTON_HEIGHT)
        
        # Menu buttons
        buttons['restart'] = Rect(SCREEN_WIDTH - 150, 20, 120, 40)
        buttons['difficulty'] = Rect(SCREEN_WIDTH - 150, 70, 120, 40)
        
        return buttons
    
    def _create_building_buttons(self) -> List[Tuple[BuildingType, Rect, str]]:
        """Create building selector buttons."""
        buttons = []
        building_types = [
            (BuildingType.ROAD, "Road", ROAD_TILE_COLOR),
            (BuildingType.HOUSE, "House", HOUSE_COLOR),
            (BuildingType.FACTORY, "Factory", FACTORY_COLOR),
            (BuildingType.OFFICE, "Office", OFFICE_COLOR),
            (BuildingType.UTILITY, "Utility", UTILITY_COLOR),
            (BuildingType.PARK, "Park", (80, 200, 80)),
            (BuildingType.COMMERCIAL, "Commercial", (200, 100, 200)),
        ]
        
        start_x = (SCREEN_WIDTH - len(building_types) * (SELECTOR_BUTTON_SIZE + 10)) // 2
        y = SCREEN_HEIGHT - 180
        
        for i, (btype, name, color) in enumerate(building_types):
            rect = Rect(start_x + i * (SELECTOR_BUTTON_SIZE + 10), y, 
                       SELECTOR_BUTTON_SIZE, SELECTOR_BUTTON_SIZE)
            buttons.append((btype, rect, name))
        
        return buttons
    
    def render(self):
        """Main render method - called every frame."""
        # Clear screen
        self.screen.fill(BG_COLOR)
        
        # Draw background pattern
        self._draw_background()
        
        # Draw HUD
        self._draw_hud()
        
        # Draw divider
        self._draw_divider()
        
        # Draw grids
        self._draw_grid('human')
        self._draw_grid('ai')
        
        # Draw new UI systems
        self._draw_new_ui_systems()
        
        # Draw UI panel
        self._draw_ui_panel()
        
        # Draw messages
        self._draw_messages()
        
        # Draw game over screen if applicable
        if self.engine.phase == GamePhase.GAME_OVER:
            self._draw_game_over()
        
        # Draw AI thinking indicator
        if self.engine.ai_thinking:
            self._draw_ai_thinking()
        
        # Update display
        pygame.display.flip()
        
        # Cap FPS
        return self.clock.tick(FPS) / 1000.0
    
    def _draw_background(self):
        """Draw decorative background."""
        # Draw some decorative grass patches
        for x in range(0, SCREEN_WIDTH, 100):
            for y in range(0, SCREEN_HEIGHT, 100):
                color_var = (BG_COLOR[0] + (x + y) % 20 - 10,
                            BG_COLOR[1] + (x + y) % 20 - 10,
                            BG_COLOR[2] + (x + y) % 20 - 10)
                pygame.draw.circle(self.screen, color_var, (x, y), 30)
    
    def _draw_hud(self):
        """Draw the heads-up display."""
        # Human player panel
        human_stats = self.engine.get_player_stats('human')
        self._draw_player_panel(20, 20, 'HUMAN PLAYER', human_stats, 
                               is_active=self.engine.current_turn == 'human')
        
        # AI player panel
        ai_stats = self.engine.get_player_stats('ai')
        self._draw_player_panel(SCREEN_WIDTH - 320, 20, 'AI PLAYER', ai_stats,
                               is_active=self.engine.current_turn == 'ai',
                               is_ai=True)
        
        # Turn indicator
        turn_text = f"Turn {self.engine.turn_number}"
        if self.engine.current_turn == 'human':
            turn_text += " - Your Turn!"
        else:
            turn_text += " - AI Thinking..."
        
        text_surf = self.font_medium.render(turn_text, True, TEXT_WHITE)
        text_rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2, 50))
        self.screen.blit(text_surf, text_rect)
    
    def _draw_player_panel(self, x: int, y: int, title: str, 
                          stats: Dict, is_active: bool, is_ai: bool = False, pos: Tuple[int, int] = None):
        """Draw a player information panel."""
        panel_width = 280
        panel_height = 90
        
        # Panel background
        color = (70, 70, 80) if not is_active else (90, 90, 110)
        pygame.draw.rect(self.screen, color, (x, y, panel_width, panel_height), 
                        border_radius=10)
        pygame.draw.rect(self.screen, PANEL_BORDER, (x, y, panel_width, panel_height),
                        width=3, border_radius=10)
        
        # Active indicator
        if is_active:
            pygame.draw.rect(self.screen, (100, 200, 100), (x - 5, y - 5, 
                           panel_width + 10, panel_height + 10), 
                           width=3, border_radius=15)
        
        # Title
        title_surf = self.font_medium.render(title, True, TEXT_WHITE)
        self.screen.blit(title_surf, (x + 15, y + 10))
        
        # Points
        points_text = f"Points: {stats['points']}"
        points_surf = self.font_small.render(points_text, True, TEXT_GOLD)
        self.screen.blit(points_surf, (x + 15, y + 45))
        
        # Turns remaining
        turns_remaining = stats.get('turns_remaining', 10)
        turns_text = f"Turns: {turns_remaining}/10"
        turns_color = TEXT_WHITE if turns_remaining > 3 else (255, 150, 150)
        turns_surf = self.font_small.render(turns_text, True, turns_color)
        self.screen.blit(turns_surf, (x + 140, y + 45))
        
        # Undos
        undo_text = f"Undos: {stats['undos']}"
        undo_surf = self.font_small.render(undo_text, True, TEXT_SILVER)
        self.screen.blit(undo_surf, (x + 15, y + 65))
        
        # Buildings
        bldg_text = f"Buildings: {stats['buildings']}"
        bldg_surf = self.font_small.render(bldg_text, True, TEXT_WHITE)
        self.screen.blit(bldg_surf, (x + 140, y + 65))
    
    def _draw_building(self, x: int, y: int, building):
        """Draw a building at the specified position."""
        cell_padding = 4
        rect = Rect(x + cell_padding, y + cell_padding,
                   CELL_SIZE - 2 * cell_padding, 
                   CELL_SIZE - 2 * cell_padding)
        
        btype = building.building_type
        color = building.color
        accent = building.accent_color
        
        if btype == BuildingType.ROAD:
            # Road tile
            pygame.draw.rect(self.screen, color, rect, border_radius=3)
            # Road marking
            pygame.draw.rect(self.screen, (150, 150, 160),
                           (x + CELL_SIZE//2 - 2, y + 10, 4, CELL_SIZE - 20))
        
        elif btype == BuildingType.HOUSE:
            # House - simple house shape
            # Main body
            pygame.draw.rect(self.screen, color, 
                           (x + 10, y + 20, CELL_SIZE - 20, CELL_SIZE - 25),
                           border_radius=3)
            # Roof (triangle)
            roof_points = [
                (x + 5, y + 20),
                (x + CELL_SIZE // 2, y + 5),
                (x + CELL_SIZE - 5, y + 20)
            ]
            pygame.draw.polygon(self.screen, accent, roof_points)
            # Door
            pygame.draw.rect(self.screen, (80, 50, 40),
                           (x + CELL_SIZE // 2 - 6, y + 35, 12, 20))
        
        elif btype == BuildingType.FACTORY:
            # Factory - rectangular with chimney
            pygame.draw.rect(self.screen, color, 
                           (x + 8, y + 18, CELL_SIZE - 16, CELL_SIZE - 22),
                           border_radius=3)
            # Chimney
            pygame.draw.rect(self.screen, (60, 60, 60),
                           (x + CELL_SIZE - 20, y + 5, 10, 18))
            # Smoke
            pygame.draw.circle(self.screen, (150, 150, 150), 
                             (x + CELL_SIZE - 15, y - 2), 4)
            # Windows
            pygame.draw.rect(self.screen, (100, 150, 200),
                           (x + 15, y + 25, 10, 10))
            pygame.draw.rect(self.screen, (100, 150, 200),
                           (x + 30, y + 25, 10, 10))
        
        elif btype == BuildingType.OFFICE:
            # Office - modern building
            pygame.draw.rect(self.screen, color, 
                           (x + 8, y + 10, CELL_SIZE - 16, CELL_SIZE - 14),
                           border_radius=2)
            # Glass facade lines
            for i in range(3):
                y_line = y + 15 + i * 12
                pygame.draw.line(self.screen, accent,
                               (x + 10, y_line), 
                               (x + CELL_SIZE - 10, y_line), 2)
            # Entrance
            pygame.draw.rect(self.screen, (60, 60, 70),
                           (x + CELL_SIZE // 2 - 8, y + CELL_SIZE - 18, 16, 14))
        
        elif btype == BuildingType.UTILITY:
            # Utility center - hexagonal shape
            cx, cy = x + CELL_SIZE // 2, y + CELL_SIZE // 2
            size = CELL_SIZE // 2 - 5
            points = []
            for i in range(6):
                angle = math.pi / 3 * i - math.pi / 2
                px = cx + size * math.cos(angle)
                py = cy + size * math.sin(angle)
                points.append((px, py))
            pygame.draw.polygon(self.screen, color, points)
            pygame.draw.polygon(self.screen, accent, points, 3)
            # Center symbol
            pygame.draw.circle(self.screen, accent, (cx, cy), 8)
            pygame.draw.circle(self.screen, (220, 220, 220), (cx, cy), 5)
        
        elif btype == BuildingType.PARK:
            # Park - green area with trees
            pygame.draw.rect(self.screen, color, 
                           (x + 5, y + 15, CELL_SIZE - 10, CELL_SIZE - 20),
                           border_radius=3)
            # Trees
            tree_positions = [
                (x + 12, y + 20), (x + 25, y + 18), (x + 38, y + 22),
                (x + 18, y + 35), (x + 32, y + 37)
            ]
            for tx, ty in tree_positions:
                pygame.draw.circle(self.screen, (40, 120, 40), (tx, ty), 4)
                pygame.draw.circle(self.screen, (60, 160, 60), (tx, ty - 2), 3)
            # Path
            pygame.draw.rect(self.screen, (180, 160, 140),
                           (x + CELL_SIZE // 2 - 2, y + 15, 4, CELL_SIZE - 20))
        
        elif btype == BuildingType.COMMERCIAL:
            # Commercial - shop with awning
            pygame.draw.rect(self.screen, color, 
                           (x + 8, y + 20, CELL_SIZE - 16, CELL_SIZE - 25),
                           border_radius=3)
            # Awning
            awning_points = [
                (x + 5, y + 20),
                (x + CELL_SIZE - 5, y + 20),
                (x + CELL_SIZE - 8, y + 15),
                (x + 8, y + 15)
            ]
            pygame.draw.polygon(self.screen, accent, awning_points)
            # Shop window
            pygame.draw.rect(self.screen, (200, 220, 200),
                           (x + 12, y + 25, 15, 12))
            pygame.draw.rect(self.screen, (200, 220, 200),
                           (x + 30, y + 25, 15, 12))
            # Door
            pygame.draw.rect(self.screen, (80, 60, 40),
                           (x + CELL_SIZE // 2 - 4, y + 30, 8, 15))
    
    def _draw_ui_panel(self):
        """Draw the bottom UI panel."""
        panel_y = SCREEN_HEIGHT - 110
        
        # Panel background
        pygame.draw.rect(self.screen, PANEL_BG,
                        (0, panel_y, SCREEN_WIDTH, 110))
        pygame.draw.line(self.screen, PANEL_BORDER,
                        (0, panel_y), (SCREEN_WIDTH, panel_y), 3)
        
        # Draw action buttons
        self._draw_action_buttons()
        
        # Draw building selector if in build mode
        if self.engine.action_mode == ActionMode.BUILD:
            self._draw_building_selector()
    
    def _draw_action_buttons(self):
        """Draw the main action buttons."""
        human_stats = self.engine.get_player_stats('human')
        
        for name, rect in self.buttons.items():
            if name in ['restart', 'difficulty']:
                continue
            
            # Determine button color
            is_hovered = self.hovered_button == name
            
            if name == 'build':
                color = BUTTON_BUILD_HOVER if is_hovered else BUTTON_BUILD
            elif name == 'destroy':
                color = BUTTON_DESTROY_HOVER if is_hovered else BUTTON_DESTROY
            elif name == 'undo':
                can_undo = human_stats['undos'] > 0 and human_stats.get('turns_remaining', 10) > 0
                color = BUTTON_UNDO if not can_undo else (BUTTON_UNDO_HOVER if is_hovered else BUTTON_UNDO)
            else:
                color = (120, 120, 120) if is_hovered else (100, 100, 100)
            
            # Draw button
            pygame.draw.rect(self.screen, color, rect, border_radius=8)
            pygame.draw.rect(self.screen, (60, 60, 60), rect, 2, border_radius=8)
            
            # Button text
            labels = {
                'build': 'BUILD',
                'destroy': 'DESTROY',
                'undo': 'UNDO',
                'pass': 'PASS'
            }
            
            text_surf = self.font_medium.render(labels[name], True, TEXT_WHITE)
            text_rect = text_surf.get_rect(center=rect.center)
            self.screen.blit(text_surf, text_rect)
            
            # Cost indicator
            costs = {
                'build': 'Free',
                'destroy': 'Penalty',
                'undo': 'Penalty',
                'pass': 'Free'
            }
            
            cost_surf = self.font_small.render(costs[name], True, TEXT_GOLD)
            cost_rect = cost_surf.get_rect(center=(rect.centerx, rect.bottom - 12))
            self.screen.blit(cost_surf, cost_rect)
        
        # Draw menu buttons
        restart_rect = self.buttons['restart']
        pygame.draw.rect(self.screen, (80, 80, 150), restart_rect, border_radius=5)
        restart_text = self.font_small.render('RESTART', True, TEXT_WHITE)
        restart_rect_text = restart_text.get_rect(center=restart_rect.center)
        self.screen.blit(restart_text, restart_rect_text)
        
        diff_rect = self.buttons['difficulty']
        pygame.draw.rect(self.screen, (80, 120, 150), diff_rect, border_radius=5)
        diff_text = self.font_small.render(self.engine.difficulty.upper(), True, TEXT_WHITE)
        diff_rect_text = diff_text.get_rect(center=diff_rect.center)
        self.screen.blit(diff_text, diff_rect_text)
    
    def _draw_building_selector(self):
        """Draw the building type selector."""
        human_stats = self.engine.get_player_stats('human')
        
        # Selector background
        selector_y = SCREEN_HEIGHT - 180
        pygame.draw.rect(self.screen, (50, 50, 60),
                        (SCREEN_WIDTH // 2 - SELECTOR_WIDTH // 2, selector_y - 10,
                         SELECTOR_WIDTH, SELECTOR_BUTTON_SIZE + 20),
                        border_radius=10)
        
        # Instruction text
        instr_surf = self.font_small.render("Select building type:", True, TEXT_WHITE)
        self.screen.blit(instr_surf, (SCREEN_WIDTH // 2 - SELECTOR_WIDTH // 2 + 10, 
                                    selector_y - 5))
        
        for btype, rect, name in self.building_buttons:
            is_hovered = self.hovered_button == f'building_{btype.name}'
            is_selected = self.engine.selected_building_type == btype
            
            # All buildings are free in new system
            can_build = True
            
            # Button color
            if is_selected:
                color = (100, 200, 100)
            elif is_hovered:
                color = (150, 150, 160)
            else:
                color = (80, 80, 90)
            
            # Draw button
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            
            if is_selected:
                pygame.draw.rect(self.screen, (100, 255, 100), rect, 3, border_radius=5)
            
            # Draw building icon
            icon_colors = {
                BuildingType.ROAD: ROAD_TILE_COLOR,
                BuildingType.HOUSE: HOUSE_COLOR,
                BuildingType.FACTORY: FACTORY_COLOR,
                BuildingType.OFFICE: OFFICE_COLOR,
                BuildingType.UTILITY: UTILITY_COLOR,
                BuildingType.PARK: (80, 200, 80),
                BuildingType.COMMERCIAL: (200, 100, 200),
            }
            icon_color = icon_colors.get(btype, (150, 150, 150))
            pygame.draw.rect(self.screen, icon_color,
                           (rect.x + 8, rect.y + 8, rect.width - 16, rect.height - 16),
                           border_radius=3)
    
    def _draw_messages(self):
        """Draw the message log."""
        msg_x = 20
        msg_y = SCREEN_HEIGHT - 220
        
        for i, msg in enumerate(self.engine.messages):
            alpha = 255
            if i < len(self.engine.messages) - 3:
                alpha = 150
            
            msg_surf = self.font_small.render(msg, True, TEXT_WHITE)
            msg_surf.set_alpha(alpha)
            self.screen.blit(msg_surf, (msg_x, msg_y + i * 22))
    
    def _draw_ai_thinking(self):
        """Draw AI thinking indicator."""
        # Overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(100)
        self.screen.blit(overlay, (0, 0))
        
        # Thinking text
        text = "AI is thinking..."
        text_surf = self.font_large.render(text, True, TEXT_WHITE)
        text_rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(text_surf, text_rect)
        
        # Animated dots
        dots = "." * ((pygame.time.get_ticks() // 500) % 4)
        dots_surf = self.font_large.render(dots, True, TEXT_WHITE)
        dots_rect = dots_surf.get_rect(midleft=text_rect.midright)
        self.screen.blit(dots_surf, dots_rect)
    
    def _draw_game_over(self):
        """Draw game over screen."""
        # Dark overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))
        
        # Game over panel
        panel_width = 500
        panel_height = 300
        panel_x = (SCREEN_WIDTH - panel_width) // 2
        panel_y = (SCREEN_HEIGHT - panel_height) // 2
        
        pygame.draw.rect(self.screen, (60, 60, 70),
                        (panel_x, panel_y, panel_width, panel_height),
                        border_radius=15)
        pygame.draw.rect(self.screen, (100, 100, 110),
                        (panel_x, panel_y, panel_width, panel_height),
                        4, border_radius=15)
        
        # Winner text
        winner = self.engine.winner
        if winner == 'human':
            winner_text = "YOU WIN!"
            color = (100, 255, 100)
        elif winner == 'ai':
            winner_text = "AI WINS!"
            color = (255, 100, 100)
        else:
            winner_text = "DRAW!"
            color = (200, 200, 200)
        
        winner_surf = self.font_large.render(winner_text, True, color)
        winner_rect = winner_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 60))
        self.screen.blit(winner_surf, winner_rect)
        
        # Reason text
        reason_surf = self.font_medium.render(self.engine.game_over_reason, True, TEXT_WHITE)
        reason_rect = reason_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 110))
        self.screen.blit(reason_surf, reason_rect)
        
        # Final scores
        human_stats = self.engine.get_player_stats('human')
        ai_stats = self.engine.get_player_stats('ai')
        
        human_score = f"Your Points: {human_stats['points']}"
        ai_score = f"AI Points: {ai_stats['points']}"
        
        human_surf = self.font_medium.render(human_score, True, TEXT_GOLD)
        ai_surf = self.font_medium.render(ai_score, True, TEXT_GOLD)
        
        self.screen.blit(human_surf, (panel_x + 50, panel_y + 160))
        self.screen.blit(ai_surf, (panel_x + 50, panel_y + 200))
        
        # Restart instruction
        restart_surf = self.font_small.render("Press 'R' to restart or click RESTART button", 
                                           True, TEXT_SILVER)
        restart_rect = restart_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 260))
        self.screen.blit(restart_surf, restart_rect)
    
    def handle_click(self, pos: Tuple[int, int], button: int = 1) -> Optional[str]:
        """Handle mouse click events."""
        # Check new UI systems first
        if self.showing_dialog and self.current_dialog:
            if self.confirmation_dialog.handle_click(pos):
                return 'dialog_handled'
            return None
        
        if self.showing_build_menu:
            selected_option = self.build_menu.handle_click(pos)
            if selected_option:
                # Start placement preview
                self.engine.selected_building_type = selected_option.building_type
                self.showing_build_menu = False
                self.build_menu.hide()
                return 'build_menu_selected'
            return None
        
        # Check turn timer
        if self.turn_timer.handle_click(pos):
            return 'timer_clicked'
        
        # Check buttons
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                if name == 'build':
                    self.handle_build_button()
                elif name == 'undo':
                    # Show undo highlighting
                    self.show_undo_confirmation_for_hovered_entity()
                elif name == 'destroy':
                    # Show destroy highlighting
                    self.show_destroy_confirmation_for_hovered_entity()
                return name
        
        # Check grid cells
        # Human grid
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                cell_x = HUMAN_GRID_X + col * CELL_SIZE
                cell_y = GRID_OFFSET_Y + row * CELL_SIZE
                rect = Rect(cell_x, cell_y, CELL_SIZE, CELL_SIZE)
                if rect.collidepoint(pos):
                    if self.engine.action_mode == 'undo':
                        # Show undo confirmation for this entity
                        building = self.engine.board.get_cell(row, col, 'human')
                        if building and building.building_type != BuildingType.EMPTY:
                            self.show_undo_confirmation((row, col), building.building_type.name)
                            return 'undo_entity_selected'
                    elif self.engine.action_mode == 'destroy':
                        # This shouldn't happen, but handle gracefully
                        return None
                    else:
                        return f'cell_{row}_{col}_human'
        
        # AI grid (for destroy mode)
        if self.engine.action_mode == 'destroy':
            for row in range(GRID_ROWS):
                for col in range(GRID_COLS):
                    cell_x = AI_GRID_X + col * CELL_SIZE
                    cell_y = GRID_OFFSET_Y + row * CELL_SIZE
                    rect = Rect(cell_x, cell_y, CELL_SIZE, CELL_SIZE)
                    if rect.collidepoint(pos):
                        building = self.engine.board.get_cell(row, col, 'ai')
                        if building and building.is_destructible():
                            self.show_destroy_confirmation((row, col), building.building_type.name)
                            return 'destroy_entity_selected'
        
        return None
    
    def handle_mouse_move(self, pos: Tuple[int, int]):
        """Handle mouse movement for hover effects."""
        self.hovered_button = None
        self.hovered_cell = None
        
        # Check new UI systems first
        if self.showing_build_menu:
            self.build_menu.handle_click(pos)
    
    def _draw_grid(self, owner: str):
        """Draw a player's grid."""
        grid_x = HUMAN_GRID_X if owner == 'human' else AI_GRID_X
        grid = self.engine.board.get_grid(owner)
        
        # Draw grid background
        bg_color = GRID_BG_HUMAN if owner == 'human' else GRID_BG_AI
        pygame.draw.rect(self.screen, bg_color,
                       (grid_x, GRID_OFFSET_Y, 8 * CELL_SIZE, 8 * CELL_SIZE))
        
        # Draw cells
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                cell_x = grid_x + col * CELL_SIZE
                cell_y = GRID_OFFSET_Y + row * CELL_SIZE
                
                # Grid lines
                pygame.draw.rect(self.screen, GRID_LINE_COLOR,
                               (cell_x, cell_y, CELL_SIZE, CELL_SIZE), 1)
                
                # Building
                building = grid[row][col]
                if building and building.building_type != BuildingType.EMPTY:
                    self._draw_building(cell_x, cell_y, building)
                
                # Hover highlight
                if self.hovered_cell and self.hovered_cell[0] == row and self.hovered_cell[1] == col and self.hovered_cell[2] == owner:
                    highlight = pygame.Surface((CELL_SIZE - 2, CELL_SIZE - 2))
                    highlight.fill(GRID_HIGHLIGHT[:3])
                    highlight.set_alpha(128)
                    self.screen.blit(highlight, (cell_x + 1, cell_y + 1))
                
                # Valid move highlight
                if self.engine.action_mode != ActionMode.NONE:
                    if self.engine.is_valid_move(row, col, owner):
                        highlight = pygame.Surface((CELL_SIZE - 4, CELL_SIZE - 4))
                        highlight.fill(GRID_SELECT[:3])
                        highlight.set_alpha(180)
                        self.screen.blit(highlight, (cell_x + 2, cell_y + 2))
    
    def _draw_divider(self):
        """Draw the divider between player grids."""
        divider_x = HUMAN_GRID_X + (8 * CELL_SIZE) + 20
        
        # Background
        pygame.draw.rect(self.screen, DIVIDER_COLOR,
                       (divider_x, GRID_OFFSET_Y, DIVIDER_WIDTH, 8 * CELL_SIZE))
        
        # Divider line
        line_x = divider_x + DIVIDER_WIDTH // 2
        pygame.draw.line(self.screen, DIVIDER_LINE,
                        (line_x, GRID_OFFSET_Y),
                        (line_x, GRID_OFFSET_Y + 8 * CELL_SIZE), 3)
        
        # Lane indicators
        for i in range(8):
            lane_y = GRID_OFFSET_Y + i * CELL_SIZE + CELL_SIZE // 2
            pygame.draw.circle(self.screen, DIVIDER_LINE,
                             (line_x, lane_y), 4)
    
    def _draw_new_ui_systems(self):
        """Draw all new UI systems (build menu, dialogs, highlights, timer)."""
        # Draw entity highlighting
        if self.engine.action_mode in ['undo', 'destroy']:
            self.entity_highlighter.update(0.016)  # Update animation
            self.entity_highlighter.draw(self.screen)
        
        # Draw build menu
        if self.showing_build_menu:
            self.build_menu.draw(self.screen)
            # Draw placement preview
            if self.build_menu.preview_position:
                grid_offset = (HUMAN_GRID_X, GRID_OFFSET_Y)
                self.build_menu.draw_placement_preview(self.screen, grid_offset)
        
        # Draw confirmation dialogs
        if self.showing_dialog:
            if self.current_dialog == 'undo':
                self.undo_dialog.draw(self.screen)
            elif self.current_dialog == 'destroy':
                self.destroy_dialog.draw(self.screen)
            else:
                self.confirmation_dialog.draw(self.screen)
        
        # Draw turn timer
        if self.engine.phase in [GamePhase.HUMAN_TURN, GamePhase.AI_TURN]:
            self.turn_timer.draw(self.screen)
    
    def show_build_menu(self):
        """Show the build menu."""
        menu_pos = (SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 150)
        self.build_menu.show(menu_pos)
        self.showing_build_menu = True
    
    def show_undo_confirmation(self, entity_pos: Tuple[int, int], entity_type: str):
        """Show undo confirmation dialog."""
        self.current_dialog = 'undo'
        self.showing_dialog = True
        
        def on_confirm():
            # Execute undo action
            self.engine.handle_undo()
            self.undo_dialog.hide()
            self.showing_dialog = False
            self.current_dialog = None
            self.entity_highlighter.clear_highlights()
        
        self.undo_dialog.show_undo_confirmation(entity_pos, entity_type, on_confirm)
    
    def show_destroy_confirmation(self, entity_pos: Tuple[int, int], entity_type: str):
        """Show destroy confirmation dialog."""
        self.current_dialog = 'destroy'
        self.showing_dialog = True
        
        def on_confirm():
            # Execute destroy action
            self.engine.handle_cell_click(entity_pos[0], entity_pos[1], 'ai')
            self.destroy_dialog.hide()
            self.showing_dialog = False
            self.current_dialog = None
            self.entity_highlighter.clear_highlights()
        
        self.destroy_dialog.show_destroy_confirmation(entity_pos, entity_type, on_confirm)
    
    def update_ui_state(self):
        """Update UI state based on game engine state."""
        # Update entity highlighting based on action mode
        if self.engine.action_mode in ['undo', 'destroy']:
            owner = 'human' if self.engine.action_mode == 'undo' else 'ai'
            self.entity_highlighter.update_highlights(owner, self.engine.board, self.engine.action_mode)
        else:
            self.entity_highlighter.clear_highlights()
        
        # Update turn timer
        if self.engine.phase in [GamePhase.HUMAN_TURN, GamePhase.AI_TURN]:
            if not self.turn_timer.is_running:
                self.turn_timer.start_turn(self.engine.current_turn)
        elif self.turn_timer.current_player != self.engine.current_turn:
            self.turn_timer.start_turn(self.engine.current_turn)
        
        # Check for timer expiration
        if self.turn_timer.is_expired():
            # Auto-end turn
            if self.engine.phase == GamePhase.HUMAN_TURN:
                self.engine.handle_pass()
            self.turn_timer.end_turn()
    
    def handle_build_button(self):
        """Handle BUILD button click."""
        if self.showing_build_menu:
            self.build_menu.hide()
            self.showing_build_menu = False
        else:
            self.show_build_menu()
