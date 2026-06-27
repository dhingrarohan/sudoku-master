import pygame
import sys
import time
from solver import valid, find_empty, solve

# Initialize Pygame and Fonts
pygame.init()
pygame.font.init()

# Window Setup
WINDOW_SIZE = 540
GRID_SIZE = WINDOW_SIZE // 9
BOTTOM_PANEL_HEIGHT = 120
screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE + BOTTOM_PANEL_HEIGHT)) 
pygame.display.set_caption("Sudoku Master")

# Color Palette
WHITE = (255, 255, 255)
LIGHT_GRAY = (220, 220, 220)
DARK_GRAY = (80, 80, 80)
PENCIL_GRAY = (160, 160, 160)
BLACK = (0, 0, 0)
BLUE = (50, 120, 240)
GREEN = (40, 180, 100)
RED = (230, 50, 50)
PURPLE = (140, 50, 230) # Distinct color for hints
ORANGE = (255, 165, 0)

# Fonts
FONT = pygame.font.SysFont("comicsans", 35)
SKETCH_FONT = pygame.font.SysFont("comicsans", 22)
INSTRUCTION_FONT = pygame.font.SysFont("comicsans", 18)
METRICS_FONT = pygame.font.SysFont("comicsans", 24)

class Grid:
    def __init__(self):
        self.rows = 9
        self.cols = 9
        self.undo_stack = []  
        self.redo_stack = []  
        self.selected = None
        self.current_difficulty = 40 # Default to Medium
        
        # State machine phases
        self.selecting_difficulty = False 
        
        # Build the initial puzzle
        self.generate_puzzle(empty_cells=self.current_difficulty) 

    def generate_puzzle(self, empty_cells=40):
        """Generates a random valid puzzle, formats it nicely for the terminal, and prepares a master solution."""
        if empty_cells == 30:
            self.difficulty_label = "EASY"
        elif empty_cells == 40:
            self.difficulty_label = "MEDIUM"
        else:
            self.difficulty_label = "HARD"
        self.current_difficulty = empty_cells
        self.board = [[0 for _ in range(9)] for _ in range(9)]
        
        # 1. Seed the board randomly with a few digits to ensure uniqueness
        import random
        for _ in range(5):
            r, c = random.randint(0, 8), random.randint(0, 8)
            num = random.randint(1, 9)
            if valid(self.board, num, (r, c)):
                self.board[r][c] = num
                
        # 2. Run the backtracking solver to fill the board completely
        solve(self.board)
        self.solved_solution_reference = [row[:] for row in self.board]
        
        # ====================================================================
        # TERMINAL PRINTOUT: Master Solution (Formatted Layout)
        # ====================================================================
        print("\n" + "="*30)
        print("     MASTER SUDOKU SOLUTION     ")
        print("="*30)
        print_terminal_board(self.solved_solution_reference)
        

        self.original_board = [row[:] for row in self.board]
        
        # 3. Cut holes out of the board based on selected difficulty level
        count = 0
        while count < empty_cells:
            r, c = random.randint(0, 8), random.randint(0, 8)
            if self.board[r][c] != 0:
                self.board[r][c] = 0
                self.original_board[r][c] = 0  
                count += 1

        # ====================================================================
        # TERMINAL PRINTOUT: Starting Game Board (Formatted Layout)
        # ====================================================================
        print("\n" + "="*30)
        print("    GENERATED STARTING BOARD    ")
        print("="*30)
        print_terminal_board(self.original_board)
        print("="*30 + "\n")
        
                
        # 4. Flush and reset structural state engine variables
        self.sketched = [[0 for _ in range(9)] for _ in range(9)]
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.strikes = 0
        self.game_over = False
        self.won = False
        self.auto_solving = False
        self.selecting_difficulty = False
        self.start_time = time.time()
        self.time_penalty = 0
        self.hinted_cells = set()
        pygame.display.set_caption(f"Sudoku Master - {self.difficulty_label}")

    def give_hint(self):
        """Fills in the exact correct solution number for the selected cell permanently."""
        if self.selected and not self.game_over and not self.won and not self.auto_solving:
            r, c = self.selected
            # Only give a hint if the cell isn't an original number or already filled
            if self.original_board[r][c] == 0 and self.board[r][c] == 0:
                correct_value = self.solved_solution_reference[r][c]
                
                
                self.redo_stack.clear()
                
                self.board[r][c] = correct_value
                self.sketched[r][c] = 0
                self.hinted_cells.add((r, c)) # Permanent lock
                self.time_penalty += 15 
                
                if self.check_win():
                    self.won = True

    def update_timer(self):
        if not self.game_over and not self.won and not self.auto_solving and not self.selecting_difficulty:
            self.elapsed_time = int(time.time() - self.start_time) + self.time_penalty

    def format_time(self):
        minutes = self.elapsed_time // 60
        seconds = self.elapsed_time % 60
        return f"Time: {minutes:02d}:{seconds:02d}"

    def check_win(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] == 0:
                    return False
        return True

    def draw(self, win):
        # This draws the grid lines
        for i in range(self.rows + 1):
            thickness = 4 if i % 3 == 0 else 1
            pygame.draw.line(win, BLACK, (0, i * GRID_SIZE), (WINDOW_SIZE, i * GRID_SIZE), thickness)
            pygame.draw.line(win, BLACK, (i * GRID_SIZE, 0), (i * GRID_SIZE, WINDOW_SIZE), thickness)

        
        for r in range(self.rows):
            for c in range(self.cols):
                val = self.board[r][c]
                sketch_val = self.sketched[r][c]

                if val != 0:
                    # Clear, distinct color rules
                    if self.original_board[r][c] != 0:
                        color = BLACK        # Original clues
                    elif (r, c) in self.hinted_cells:
                        color = PURPLE       # System hints (LOCKED)
                    else:
                        color = BLUE         # User inputs (EDITABLE)
                        
                    text = FONT.render(str(val), True, color)
                    text_rect = text.get_rect(center=(c * GRID_SIZE + GRID_SIZE // 2, r * GRID_SIZE + GRID_SIZE // 2))
                    win.blit(text, text_rect)
                elif sketch_val != 0:
                    text = SKETCH_FONT.render(str(sketch_val), True, PENCIL_GRAY)
                    win.blit(text, (c * GRID_SIZE + 5, r * GRID_SIZE + 5))
        

        if self.selected and not self.game_over and not self.won and not self.selecting_difficulty:
            r, c = self.selected
            pygame.draw.rect(win, BLUE, (c * GRID_SIZE, r * GRID_SIZE, GRID_SIZE, GRID_SIZE), 3)

    def click(self, pos):
        if pos[0] < WINDOW_SIZE and pos[1] < WINDOW_SIZE:
            return (pos[1] // GRID_SIZE, pos[0] // GRID_SIZE)
        return None

    def clear_cell(self):
        if self.selected:
            r, c = self.selected
            # Block deletion if it's an original number OR a hint
            if self.original_board[r][c] == 0 and (r, c) not in self.hinted_cells:
                if self.board[r][c] != 0:
                    self.undo_stack.append((r, c, self.board[r][c]))
                    self.redo_stack.clear()
                self.board[r][c] = 0
                self.sketched[r][c] = 0

    def sketch_number(self, val):
        if self.selected:
            r, c = self.selected
            # Block sketching if it's a hint
            if self.original_board[r][c] == 0 and self.board[r][c] == 0 and (r, c) not in self.hinted_cells:
                self.sketched[r][c] = val

    def commit_number(self):
        """Validates inputs using classic Sudoku rules, allowing full hit-and-trial play."""
        if self.selected:
            r, c = self.selected
            sketch_val = self.sketched[r][c]
            
            if self.board[r][c] == 0 and sketch_val != 0:
                # FIXED: Removed the strict check against the master AI solution!
                # Now it only checks if the placement is legally allowed on the current board layout.
                if valid(self.board, sketch_val, (r, c)):
                    self.undo_stack.append((r, c, 0))
                    self.redo_stack.clear()
                    self.board[r][c] = sketch_val
                    self.sketched[r][c] = 0  
                    
                    if self.check_win():
                        self.won = True
                else:
                    # You only get a strike if you physically break a row/col/box duplicate rule
                    self.strikes += 1
                    self.sketched[r][c] = 0  
                    if self.strikes >= 5:
                        self.game_over = True

    def undo(self):
        """Normal undo: only works on user-entered blue numbers."""
        if self.undo_stack and not self.game_over and not self.won and not self.auto_solving:
            r, c, old_val = self.undo_stack.pop()
            self.redo_stack.append((r, c, self.board[r][c]))
            self.board[r][c] = old_val
            self.selected = (r, c)

    def redo(self):
        """Normal redo: only works on user-entered blue numbers."""
        if self.redo_stack and not self.game_over and not self.won and not self.auto_solving:
            r, c, next_val = self.redo_stack.pop()
            self.undo_stack.append((r, c, self.board[r][c]))
            self.board[r][c] = next_val
            self.selected = (r, c)

    def visual_solve(self, win):
        find = find_empty(self.board)
        if not find:
            return True
        else:
            row, col = find

        for i in range(1, 10):
            if valid(self.board, i, (row, col)):
                self.board[row][col] = i
                self.draw_step(win, row, col, GREEN)
                time.sleep(0.01)

                if self.visual_solve(win):
                    return True

                self.board[row][col] = 0
                self.draw_step(win, row, col, RED)
                time.sleep(0.01)
        return False

    def draw_step(self, win, r, c, color):
        pygame.draw.rect(win, WHITE, (c * GRID_SIZE, r * GRID_SIZE, GRID_SIZE, GRID_SIZE))
        val = self.board[r][c]
        if val != 0:
            text = FONT.render(str(val), True, BLACK)
            text_rect = text.get_rect(center=(c * GRID_SIZE + GRID_SIZE // 2, r * GRID_SIZE + GRID_SIZE // 2))
            win.blit(text, text_rect)
        pygame.draw.rect(win, color, (c * GRID_SIZE, r * GRID_SIZE, GRID_SIZE, GRID_SIZE), 3)
        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()


def redraw_window(win, grid):
    win.fill(WHITE)
    grid.draw(win)
    
    pygame.draw.rect(win, LIGHT_GRAY, (0, WINDOW_SIZE, WINDOW_SIZE, BOTTOM_PANEL_HEIGHT))
    
    if grid.selecting_difficulty:
        # Main header remains clean and bold
        text = FONT.render("SELECT DIFFICULTY LEVEL", True, BLACK)
        text_rect = text.get_rect(center=(WINDOW_SIZE // 2, WINDOW_SIZE + BOTTOM_PANEL_HEIGHT // 3))
        win.blit(text, text_rect)
        
        # FIXED: Swapped font back to METRICS_FONT to restore the original large size
        prefix_text = METRICS_FONT.render("Press: ", True, BLUE)
        
        # Render each difficulty option with its custom color rule
        easy_text   = METRICS_FONT.render("[1] EASY", True, GREEN)
        medium_text = METRICS_FONT.render("[2] MEDIUM", True, ORANGE)
        hard_text   = METRICS_FONT.render("[3] HARD", True, RED)
        
        # Calculate spacing dynamically so they line up perfectly on a single horizontal row
        total_width = (prefix_text.get_width() + 15 + 
                       easy_text.get_width() + 20 + 
                       medium_text.get_width() + 20 + 
                       hard_text.get_width())
        
        start_x = (WINDOW_SIZE - total_width) // 2
        y_position = WINDOW_SIZE + 62  # Matches your original second-line height position
        
        # Blit each element one after another with clean spacing gaps
        win.blit(prefix_text, (start_x, y_position))
        start_x += prefix_text.get_width() + 15
        
        win.blit(easy_text, (start_x, y_position))
        start_x += easy_text.get_width() + 20
        
        # Centered beautifully
        win.blit(medium_text, (start_x, y_position))
        start_x += medium_text.get_width() + 20
        
        win.blit(hard_text, (start_x, y_position))
        
    elif grid.game_over:
        text = FONT.render("GAME OVER - 5 STRIKES HIT!", True, RED)
        text_rect = text.get_rect(center=(WINDOW_SIZE // 2, WINDOW_SIZE + BOTTOM_PANEL_HEIGHT // 2))
        win.blit(text, text_rect)
    elif grid.won:
        text = FONT.render("CONGRATULATIONS!", True, GREEN)
        text_rect = text.get_rect(center=(WINDOW_SIZE // 2, WINDOW_SIZE + BOTTOM_PANEL_HEIGHT // 3))
        win.blit(text, text_rect)
        
        final_time_text = METRICS_FONT.render(f"Final {grid.format_time()}", True, BLACK)
        time_rect = final_time_text.get_rect(center=(WINDOW_SIZE // 2, WINDOW_SIZE + 85))
        win.blit(final_time_text, time_rect)
    else:
        # User Manual Instruction Lines
        text1 = INSTRUCTION_FONT.render("Click cell + type 1-9 to Sketch. Press ENTER to Lock input.", True, BLACK)
        text2 = INSTRUCTION_FONT.render("DEL/BACKSPACE clears cell. SPACEBAR to solve.", True, BLACK)
        
        # Shortened text3 string to make sure it doesn't clip off the right edge of the 540px window
        text3 = INSTRUCTION_FONT.render("Ctrl+Z: UNDO | Ctrl+Y: REDO | R: RESET | H: HINT (+15s)", True, BLUE)
        
        win.blit(text1, (15, WINDOW_SIZE + 10))
        win.blit(text2, (15, WINDOW_SIZE + 32))
        win.blit(text3, (15, WINDOW_SIZE + 54))
        
        strike_text = METRICS_FONT.render("Strikes: " + "X " * grid.strikes, True, RED)
        win.blit(strike_text, (15, WINDOW_SIZE + 85))
        
        time_text = METRICS_FONT.render(grid.format_time(), True, BLACK)
        win.blit(time_text, (WINDOW_SIZE - time_text.get_width() - 15, WINDOW_SIZE + 85))
    
    pygame.display.update()

def print_terminal_board(bo):
    """Prints a 9x9 matrix with clean column and row dividers."""
    for i in range(len(bo)):
        # Every 3 rows, print a horizontal divider line
        if i % 3 == 0 and i != 0:
            print("- - - - - - - - - - - - - - -")

        row_string = ""
        for j in range(len(bo[0])):
            # Every 3 columns, inject a vertical pipe divider
            if j % 3 == 0 and j != 0:
                row_string += "| "
            
            # Use a dot or 0 depending on your preference (let's stick to numbers/0)
            row_string += str(bo[i][j]) + " "
            
        print(row_string.strip())


def main():
    grid = Grid()
    run = True

    while run:
        grid.update_timer()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                
            if event.type == pygame.MOUSEBUTTONDOWN and not grid.game_over and not grid.won and not grid.selecting_difficulty:
                pos = pygame.mouse.get_pos()
                clicked = grid.click(pos)
                if clicked:
                    grid.selected = clicked
                else:
                    grid.selected = None

            if event.type == pygame.KEYDOWN:
                # 1. State Listener: Difficulty Menu Controls
                if grid.selecting_difficulty:
                    if event.key == pygame.K_1: grid.generate_puzzle(30)   # Easy: 30 blank spaces
                    elif event.key == pygame.K_2: grid.generate_puzzle(40) # Medium: 40 blank spaces
                    elif event.key == pygame.K_3: grid.generate_puzzle(55) # Hard: 55 blank spaces
                    continue

                if grid.game_over or grid.won:
                    if event.key == pygame.K_r: # Allow resetting even if game over/won
                        grid.selecting_difficulty = True
                    continue  

                # 2. Undo / Redo Shortcuts
                if (event.mod & pygame.KMOD_CTRL or event.mod & pygame.KMOD_META): 
                    if event.key == pygame.K_z:
                        grid.undo()
                    elif event.key == pygame.K_y:
                        grid.redo()
                    continue

                # 3. Game Management Triggers
                if event.key == pygame.K_r:
                    grid.selecting_difficulty = True  # Pull up menu
                elif event.key == pygame.K_h:
                    grid.give_hint()                  # Inject singular hint
                elif event.key == pygame.K_SPACE:
                    grid.auto_solving = True  
                    grid.visual_solve(screen)

                # 4. Manual Matrix Controls
                elif event.key == pygame.K_1: grid.sketch_number(1)
                elif event.key == pygame.K_2: grid.sketch_number(2)
                elif event.key == pygame.K_3: grid.sketch_number(3)
                elif event.key == pygame.K_4: grid.sketch_number(4)
                elif event.key == pygame.K_5: grid.sketch_number(5)
                elif event.key == pygame.K_6: grid.sketch_number(6)
                elif event.key == pygame.K_7: grid.sketch_number(7)
                elif event.key == pygame.K_8: grid.sketch_number(8)
                elif event.key == pygame.K_9: grid.sketch_number(9)
                elif event.key in [pygame.K_DELETE, pygame.K_BACKSPACE]:
                    grid.clear_cell()
                elif event.key in [pygame.K_RETURN, pygame.K_KP_ENTER]:
                    grid.commit_number()

        redraw_window(screen, grid)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()