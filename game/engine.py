"""
Server-side Block Blast game engine for replay validation.
Must match client-side logic exactly.
"""
import random
from typing import List, Dict, Tuple, Optional


class BlockPiece:
    """Represents a block piece with shape"""
    
    def __init__(self, shape: List[List[int]], piece_id: int):
        self.shape = shape
        self.piece_id = piece_id
        self.width = len(shape[0]) if shape else 0
        self.height = len(shape)
    
    def rotate(self, times: int = 1) -> 'BlockPiece':
        """Rotate piece 90 degrees clockwise"""
        shape = self.shape
        for _ in range(times % 4):
            shape = [list(row) for row in zip(*shape[::-1])]
        return BlockPiece(shape, self.piece_id)
    
    def get_cells(self) -> List[Tuple[int, int]]:
        """Get list of filled cells"""
        cells = []
        for y, row in enumerate(self.shape):
            for x, cell in enumerate(row):
                if cell:
                    cells.append((x, y))
        return cells


# Block piece templates
PIECE_TEMPLATES = [
    # Single block
    [[1]],
    
    # 2x1 blocks
    [[1, 1]],
    [[1],
     [1]],
    
    # 3x1 blocks
    [[1, 1, 1]],
    [[1],
     [1],
     [1]],
    
    # L shapes
    [[1, 0],
     [1, 1]],
    [[0, 1],
     [1, 1]],
    [[1, 1],
     [1, 0]],
    [[1, 1],
     [0, 1]],
    
    # T shapes
    [[1, 1, 1],
     [0, 1, 0]],
    [[0, 1],
     [1, 1],
     [0, 1]],
    
    # Squares
    [[1, 1],
     [1, 1]],
    [[1, 1, 1],
     [1, 1, 1]],
    
    # Long L shapes
    [[1, 0, 0],
     [1, 0, 0],
     [1, 1, 1]],
    [[0, 0, 1],
     [0, 0, 1],
     [1, 1, 1]],
]


class GameEngine:
    """Server-side game engine for validation"""
    
    GRID_SIZE = 8
    PIECES_PER_ROUND = 3
    
    def __init__(self, seed: int):
        self.seed = seed
        self.rng = random.Random(seed)
        self.grid = [[0 for _ in range(self.GRID_SIZE)] for _ in range(self.GRID_SIZE)]
        self.score = 0
        self.lines_cleared = 0
        self.combo_max = 0
        self.current_combo = 0
        self.moves_count = 0
        self.available_pieces = []
        self.piece_index = 0
        self._generate_pieces()
    
    def _generate_pieces(self):
        """Generate next set of pieces"""
        self.available_pieces = []
        for i in range(self.PIECES_PER_ROUND):
            template = self.rng.choice(PIECE_TEMPLATES)
            piece_id = self.piece_index
            self.piece_index += 1
            self.available_pieces.append(BlockPiece(template, piece_id))
    
    def can_place_piece(self, piece: BlockPiece, x: int, y: int) -> bool:
        """Check if piece can be placed at position"""
        cells = piece.get_cells()
        for dx, dy in cells:
            grid_x = x + dx
            grid_y = y + dy
            
            # Check bounds
            if grid_x < 0 or grid_x >= self.GRID_SIZE or grid_y < 0 or grid_y >= self.GRID_SIZE:
                return False
            
            # Check collision
            if self.grid[grid_y][grid_x] != 0:
                return False
        
        return True
    
    def place_piece(self, piece: BlockPiece, x: int, y: int) -> bool:
        """Place piece on grid and update score"""
        if not self.can_place_piece(piece, x, y):
            return False
        
        # Place piece
        cells = piece.get_cells()
        for dx, dy in cells:
            self.grid[y + dy][x + dx] = 1
        
        self.moves_count += 1
        
        # Check for line clears
        lines = self._check_and_clear_lines()
        
        if lines > 0:
            self.lines_cleared += lines
            self.current_combo += 1
            self.combo_max = max(self.combo_max, self.current_combo)
            
            # Score calculation
            base_score = lines * 10
            combo_bonus = self.current_combo * 5
            self.score += base_score + combo_bonus
        else:
            self.current_combo = 0
        
        # Base placement score
        self.score += len(cells)
        
        # Remove used piece
        self.available_pieces = [p for p in self.available_pieces if p.piece_id != piece.piece_id]
        
        # Generate new pieces if all used
        if not self.available_pieces:
            self._generate_pieces()
        
        return True
    
    def _check_and_clear_lines(self) -> int:
        """Check and clear full lines, return count"""
        lines_cleared = 0
        
        # Check rows
        rows_to_clear = []
        for y in range(self.GRID_SIZE):
            if all(self.grid[y][x] != 0 for x in range(self.GRID_SIZE)):
                rows_to_clear.append(y)
        
        # Check columns
        cols_to_clear = []
        for x in range(self.GRID_SIZE):
            if all(self.grid[y][x] != 0 for y in range(self.GRID_SIZE)):
                cols_to_clear.append(x)
        
        # Clear rows
        for y in rows_to_clear:
            for x in range(self.GRID_SIZE):
                self.grid[y][x] = 0
            lines_cleared += 1
        
        # Clear columns
        for x in cols_to_clear:
            for y in range(self.GRID_SIZE):
                self.grid[y][x] = 0
            lines_cleared += 1
        
        return lines_cleared
    
    def is_game_over(self) -> bool:
        """Check if any piece can be placed"""
        for piece in self.available_pieces:
            for rotation in range(4):
                rotated = piece.rotate(rotation)
                for y in range(self.GRID_SIZE):
                    for x in range(self.GRID_SIZE):
                        if self.can_place_piece(rotated, x, y):
                            return False
        return True
    
    def apply_move(self, move: Dict) -> bool:
        """Apply a single move"""
        piece_id = move.get('piece_id')
        rotation = move.get('rotation', 0)
        x = move.get('x')
        y = move.get('y')
        
        # Find piece
        piece = None
        for p in self.available_pieces:
            if p.piece_id == piece_id:
                piece = p
                break
        
        if not piece:
            return False
        
        # Rotate
        rotated_piece = piece.rotate(rotation)
        
        # Place
        return self.place_piece(rotated_piece, x, y)
    
    def replay(self, moves: List[Dict]) -> Dict:
        """Replay entire game and return results"""
        for move in moves:
            if not self.apply_move(move):
                return {
                    'valid': False,
                    'error': 'Invalid move',
                    'score': 0
                }
        
        return {
            'valid': True,
            'score': self.score,
            'lines_cleared': self.lines_cleared,
            'combo_max': self.combo_max,
            'moves_count': self.moves_count
        }


def validate_game(seed: int, moves: List[Dict], claimed_score: int, 
                  duration_ms: int) -> Tuple[bool, Optional[Dict]]:
    """
    Validate a game by replaying it.
    Returns (is_valid, result_data)
    """
    # Basic validation
    if duration_ms < 10000:  # Minimum 10 seconds
        return False, {'error': 'Duration too short'}
    
    if claimed_score > 100000:  # Theoretical max
        return False, {'error': 'Score too high'}
    
    if not moves:
        return False, {'error': 'No moves provided'}
    
    # Replay game
    engine = GameEngine(seed)
    result = engine.replay(moves)
    
    if not result['valid']:
        return False, result
    
    # Check score match
    if result['score'] != claimed_score:
        return False, {
            'error': 'Score mismatch',
            'expected': result['score'],
            'got': claimed_score
        }
    
    return True, result
