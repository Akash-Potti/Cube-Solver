import random

class Cube:
    """
    Represents an n×n×n Rubik's Cube with complete state management and move operations.
    
    This class handles cube initialization, state representation, move execution,
    and validation. It supports cubes of any size (2×2×2, 3×3×3, etc.) and provides
    both internal move representation and standard notation conversion.
    """
    
    def __init__(self, n=3, colours=['w', 'o', 'g', 'r', 'b', 'y'], state=None):
        """
        Initialize the Rubik's Cube.
        
        Args:
            n: Size of the cube (default 3 for 3×3×3)
            colours: List of face colors [white, orange, green, red, blue, yellow]
            state: Optional string representing cube state for reconstruction
        """
        self.n = n  # Cube dimension (n×n×n)
        self.colours = colours  # Available colors for the cube
        
        # Map numeric face indices to standard notation letters
        self.face_map = {0: 'U', 1: 'L', 2: 'F', 3: 'R', 4: 'B', 5: 'D'}
        
        # Map lowercase colors to uppercase for display
        self.color_map = {'w': 'W', 'o': 'O', 'g': 'G', 'r': 'R', 'b': 'B', 'y': 'Y'}
        
        # Store the solved state color configuration for each face
        self.initial_colors = {'U': 'w', 'D': 'y', 'L': 'o', 'F': 'g', 'R': 'r', 'B': 'b'}
        
        # Initialize cube state - either from scratch or from provided state string
        if state is None:
            self.faces = self._initialize_faces()
        else:
            self._initialize_from_state(state)
            
        # Create adjacency map for face rotation logic
        self.adjacent_map = self._init_adjacent_map()

    def _initialize_faces(self):
        """
        Create a solved cube with each face having uniform color.
        
        Returns:
            dict: Mapping of face names to 2D color grids
        """
        # Map face names to their corresponding colors in solved state
        colors = {
            'U': self.colours[0],  # Up face - White
            'L': self.colours[1],  # Left face - Orange
            'F': self.colours[2],  # Front face - Green
            'R': self.colours[3],  # Right face - Red
            'B': self.colours[4],  # Back face - Blue
            'D': self.colours[5],  # Down face - Yellow
        }
        
        # Create n×n grid for each face with uniform color
        return {
            face: [[colors[face] for _ in range(self.n)] for _ in range(self.n)]
            for face in colors
        }

    def _initialize_from_state(self, state):
        """
        Reconstruct cube from a serialized state string.
        
        Args:
            state: String of length 6×n×n representing all face colors
            
        Raises:
            ValueError: If state string length doesn't match expected cube size
        """
        expected_length = 6 * self.n * self.n
        if len(state) != expected_length:
            raise ValueError(f"Invalid state length: expected {expected_length}, got {len(state)}")
        
        self.faces = {}
        faces = ['U', 'L', 'F', 'R', 'B', 'D']  # Face order for state string
        state_idx = 0
        
        # Parse state string into 2D face grids
        for face in faces:
            face_grid = []
            for _ in range(self.n):
                row = []
                for _ in range(self.n):
                    row.append(state[state_idx])
                    state_idx += 1
                face_grid.append(row)
            self.faces[face] = face_grid
            
        # Extract unique colors from the state
        self.colours = list(set(state))

    def reset(self):
        """
        Reset the cube to its initial solved state.
        """
        self.faces = self._initialize_faces()

    def solved(self):
        """
        Check if the cube is in a solved state.
        
        A cube is solved when each face has uniform color (doesn't need to match
        the original orientation, just needs to be monochromatic per face).
        
        Returns:
            bool: True if cube is solved, False otherwise
        """
        for face in self.faces:
            # Get the color of the first square on this face
            color = self.faces[face][0][0]
            
            # Check if all squares on this face match that color
            for row in self.faces[face]:
                if any(c != color for c in row):
                    return False
        return True

    def stringify(self):
        """
        Serialize the cube state into a compact string representation.
        
        Returns:
            str: String of length 6×n×n containing all face colors in order
        """
        result = ''
        # Iterate through faces in the predefined order
        for face_idx in range(6):
            face = self.face_map[face_idx]
            # Concatenate all rows of the face
            for row in self.faces[face]:
                result += ''.join(row)
        return result

    def show(self):
        """
        Display the cube in a human-readable unfolded format.
        
        Shows the cube as a cross pattern:
              U U U
              U U U  
              U U U
        L L L F F F R R R B B B
        L L L F F F R R R B B B
        L L L F F F R R R B B B
              D D D
              D D D
              D D D
        """
        # Calculate spacing for proper alignment
        spacing = ' ' * (len(str(self.faces['U'][0])) + 2)
        
        # Top face (U) with proper indentation
        l1 = '\n'.join(spacing + str(row) for row in self.faces['U'])
        
        # Middle row: Left, Front, Right, Back faces side by side
        l2 = '\n'.join('  '.join(str(self.faces[face][j]) for face in ['L', 'F', 'R', 'B']) for j in range(self.n))
        
        # Bottom face (D) with proper indentation
        l3 = '\n'.join(spacing + str(row) for row in self.faces['D'])
        
        print(f'{l1}\n\n{l2}\n\n{l3}')

    def _move_to_notation(self, move):
        """
        Convert internal move representation to standard Rubik's Cube notation.
        
        Args:
            move: Tuple (type, index, direction) representing internal move
                  - type: 'h' (horizontal), 'v' (vertical), 's' (side)
                  - index: which layer to rotate (0 to n-1)
                  - direction: 0 or 1 for rotation direction
        
        Returns:
            str: Standard notation (e.g., 'U', 'U\'', 'F2') or empty string
        """
        move_type, idx, direction = move
        
        # Map move types and indices to face names
        face_map = {
            'h': {0: 'U', self.n - 1: 'D'},        # Horizontal: top and bottom
            'v': {0: 'L', self.n - 1: 'R'},        # Vertical: left and right  
            's': {0: 'B', self.n - 1: 'F'}         # Side: back and front
        }
        
        # Handle middle layer moves (only for cubes larger than 2×2×2)
        if idx not in [0, self.n - 1]:
            if self.n == 2:
                return ''  # No middle layers in 2×2×2
            # Return middle layer notation (E, M, S for slice moves)
            layer_names = {'h': 'E', 'v': 'M', 's': 'S'}
            return f"{layer_names[move_type]}{'' if direction == 1 else '\''}"
        
        # Get face name for outer layer moves
        face = face_map[move_type].get(idx, '')
        if not face:
            return ''
            
        # Add direction modifier (prime for counterclockwise)
        return f"{face}{'' if direction == 1 else '\''}"

    def shuffle(self, l_rot=5, u_rot=100):
        """
        Randomize the cube with a sequence of valid moves.
        
        Args:
            l_rot: Minimum number of moves to perform
            u_rot: Maximum number of moves to perform
            
        Returns:
            list: Sequence of moves in standard notation
        """
        # Generate random number of moves within specified range
        moves = random.randint(l_rot, u_rot)
        
        # Generate all possible internal move representations
        actions = [(r, n, d) for r in ['h', 'v', 's'] for d in [0, 1] for n in range(self.n)]
        
        move_sequence = []
        last_move = None
        
        # Generate random moves while avoiding immediate reversals
        while len(move_sequence) < moves:
            move = random.choice(actions)
            
            # Skip moves that would immediately undo the previous move
            if last_move and move[0] == last_move[0] and move[1] == last_move[1] and move[2] != last_move[2]:
                continue
                
            move_sequence.append(move)
            
            # Apply the move to the cube
            if move[0] == 'h':
                self.horizontal_twist(move[1], move[2])
            elif move[0] == 'v':
                self.vertical_twist(move[1], move[2])
            elif move[0] == 's':
                self.side_twist(move[1], move[2])
                
            last_move = move
        
        # Convert to standard notation and display
        notation_sequence = [self._move_to_notation(move) for move in move_sequence if self._move_to_notation(move)]
        print("Shuffle sequence:", ' '.join(notation_sequence))
        return notation_sequence

    def _init_adjacent_map(self):
        """
        Define adjacency relationships for face rotations.
        
        When a face is rotated, the adjacent edges must also move.
        This map defines which faces are adjacent to each face and how
        their edges should be rotated together.
        
        Returns:
            dict: Mapping of face names to lists of adjacent face information
                  Each entry: (face_name, row_or_col, index, reverse_flag)
        """
        return {
            # Up face: affects top rows/edges of Back, Right, Front, Left (in that order)
            'U': [('B', 'row', 0, True), ('R', 'row', 0, False), ('F', 'row', 0, False), ('L', 'row', 0, True)],
            
            # Down face: affects bottom rows/edges of Front, Right, Back, Left (in that order)
            'D': [('F', 'row', -1, False), ('R', 'row', -1, False), ('B', 'row', -1, True), ('L', 'row', -1, True)],
            
            # Front face: affects bottom of Up, right edge of Right, top of Down, left edge of Left
            'F': [('U', 'row', -1, False), ('R', 'col', 0, False), ('D', 'row', 0, False), ('L', 'col', -1, True)],
            
            # Back face: affects top of Up, left edge of Left, bottom of Down, right edge of Right  
            'B': [('U', 'row', 0, True), ('L', 'col', 0, False), ('D', 'row', -1, True), ('R', 'col', -1, True)],
            
            # Left face: affects left edge of Up, left edge of Front, left edge of Down, right edge of Back
            'L': [('U', 'col', 0, False), ('F', 'col', 0, False), ('D', 'col', 0, False), ('B', 'col', -1, True)],
            
            # Right face: affects right edge of Up, left edge of Back, right edge of Down, right edge of Front
            'R': [('U', 'col', -1, False), ('B', 'col', 0, True), ('D', 'col', -1, False), ('F', 'col', -1, False)],
        }

    def rotate_face(self, face, clockwise=True):
        """
        Rotate a face 90 degrees and update all adjacent edges.
        
        Args:
            face: Face name ('U', 'D', 'L', 'R', 'F', 'B')
            clockwise: True for clockwise rotation, False for counterclockwise
        """
        # Rotate the face itself (2D matrix rotation)
        face_grid = self.faces[face]
        if clockwise:
            # Clockwise: transpose then reverse each row
            self.faces[face] = [list(row) for row in zip(*face_grid[::-1])]
        else:
            # Counterclockwise: transpose then reverse row order
            self.faces[face] = [list(row) for row in zip(*face_grid)][::-1]

        # Get adjacent face information for this face
        adj = self.adjacent_map[face]
        slices = []
        
        # Extract the current state of all adjacent edges
        for face_name, rc, idx, rev in adj:
            data = self._get_slice(self.faces[face_name], rc, idx)
            # Reverse slice if specified by adjacency rules
            slices.append(data[::-1] if rev else data)

        # Rotate the adjacent edges
        if not clockwise:
            # Counterclockwise: shift slices backward
            slices = slices[-1:] + slices[:-1]
        else:
            # Clockwise: shift slices forward
            slices = slices[1:] + slices[:1]

        # Apply the rotated slices back to their faces
        for (face_name, rc, idx, rev), data in zip(adj, slices):
            self._set_slice(self.faces[face_name], rc, idx, data[::-1] if rev else data)

    def _get_slice(self, face, rc, idx):
        """
        Extract a row or column slice from a face.
        
        Args:
            face: 2D list representing a face
            rc: 'row' or 'col' to specify slice type
            idx: Index of the row/column (negative indices count from end)
            
        Returns:
            list: Copy of the specified row or column
        """
        if rc == 'row':
            return face[idx][:]  # Copy of the row
        elif rc == 'col':
            return [row[idx] for row in face]  # Extract column

    def _set_slice(self, face, rc, idx, data):
        """
        Set a row or column slice on a face.
        
        Args:
            face: 2D list representing a face
            rc: 'row' or 'col' to specify slice type  
            idx: Index of the row/column (negative indices count from end)
            data: List of values to set in the slice
        """
        if rc == 'row':
            face[idx] = data  # Replace entire row
        elif rc == 'col':
            # Replace column values one by one
            for i in range(self.n):
                face[i][idx] = data[i]

    def horizontal_twist(self, row, direction):
        """
        Perform a horizontal layer rotation (affects U and D faces).
        
        Args:
            row: Which horizontal layer to rotate (0=top, n-1=bottom)
            direction: 0 for left rotation, 1 for right rotation
        """
        if row >= self.n:
            print(f'ERROR - desired row outside of cube range. Please select a row between 0-{self.n-1}')
            return
            
        # Rotate the corresponding face if it's an outer layer
        if row == 0:
            self.rotate_face('U', clockwise=(direction == 1))
        elif row == self.n - 1:
            self.rotate_face('D', clockwise=(direction == 1))
        else:
            # Middle layer rotation: only move the horizontal ring
            faces = ['L', 'F', 'R', 'B']  # Order matters for proper rotation
            slices = [self._get_slice(self.faces[f], 'row', row) for f in faces]
            
            if direction == 0:  # Left rotation
                slices = slices[1:] + slices[:1]  # Shift forward
            else:  # Right rotation  
                slices = slices[-1:] + slices[:-1]  # Shift backward
                
            # Apply rotated slices back to faces
            for f, slice in zip(faces, slices):
                self._set_slice(self.faces[f], 'row', row, slice)

    def vertical_twist(self, column, direction):
        """
        Perform a vertical layer rotation (affects L and R faces).
        
        Args:
            column: Which vertical layer to rotate (0=left, n-1=right)
            direction: 0 for down rotation, 1 for up rotation
        """
        if column >= self.n:
            print(f'ERROR - desired column outside of cube range. Please select a column between 0-{self.n-1}')
            return
            
        # Rotate the corresponding face if it's an outer layer
        if column == 0:
            self.rotate_face('L', clockwise=(direction == 1))
        elif column == self.n - 1:
            self.rotate_face('R', clockwise=(direction == 1))
        else:
            # Middle layer rotation: move the vertical ring
            faces = ['U', 'F', 'D', 'B']  # Order matters for proper rotation
            slices = []
            
            # Extract slices with proper orientation handling
            for f in faces:
                data = self._get_slice(self.faces[f], 'col', column)
                # Back and Down faces need reversal due to orientation
                if f == 'B':
                    data = data[::-1]
                elif f == 'D':
                    data = data[::-1]
                slices.append(data)
                
            if direction == 0:  # Down rotation
                slices = slices[2:] + slices[:2]  # Shift by 2 positions
            else:  # Up rotation
                slices = slices[-2:] + slices[:-2]  # Shift backward by 2
                
            # Apply rotated slices back with proper orientation
            for f, slice in zip(faces, slices):
                if f == 'B' or f == 'D':
                    slice = slice[::-1]  # Reverse for proper orientation
                self._set_slice(self.faces[f], 'col', column, slice)

    def side_twist(self, column, direction):
        """
        Perform a side layer rotation (affects F and B faces).
        
        Args:
            column: Which side layer to rotate (0=back, n-1=front)
            direction: 0 for down rotation, 1 for up rotation
        """
        if column >= self.n:
            print(f'ERROR - desired column outside of cube range. Please select a column between 0-{self.n-1}')
            return
            
        # Rotate the corresponding face if it's an outer layer
        if column == 0:
            self.rotate_face('B', clockwise=(direction == 1))
        elif column == self.n - 1:
            self.rotate_face('F', clockwise=(direction == 1))
        else:
            # Middle layer rotation: move the side ring
            faces = ['U', 'L', 'D', 'R']  # Order matters for proper rotation
            slices = []
            
            # Extract slices with complex indexing due to orientation differences
            for f in faces:
                # L and R use columns, U and D use rows (but mirrored)
                data = self._get_slice(self.faces[f], 'col' if f in ['L', 'R'] else 'row', 
                                     column if f in ['L', 'R'] else -column-1)
                # Right and Down faces need reversal due to orientation
                if f == 'R' or f == 'D':
                    data = data[::-1]
                slices.append(data)
                
            if direction == 0:  # Down rotation
                slices = slices[2:] + slices[:2]  # Shift by 2 positions
            else:  # Up rotation
                slices = slices[-2:] + slices[:-2]  # Shift backward by 2
                
            # Apply rotated slices back with proper orientation
            for f, slice in zip(faces, slices):
                if f == 'R' or f == 'D':
                    slice = slice[::-1]  # Reverse for proper orientation
                self._set_slice(self.faces[f], 'col' if f in ['L', 'R'] else 'row',
                              column if f in ['L', 'R'] else -column-1, slice)

    def scramble(self, num_moves=20):
        """
        Legacy scramble method using standard notation moves.
        
        This method is kept for compatibility but shuffle() is preferred
        as it uses the internal move system and avoids immediate reversals.
        
        Args:
            num_moves: Number of random moves to apply
            
        Returns:
            list: Sequence of moves in standard notation
        """
        moves = ['U', 'D', 'F', 'B', 'L', 'R']  # Basic face rotations
        modifiers = ['', '\'', '2']  # No modifier, prime, double turn
        scramble_seq = []
        last_move = ''
        
        for _ in range(num_moves):
            # Choose a random move, avoiding consecutive identical moves
            move = random.choice(moves)
            while last_move and move == last_move[0]:
                move = random.choice(moves)
                
            # Add random modifier
            mod = random.choice(modifiers)
            full_move = move + mod
            scramble_seq.append(full_move)
            last_move = full_move
            
            # Apply the move using standard notation
            self._apply_move(full_move)
            
        print("Scramble sequence:", ' '.join(scramble_seq))
        return scramble_seq

    def _apply_move(self, move):
        """
        Apply a move specified in standard Rubik's Cube notation.
        
        Args:
            move: String like 'U', 'U\'', 'U2', 'F', 'R\'', etc.
        """
        face = move[0]  # Extract face letter
        
        if move.endswith('2'):
            # Double turn: rotate twice in same direction
            self.rotate_face(face, clockwise=True)
            self.rotate_face(face, clockwise=True)
        elif move.endswith('\''):
            # Prime (counterclockwise) turn
            self.rotate_face(face, clockwise=False)
        else:
            # Normal (clockwise) turn
            self.rotate_face(face, clockwise=True)