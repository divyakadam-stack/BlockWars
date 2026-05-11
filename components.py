"""
City Tactics - UI Components
Reusable UI components for menus, dialogs, and visual elements.
"""
from typing import Tuple, Optional, Callable, List, Dict, Any
import pygame
from pygame import Surface, Rect

from game.constants import (
    TEXT_WHITE, TEXT_BLACK, TEXT_GOLD, TEXT_SILVER,
    PANEL_BG, PANEL_BORDER
)


class Button:
    """Interactive button component."""
    
    def __init__(self, rect: Rect, text: str, 
                 color: Tuple[int, int, int],
                 hover_color: Tuple[int, int, int],
                 text_color: Tuple[int, int, int] = TEXT_WHITE,
                 font_size: int = 24,
                 callback: Optional[Callable] = None):
        self.rect = rect
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.font = pygame.font.Font(None, font_size)
        self.callback = callback
        self.hovered = False
        self.enabled = True
        
    def draw(self, screen: Surface):
        """Draw the button on the screen."""
        color = self.hover_color if self.hovered and self.enabled else self.color
        if not self.enabled:
            color = (80, 80, 80)
        
        # Ensure color is a valid tuple
        if not isinstance(color, tuple) or len(color) != 3:
            color = (80, 80, 80)
        
        # Draw button background
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, (60, 60, 60), self.rect, 2, border_radius=8)
        
        # Draw text
        text_color = self.text_color if self.enabled else (150, 150, 150)
        text_str = str(self.text) if self.text is not None else ""
        text_surf = self.font.render(text_str, True, text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)
    
    def handle_event(self, event) -> bool:
        """Handle mouse events. Returns True if clicked."""
        if not self.enabled:
            return False
        
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.hovered and self.callback:
                self.callback()
                return True
        
        return False
    
    def is_clicked(self, pos: Tuple[int, int]) -> bool:
        """Check if the button is clicked at the given position."""
        if not self.enabled:
            return False
        return self.rect.collidepoint(pos)


class Menu:
    """Game menu with multiple options."""
    
    def __init__(self, title: str, options: List[Tuple[str, Callable]],
                 screen_width: int, screen_height: int):
        self.title = title
        self.options = options
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.buttons: List[Button] = []
        self.active = False
        
        self._create_buttons()
    
    def _create_buttons(self):
        """Create menu buttons."""
        button_width = 200
        button_height = 50
        spacing = 20
        
        total_height = len(self.options) * (button_height + spacing) - spacing
        start_y = (self.screen_height - total_height) // 2
        center_x = self.screen_width // 2
        
        for i, (text, callback) in enumerate(self.options):
            rect = Rect(center_x - button_width // 2,
                       start_y + i * (button_height + spacing),
                       button_width, button_height)
            button = Button(rect, text, (80, 120, 160), (100, 150, 200),
                          callback=callback)
            self.buttons.append(button)
    
    def draw(self, screen: Surface):
        """Draw the menu."""
        if not self.active:
            return
        
        # Dark overlay
        overlay = Surface((self.screen_width, self.screen_height))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(200)
        screen.blit(overlay, (0, 0))
        
        # Title
        font = pygame.font.Font(None, 56)
        title_surf = font.render(self.title, True, TEXT_GOLD)
        title_rect = title_surf.get_rect(
            center=(self.screen_width // 2, self.screen_height // 4)
        )
        screen.blit(title_surf, title_rect)
        
        # Buttons
        for button in self.buttons:
            button.draw(screen)
    
    def handle_event(self, event):
        """Handle menu events."""
        if not self.active:
            return
        
        for button in self.buttons:
            button.handle_event(event)


class DifficultyMenu:
    """Difficulty selection menu."""
    
    def __init__(self, screen_width: int, screen_height: int,
                 on_select: Callable[[str], None]):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.on_select = on_select
        self.active = False
        
        self.buttons: List[Button] = []
        self._create_buttons()
    
    def _create_buttons(self):
        """Create difficulty buttons."""
        difficulties = [
            ('EASY', 'easy', (80, 160, 80)),
            ('MEDIUM', 'medium', (200, 180, 80)),
            ('HARD', 'hard', (200, 80, 80))
        ]
        
        button_width = 180
        button_height = 60
        spacing = 20
        total_width = len(difficulties) * (button_width + spacing) - spacing
        start_x = (self.screen_width - total_width) // 2
        y = self.screen_height // 2
        
        for i, (text, difficulty, color) in enumerate(difficulties):
            rect = Rect(start_x + i * (button_width + spacing), y,
                       button_width, button_height)
            
            def make_callback(d):
                return lambda: self._select_difficulty(d)
            
            button = Button(rect, text, color, 
                          (min(c + 40, 255) for c in color),
                          callback=make_callback(difficulty))
            self.buttons.append(button)
    
    def _select_difficulty(self, difficulty: str):
        """Handle difficulty selection."""
        self.active = False
        self.on_select(difficulty)
    
    def draw(self, screen: Surface):
        """Draw the difficulty menu."""
        if not self.active:
            return
        
        # Overlay
        overlay = Surface((self.screen_width, self.screen_height))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(220)
        screen.blit(overlay, (0, 0))
        
        # Title
        font = pygame.font.Font(None, 48)
        title_surf = font.render("Select Difficulty", True, TEXT_WHITE)
        title_rect = title_surf.get_rect(
            center=(self.screen_width // 2, self.screen_height // 3)
        )
        screen.blit(title_surf, title_rect)
        
        # Buttons
        for button in self.buttons:
            button.draw(screen)
    
    def handle_event(self, event):
        """Handle menu events."""
        if not self.active:
            return
        
        for button in self.buttons:
            button.handle_event(event)


class Tooltip:
    """Tooltip component for showing information on hover."""
    
    def __init__(self):
        self.text = ""
        self.visible = False
        self.position = (0, 0)
        self.padding = 8
        self.bg_color = (40, 40, 50)
        self.border_color = (150, 150, 160)
        self.font = pygame.font.Font(None, 22)
    
    def show(self, text: str, position: Tuple[int, int]):
        """Show tooltip with text at position."""
        self.text = text
        self.position = position
        self.visible = True
    
    def hide(self):
        """Hide the tooltip."""
        self.visible = False
    
    def draw(self, screen: Surface):
        """Draw the tooltip."""
        if not self.visible or not self.text:
            return
        
        # Calculate size
        lines = self.text.split('\n')
        max_width = max(self.font.size(line)[0] for line in lines)
        line_height = self.font.get_height()
        height = len(lines) * line_height + 2 * self.padding
        width = max_width + 2 * self.padding
        
        # Position (keep on screen)
        x, y = self.position
        if x + width > screen.get_width():
            x = screen.get_width() - width - 10
        if y + height > screen.get_height():
            y = screen.get_height() - height - 10
        
        # Draw background
        rect = Rect(x, y, width, height)
        pygame.draw.rect(screen, self.bg_color, rect, border_radius=5)
        pygame.draw.rect(screen, self.border_color, rect, 1, border_radius=5)
        
        # Draw text
        for i, line in enumerate(lines):
            text_surf = self.font.render(line, True, TEXT_WHITE)
            screen.blit(text_surf, (x + self.padding, y + self.padding + i * line_height))


class ParticleSystem:
    """Simple particle system for visual effects."""
    
    def __init__(self):
        self.particles: List[Dict[str, Any]] = []
    
    def emit(self, x: int, y: int, color: Tuple[int, int, int],
             count: int = 5, speed: float = 2.0):
        """Emit particles at position."""
        import random
        import math
        
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            velocity = random.uniform(0.5, speed)
            
            self.particles.append({
                'x': x,
                'y': y,
                'vx': math.cos(angle) * velocity,
                'vy': math.sin(angle) * velocity,
                'color': color,
                'life': 1.0,
                'decay': random.uniform(0.01, 0.03),
                'size': random.randint(3, 6)
            })
    
    def update(self, dt: float):
        """Update all particles."""
        for particle in self.particles[:]:
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            particle['vy'] += 0.1  # Gravity
            particle['life'] -= particle['decay']
            
            if particle['life'] <= 0:
                self.particles.remove(particle)
    
    def draw(self, screen: Surface):
        """Draw all particles."""
        for particle in self.particles:
            alpha = int(255 * particle['life'])
            color = particle['color']
            
            # Create surface with alpha
            surf = Surface((particle['size'] * 2, particle['size'] * 2))
            surf.set_colorkey((0, 0, 0))
            pygame.draw.circle(surf, color, 
                             (particle['size'], particle['size']), 
                             particle['size'])
            surf.set_alpha(alpha)
            
            screen.blit(surf, (int(particle['x'] - particle['size']),
                              int(particle['y'] - particle['size'])))
    
    def clear(self):
        """Clear all particles."""
        self.particles.clear()
