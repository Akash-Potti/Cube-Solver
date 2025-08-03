import sqlite3
import random
from tqdm import tqdm
from collections import defaultdict
from copy import deepcopy

from cube import Cube

def build_heuristic_db(state, actions, max_moves=20, heuristic=None, cube_size=3, db_file=None):
    """
    Build a heuristic database using BFS up to max_moves. Writes to SQLite if db_file is given.
    
    This function performs a breadth-first search from the given state to compute
    the minimum number of moves needed to reach each reachable state. This creates
    an admissible heuristic for the A* search algorithm.
    
    Args:
        state: Starting cube state as string
        actions: List of all possible cube moves
        max_moves: Maximum depth to explore (limits database size)
        heuristic: Existing heuristic dictionary to update (optional)
        cube_size: Dimension of the cube (n for nxnxn)
        db_file: SQLite database file path for persistent storage (optional)
    
    Returns:
        dict: Mapping of cube states to their minimum distance from start state
    """
    if heuristic is None:
        heuristic = {state: 0}

    visited = set([state])  # Track visited states to avoid cycles
    queue = [(state, 0, None)]  # BFS queue: (state, depth, last_move)
    cube = Cube(n=cube_size, state=state)
    
    # Progress tracking
    pbar = tqdm(desc="Heuristic DB", unit="states", mininterval=1.0)
    count = 0
    update_interval = 1000
    batch = []  # For batched database writes
    batch_size = 1000

    # Initialize database connection if needed
    conn, cursor = None, None
    if db_file:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()

    try:
        # Breadth-first search to build heuristic values
        while queue:
            current_state, depth, last_move = queue.pop(0)
            
            # Stop expanding at maximum depth to control database size
            if depth >= max_moves:
                continue

            # Update progress counter
            count += 1
            if count % update_interval == 0:
                pbar.update(update_interval)

            # Create cube instance for the current state
            cube = Cube(n=cube_size, state=current_state)

            # Try all possible moves from current state
            for a in actions:
                # Pruning: avoid undoing the previous move (reduces search space)
                if last_move and a[0] == last_move[0] and a[1] == last_move[1] and a[2] != last_move[2]:
                    continue

                # Apply the move to the cube
                if a[0] == 'h':
                    cube.horizontal_twist(a[1], a[2])
                elif a[0] == 'v':
                    cube.vertical_twist(a[1], a[2])
                elif a[0] == 's':
                    cube.side_twist(a[1], a[2])

                new_state = cube.stringify()

                # If this is a new state, record its distance and add to queue
                if new_state not in visited:
                    visited.add(new_state)
                    heuristic[new_state] = depth + 1
                    queue.append((new_state, depth + 1, a))
                    
                    # Add to database batch if using persistent storage
                    if db_file:
                        batch.append((new_state, depth + 1))

                # Undo the move to restore cube state for next iteration
                if a[0] == 'h':
                    cube.horizontal_twist(a[1], 1 - a[2])
                elif a[0] == 'v':
                    cube.vertical_twist(a[1], 1 - a[2])
                elif a[0] == 's':
                    cube.side_twist(a[1], 1 - a[2])

            # Write batch to database when it reaches the specified size
            if db_file and len(batch) >= batch_size:
                cursor.executemany(
                    "INSERT OR REPLACE INTO heuristic (state, distance) VALUES (?, ?)", batch
                )
                conn.commit()
                batch = []

        # Write any remaining entries in the final batch
        if db_file and batch:
            cursor.executemany("INSERT OR REPLACE INTO heuristic (state, distance) VALUES (?, ?)", batch)
            conn.commit()

    finally:
        # Clean up progress bar and database connection
        pbar.update(count % update_interval)
        pbar.close()
        if conn:
            conn.close()

    print(f"✅ Processed {count} states, stored {len(heuristic)} unique states")
    return heuristic


class IDA_star:
    """
    Iterative Deepening A* search algorithm for solving Rubik's cube.
    
    IDA* combines the space efficiency of iterative deepening with the
    optimality guarantees of A* search. It repeatedly performs depth-limited
    searches with increasing cost thresholds until a solution is found.
    """
    
    def __init__(self, h=None, max_depth=15, db_file=None):
        """
        Initialize the IDA* solver.
        
        Args:
            h: Precomputed heuristic dictionary (optional)
            max_depth: Maximum search depth before giving up
            db_file: SQLite database file for heuristic lookup (optional)
        """
        self.heuristic = h or {}  # In-memory heuristic cache
        self.max_depth = max_depth  # Search depth limit
        self.db_file = db_file  # Database for persistent heuristic storage
        self.threshold = None  # Current cost threshold for IDA*
        self.visited = None  # Set of visited states in current iteration
        self.path = None  # Current solution path being constructed

    def get_heuristic(self, state):
        """
        Get heuristic value for a cube state.
        
        Tries in-memory cache first, then database, then returns max_depth
        as a fallback (admissible but not very informative).
        
        Args:
            state: Cube state as string
            
        Returns:
            int: Estimated minimum moves to solve from this state
        """
        # Check in-memory cache first (fastest)
        if state in self.heuristic:
            return self.heuristic[state]

        # Query database if available
        if self.db_file:
            try:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT distance FROM heuristic WHERE state = ?", (state,))
                    result = cursor.fetchone()
                    return result[0] if result else self.max_depth
            except Exception as e:
                print(f"SQLite error: {e}")
                return self.max_depth

        # Fallback heuristic (admissible but uninformative)
        return self.max_depth

    def search(self, state, g_score, actions, bound, last_move=None, cube_size=3):
        """
        Recursive depth-limited search function for IDA*.
        
        Args:
            state: Current cube state as string
            g_score: Cost from start to current state (depth)
            actions: List of all possible moves
            bound: Current cost threshold (don't exceed this)
            last_move: Previous move (for pruning opposite moves)
            cube_size: Dimension of the cube
            
        Returns:
            True: Solution found (path stored in self.path)
            False: No solution within bound from this state
            int: Minimum cost that exceeds bound (for next iteration)
        """
        cube = Cube(n=cube_size, state=state)

        # Goal test: check if cube is solved
        if cube.solved():
            return True

        # Calculate f-score (g + h) for A* cost estimation
        h_score = self.get_heuristic(state)
        f_score = g_score + h_score

        # Prune if estimated cost exceeds current threshold
        if f_score > bound:
            return f_score

        # Avoid revisiting states within this iteration (cycle detection)
        if state in self.visited:
            return False

        # Mark state as visited and initialize minimum next bound
        self.visited.add(state)
        min_next_bound = float('inf')

        # Try all possible moves from current state
        for a in actions:
            # Pruning: don't undo the previous move (reduces branching factor)
            if last_move and a[0] == last_move[0] and a[1] == last_move[1] and a[2] != last_move[2]:
                continue

            # Apply the move to get next state
            if a[0] == 'h':
                cube.horizontal_twist(a[1], a[2])
            elif a[0] == 'v':
                cube.vertical_twist(a[1], a[2])
            elif a[0] == 's':
                cube.side_twist(a[1], a[2])

            new_state = cube.stringify()
            self.path.append(a)  # Add move to current solution path

            # Recursively search from the new state
            result = self.search(new_state, g_score + 1, actions, bound, a, cube_size)
            
            if result is True:
                return True  # Solution found!
            if result is not False:
                # Update minimum bound for next iteration
                min_next_bound = min(min_next_bound, result)

            # Backtrack: remove move from path
            self.path.pop()

            # Undo the move to restore cube state
            if a[0] == 'h':
                cube.horizontal_twist(a[1], 1 - a[2])
            elif a[0] == 'v':
                cube.vertical_twist(a[1], 1 - a[2])
            elif a[0] == 's':
                cube.side_twist(a[1], 1 - a[2])

        return min_next_bound

    def run(self, state, cube_size=3, timeout=300):
        """
        Run the IDA* search algorithm to solve the cube.
        
        Performs iterative deepening by increasing the cost threshold
        until a solution is found or timeout is reached.
        
        Args:
            state: Initial cube state as string
            cube_size: Dimension of the cube (n for nxnxn)
            timeout: Maximum time to search in seconds
            
        Returns:
            list: Sequence of moves to solve the cube, or empty list if no solution
        """
        import time
        start_time = time.time()
        
        # Initialize threshold with heuristic estimate from start state
        self.threshold = self.get_heuristic(state)
        
        # Generate all possible cube moves
        actions = [(r, n, d) for r in ['h', 'v', 's'] for d in [0, 1] for n in range(cube_size)]

        # Iterative deepening loop
        while True:
            # Check for timeout
            if time.time() - start_time > timeout:
                print("⏰ Timeout reached, no solution found.")
                return []

            print(f"🔍 Searching with threshold: {self.threshold}")
            
            # Reset state for this iteration
            self.visited = set()
            self.path = []

            # Perform depth-limited search with current threshold
            result = self.search(state, 0, actions, self.threshold, cube_size=cube_size)

            if result is True:
                # Solution found! Return the path
                return self.path
            if result is False or result == float('inf'):
                # No solution exists
                return []

            # Increase threshold for next iteration
            self.threshold = result