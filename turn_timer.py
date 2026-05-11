"""
City Tactics - Turn Countdown Timer System
Visual countdown timer with auto-end functionality.
"""
import pygame
from typing import Tuple

from game.constants import (
    SCREEN_WIDTH, TEXT_WHITE, TEXT_BLACK, 
    BUTTON_BUILD, BUTTON_BUILD_HOVER
)
from ui.components import Button


class TurnTimer:
    """Turn countdown timer with visual display and auto-end."""
    
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.turn_time = 30.0  # 30 seconds per turn
        self.current_time = 30.0
        self.is_running = False
        self.current_player = ""
        self.warning_threshold = 10.0  # Warning at 10 seconds
        self.critical_threshold = 5.0   # Critical at 5 seconds
        
        # UI elements
        self.timer_rect = pygame.Rect(SCREEN_WIDTH - 200, 100, 180, 60)
        self.pause_button: Optional[Button] = None
        self.is_paused = False
        
        self._create_pause_button()
    
    def _create_pause_button(self):
        """Create pause/resume button."""
        button_rect = pygame.Rect(
            self.timer_rect.x + self.timer_rect.width - 40,
            self.timer_rect.y + 5,
            30, 20
        )
        self.pause_button = Button(
            button_rect,
            self.toggle_pause,
            "||",
            BUTTON_BUILD,
            BUTTON_BUILD_HOVER
        )
    
    def start_turn(self, player: str, duration: float = 30.0):
        """Start a new turn timer."""
        self.current_player = player
        self.turn_time = duration
        self.current_time = duration
        self.is_running = True
        self.is_paused = False
    
    def end_turn(self):
        """End current turn."""
        self.is_running = False
        self.current_time = 0.0
        self.current_player = ""
    
    def toggle_pause(self):
        """Toggle pause state."""
        if self.is_running:
            self.is_paused = not self.is_paused
    
    def update(self, dt: float) -> bool:
        """Update timer and return True if time expired."""
        if not self.is_running or self.is_paused:
            return False
        
        self.current_time -= dt
        
        if self.current_time <= 0:
            self.current_time = 0
            self.is_running = False
            return True  # Time expired
        
        return False
    
    def handle_click(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse click on timer UI."""
        if self.pause_button and self.pause_button.is_clicked(pos):
            self.pause_button.on_click()
            return True
        return False
    
    def draw(self, screen: pygame.Surface):
        """Draw the timer display."""
        if not self.is_running:
            return
        
        # Background panel
        pygame.draw.rect(screen, (40, 40, 50), self.timer_rect, border_radius=8)
        pygame.draw.rect(screen, (80, 80, 90), self.timer_rect, 2, border_radius=8)
        
        # Determine color based on time remaining
        if self.current_time <= self.critical_threshold:
            timer_color = (255, 100, 100)  # Red
            glow_color = (255, 50, 50)
        elif self.current_time <= self.warning_threshold:
            timer_color = (255, 200, 100)  # Orange
            glow_color = (255, 150, 50)
        else:
            timer_color = (100, 255, 100)  # Green
            glow_color = (50, 200, 50)
        
        # Draw glow effect for low time
        if self.current_time <= self.warning_threshold:
            glow_rect = self.timer_rect.inflate(10, 10)
            glow_surf = pygame.Surface((glow_rect.width, glow_rect.height))
            glow_surf.set_alpha(50)
            glow_surf.fill(glow_color)
            screen.blit(glow_surf, glow_rect)
        
        # Timer text
        font_large = pygame.font.Font(None, 36)
        time_text = f"{int(self.current_time)}s"
        if self.is_paused:
            time_text += " (PAUSED)"
        
        text_surf = font_large.render(time_text, True, timer_color)
        text_rect = text_surf.get_rect(
            centerx=self.timer_rect.centerx,
            centery=self.timer_rect.centery
        )
        screen.blit(text_surf, text_rect)
        
        # Player label
        font_small = pygame.font.Font(None, 16)
        player_text = f"{self.current_player.upper()}'S TURN"
        player_surf = font_small.render(player_text, True, TEXT_WHITE)
        player_rect = player_surf.get_rect(
            centerx=self.timer_rect.centerx,
            y=self.timer_rect.y - 20
        )
        screen.blit(player_surf, player_rect)
        
        # Draw pause button
        if self.pause_button:
            self.pause_button.draw(screen)
        
        # Progress bar
        bar_width = self.timer_rect.width - 20
        bar_height = 6
        bar_x = self.timer_rect.x + 10
        bar_y = self.timer_rect.bottom - 15
        
        # Background bar
        pygame.draw.rect(screen, (60, 60, 60), 
                       (bar_x, bar_y, bar_width, bar_height), border_radius=3)
        
        # Progress fill
        progress = self.current_time / self.turn_time
        fill_width = int(bar_width * progress)
        
        if progress <= 0.2:
            fill_color = (255, 100, 100)  # Red
        elif progress <= 0.4:
            fill_color = (255, 200, 100)  # Orange
        else:
            fill_color = (100, 255, 100)  # Green
        
        pygame.draw.rect(screen, fill_color,
                       (bar_x, bar_y, fill_width, bar_height), border_radius=3)
        
        # Bar border
        pygame.draw.rect(screen, (100, 100, 100),
                       (bar_x, bar_y, bar_width, bar_height), 1, border_radius=3)
    
    def get_time_remaining(self) -> float:
        """Get remaining time in seconds."""
        return max(0.0, self.current_time)
    
    def is_expired(self) -> bool:
        """Check if timer has expired."""
        return self.is_running and self.current_time <= 0
