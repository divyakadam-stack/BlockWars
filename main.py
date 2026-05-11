"""
City Tactics - Main Entry Point

A competitive turn-based city-building strategy game.
Human vs AI with Minimax algorithm and A* pathfinding.

Run with: python main.py
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
from pygame.locals import *

from game.engine import GameEngine, GamePhase, ActionMode
from game.player import BuildingType
from game.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, TITLE, DIFFICULTY
)
from ui.renderer import UIRenderer
from ui.components import DifficultyMenu


def main():
    """Main game entry point."""
    print("=" * 60)
    print("  CITY TACTICS - Urban Strategy Game")
    print("=" * 60)
    print()
    print("Instructions:")
    print("- BUILD: Click BUILD, select a building type, then click on your grid")
    print("- DESTROY: Click DESTROY, then click on AI's buildings to remove them")
    print("- UNDO: Revert your last move (costs coins, limited uses)")
    print("- PASS: Skip your turn")
    print()
    print("Goal: Build a connected city, earn coins, disrupt the AI!")
    print()
    print("Controls:")
    print("- ESC: Cancel current action / Pass turn")
    print("- R: Restart game")
    print("- D: Change difficulty")
    print("- Q: Quit game")
    print()
    print("=" * 60)
    print()
    
    # Initialize Pygame
    pygame.init()
    pygame.font.init()
    
    # Create game window
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    
    # Initialize game engine
    engine = GameEngine(difficulty='medium')
    renderer = UIRenderer(engine)
    
    # Difficulty menu
    difficulty_menu = DifficultyMenu(
        SCREEN_WIDTH, SCREEN_HEIGHT,
        on_select=lambda d: engine.reset_game(d)
    )
    
    # Game loop variables
    running = True
    clock = pygame.time.Clock()
    dt = 0.0
    
    print("Game initialized. Starting...")
    print()
    
    # Main game loop
    while running:
        # Event handling
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            
            elif event.type == KEYDOWN:
                if event.key == K_q:
                    running = False
                
                elif event.key == K_ESCAPE:
                    # Cancel current action
                    if engine.action_mode != ActionMode.NONE:
                        engine.set_action_mode(ActionMode.NONE)
                    else:
                        # Pass turn
                        if engine.phase == GamePhase.HUMAN_TURN:
                            engine.handle_pass()
                
                elif event.key == K_r:
                    # Restart game
                    engine.reset_game()
                
                elif event.key == K_d:
                    # Show difficulty menu
                    difficulty_menu.active = True
                
                elif event.key == K_b:
                    # Quick build mode
                    engine.set_action_mode(ActionMode.BUILD)
                
                elif event.key == K_x:
                    # Quick destroy mode
                    engine.set_action_mode(ActionMode.DESTROY)
                
                elif event.key == K_u:
                    # Quick undo
                    engine.handle_undo()
            
            elif event.type == MOUSEMOTION:
                renderer.handle_mouse_move(event.pos)
                
                # Handle difficulty menu
                difficulty_menu.handle_event(event)
            
            elif event.type == MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    # Handle difficulty menu first
                    if difficulty_menu.active:
                        difficulty_menu.handle_event(event)
                        continue
                    
                    # Handle game click
                    result = renderer.handle_click(event.pos, event.button)
                    
                    if result:
                        handle_game_click(engine, result, difficulty_menu)
        
        # Update game state
        engine.update(dt)
        
        # Render
        dt = renderer.render()
        
        # Draw difficulty menu if active
        if difficulty_menu.active:
            difficulty_menu.draw(renderer.screen)
        
        pygame.display.flip()
    
    # Cleanup
    pygame.quit()
    print()
    print("Thanks for playing City Tactics!")
    print()


def handle_game_click(engine: GameEngine, result: str, difficulty_menu):
    """Handle click results from the UI renderer."""
    # Button clicks
    if result == 'build':
        if engine.phase == GamePhase.HUMAN_TURN:
            engine.set_action_mode(ActionMode.BUILD)
    
    elif result == 'destroy':
        if engine.phase == GamePhase.HUMAN_TURN:
            engine.set_action_mode(ActionMode.DESTROY)
    
    elif result == 'undo':
        if engine.phase == GamePhase.HUMAN_TURN:
            engine.handle_undo()
    
    elif result == 'pass':
        if engine.phase == GamePhase.HUMAN_TURN:
            engine.handle_pass()
    
    elif result == 'restart':
        engine.reset_game()
    
    elif result == 'difficulty':
        difficulty_menu.active = True
    
    # Building selection
    elif result.startswith('building_'):
        building_name = result.replace('building_', '')
        try:
            building_type = BuildingType[building_name]
            engine.set_action_mode(ActionMode.BUILD, building_type)
        except KeyError:
            pass
    
    # Cell clicks
    elif result.startswith('cell_'):
        parts = result.split('_')
        if len(parts) >= 4:
            row = int(parts[1])
            col = int(parts[2])
            owner = parts[3]
            
            engine.handle_cell_click(row, col, owner)


def print_help():
    """Print help information."""
    help_text = """
CITY TACTICS - Command Line Options

Usage: python main.py [options]

Options:
    --help, -h          Show this help message
    --difficulty, -d    Set difficulty (easy/medium/hard)
    --windowed, -w      Run in windowed mode (default)
    --verbose, -v       Enable verbose logging

Examples:
    python main.py --difficulty hard
    python main.py -d easy
    python main.py -h

For more information, see README.md
"""
    print(help_text)


if __name__ == '__main__':
    # Parse command line arguments
    args = sys.argv[1:]
    
    difficulty = 'medium'
    
    for i, arg in enumerate(args):
        if arg in ('--help', '-h'):
            print_help()
            sys.exit(0)
        
        elif arg in ('--difficulty', '-d'):
            if i + 1 < len(args):
                difficulty = args[i + 1].lower()
                if difficulty not in ('easy', 'medium', 'hard'):
                    print(f"Invalid difficulty: {difficulty}")
                    print("Valid options: easy, medium, hard")
                    sys.exit(1)
        
        elif arg in ('--verbose', '-v'):
            print("Verbose mode enabled")
    
    # Run the game
    try:
        main()
    except KeyboardInterrupt:
        print("\nGame interrupted by user.")
        pygame.quit()
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        pygame.quit()
        sys.exit(1)
