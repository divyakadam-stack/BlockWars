"""
City Tactics - Confirmation Dialog System
Reusable confirmation dialogs for various game actions.
"""
import pygame
from typing import Optional, Callable, Tuple
from dataclasses import dataclass

from game.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, PANEL_BG, PANEL_BORDER,
    TEXT_WHITE, TEXT_BLACK, BUTTON_BUILD, BUTTON_BUILD_HOVER
)
from ui.components import Button


@dataclass
class DialogAction:
    """Represents an action button in dialog."""
    text: str
    callback: Callable[[], None]
    is_dangerous: bool = False


class ConfirmationDialog:
    """Generic confirmation dialog system."""
    
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.visible = False
        self.title = ""
        self.message = ""
        self.actions: list[DialogAction] = []
        
        # Dialog dimensions
        self.width = 400
        self.height = 200
        self.position = (
            (SCREEN_WIDTH - self.width) // 2,
            (SCREEN_HEIGHT - self.height) // 2
        )
        
        # UI elements
        self.buttons: list[Button] = []
    
    def show(self, title: str, message: str, actions: list[DialogAction]):
        """Show confirmation dialog with specified content."""
        self.title = title
        self.message = message
        self.actions = actions
        self.visible = True
        self._create_buttons()
    
    def hide(self):
        """Hide the dialog."""
        self.visible = False
        self.buttons = []
    
    def _create_buttons(self):
        """Create action buttons."""
        self.buttons = []
        button_width = 100
        button_height = 40
        button_spacing = 20
        total_width = len(self.actions) * button_width + (len(self.actions) - 1) * button_spacing
        start_x = self.position[0] + (self.width - total_width) // 2
        button_y = self.position[1] + self.height - 60
        
        for i, action in enumerate(self.actions):
            button_x = start_x + i * (button_width + button_spacing)
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            
            # Different colors for dangerous actions
            if action.is_dangerous:
                bg_color = (180, 60, 60)
                hover_color = (220, 80, 80)
            else:
                bg_color = BUTTON_BUILD
                hover_color = BUTTON_BUILD_HOVER
            
            button = Button(
                button_rect,
                action.callback,
                text=action.text,
                bg_color=bg_color,
                hover_color=hover_color
            )
            self.buttons.append(button)
    
    def handle_click(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse click on dialog."""
        if not self.visible:
            return False
        
        for button in self.buttons:
            if button.is_clicked(pos):
                button.on_click()
                return True
        
        return False
    
    def draw(self, screen: pygame.Surface):
        """Draw the confirmation dialog."""
        if not self.visible:
            return
        
        # Dark overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(180)
        screen.blit(overlay, (0, 0))
        
        # Dialog background with shadow
        shadow_rect = pygame.Rect(
            self.position[0] + 5,
            self.position[1] + 5,
            self.width, self.height
        )
        pygame.draw.rect(screen, (50, 50, 50), shadow_rect, border_radius=10)
        
        dialog_rect = pygame.Rect(
            self.position[0], self.position[1],
            self.width, self.height
        )
        pygame.draw.rect(screen, PANEL_BG, dialog_rect, border_radius=10)
        pygame.draw.rect(screen, PANEL_BORDER, dialog_rect, 3, border_radius=10)
        
        # Title
        font_large = pygame.font.Font(None, 32)
        title_surf = font_large.render(self.title, True, TEXT_WHITE)
        title_rect = title_surf.get_rect(
            centerx=self.position[0] + self.width // 2,
            y=self.position[1] + 30
        )
        screen.blit(title_surf, title_rect)
        
        # Message (word wrap if needed)
        font_medium = pygame.font.Font(None, 24)
        message_surf = font_medium.render(self.message, True, TEXT_WHITE)
        message_rect = message_surf.get_rect(
            centerx=self.position[0] + self.width // 2,
            y=self.position[1] + 80
        )
        screen.blit(message_surf, message_rect)
        
        # Buttons
        for button in self.buttons:
            button.draw(screen)


class UndoDialog(ConfirmationDialog):
    """Specialized dialog for undo actions."""
    
    def show_undo_confirmation(self, entity_pos: Tuple[int, int], 
                           entity_type: str, on_confirm: Callable[[], None]):
        """Show undo confirmation for specific entity."""
        actions = [
            DialogAction(
                "Delete",
                on_confirm,
                is_dangerous=True
            ),
            DialogAction(
                "Cancel",
                self.hide,
                is_dangerous=False
            )
        ]
        
        self.show(
            "Confirm Undo",
            f"Remove this {entity_type} at position ({entity_pos[0]}, {entity_pos[1]})?",
            actions
        )


class DestroyDialog(ConfirmationDialog):
    """Specialized dialog for destroy actions."""
    
    def show_destroy_confirmation(self, entity_pos: Tuple[int, int], 
                             entity_type: str, on_confirm: Callable[[], None]):
        """Show destroy confirmation for specific entity."""
        actions = [
            DialogAction(
                "Destroy",
                on_confirm,
                is_dangerous=True
            ),
            DialogAction(
                "Cancel",
                self.hide,
                is_dangerous=False
            )
        ]
        
        self.show(
            "Confirm Destroy",
            f"Destroy opponent's {entity_type} at position ({entity_pos[0]}, {entity_pos[1]})?\nThis will cost 1 point.",
            actions
        )
