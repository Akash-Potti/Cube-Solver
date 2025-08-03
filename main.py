# filepath: d:\cube_solver\main.py
import os
import time
import pygame
import threading
import queue
import sqlite3
from joblib import Parallel, delayed
from cube import Cube
from solver import IDA_star, build_heuristic_db
from visualize import CubeVisualizer

# Configuration constants
MAX_MOVES = 6              # Maximum depth for heuristic database generation
NEW_HEURISTICS = False     # Whether to force regeneration of heuristic database
HEURISTIC_DB = 'heuristic.db'  # SQLite database file for storing heuristics
DIMENSION = 4          # Size of the Rubik's cube (2x2x2)
NUM_SHUFFLES = 6          # Number of random moves to shuffle the cube

def build_chunked_heuristic(start_state, actions, max_moves, cube_size, chunk_idx, chunk_size):
    """
    Compute heuristic values for a subset of possible cube states.
    This function is designed to run in parallel to speed up heuristic generation.
    
    Args:
        start_state: Initial cube state as string
        actions: List of all possible cube moves
        max_moves: Maximum depth to explore from this state
        cube_size: Dimension of the cube (n for nxnxn)
        chunk_idx: Index of this chunk for parallel processing
        chunk_size: Number of actions per chunk
    
    Returns:
        dict: Mapping of cube states to their minimum distance from solved state
    """
    heuristic = {}
    # Get the subset of actions assigned to this worker
    chunk_actions = actions[chunk_idx * chunk_size:(chunk_idx + 1) * chunk_size]
    
    for action in chunk_actions:
        # Create a new cube instance for each action
        cube = Cube(n=cube_size, state=start_state)
        
        # Apply the action to the cube
        if action[0] == 'h':
            cube.horizontal_twist(action[1], action[2])
        elif action[0] == 'v':
            cube.vertical_twist(action[1], action[2])
        elif action[0] == 's':
            cube.side_twist(action[1], action[2])
        
        # Get the new state and recursively build heuristics
        new_state = cube.stringify()
        heuristic.update(build_heuristic_db(new_state, actions, max_moves - 1, None, cube_size, db_file=None))
    
    return heuristic

def save_heuristics_to_db(heuristic_dict, db_file):
    """
    Save computed heuristic values to SQLite database.
    This is done in a single-threaded manner to avoid database conflicts.
    
    Args:
        heuristic_dict: Dictionary mapping cube states to distances
        db_file: Path to SQLite database file
    """
    with sqlite3.connect(db_file) as conn:
        cursor = conn.cursor()
        for state, distance in heuristic_dict.items():
            try:
                # Insert or update heuristic value for this state
                cursor.execute(
                    "INSERT OR REPLACE INTO heuristic (state, distance) VALUES (?, ?)",
                    (state, distance)
                )
            except sqlite3.Error as e:
                print(f"DB insert failed for state: {state} — {e}")
        conn.commit()

def solve_cube(solver, initial_state, cube_size, move_queue, done_event, timing_queue):
    """
    Run the cube solver in a separate thread to avoid blocking the visualization.
    
    Args:
        solver: IDA* solver instance
        initial_state: Starting cube state as string
        cube_size: Dimension of the cube
        move_queue: Queue to send solution moves to main thread
        done_event: Threading event to signal completion
        timing_queue: Queue to send solving time to main thread
    """
    start = time.time()
    # Run the actual solving algorithm
    moves = solver.run(initial_state, cube_size=cube_size)
    end = time.time()
    solve_time = end - start

    # Send each move to the main thread for visualization
    for move in moves:
        move_queue.put(move)
    
    # Signal end of moves with None
    move_queue.put(None)
    timing_queue.put(solve_time)
    done_event.set()

# Initialize Pygame for visualization
pygame.init()

# Create the cube and visualizer
cube = Cube(n=DIMENSION)
visualizer = CubeVisualizer(cube_size=DIMENSION, faces=cube.faces)

# Display initial solved cube state
print("Initial cube state (text):")
cube.show()
print("-----------")
print("Initial cube state (3D):")
visualizer.update_faces(cube.faces)
visualizer.draw()
pygame.time.wait(2000)  # Wait 2 seconds to view initial state

# Heuristic database loading/generation
start_time = time.time()

if os.path.exists(HEURISTIC_DB) and not NEW_HEURISTICS:
    # Load existing heuristic database
    print(f"Loading heuristic database from {HEURISTIC_DB}")
    h_db = {}  # Will be queried directly in IDA_star from the database
else:
    # Generate new heuristic database using parallel processing
    print(f"Generating new heuristic database with max_moves={MAX_MOVES} using parallel processing...")

    # Initialize SQLite database schema
    with sqlite3.connect(HEURISTIC_DB) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS heuristic (state TEXT PRIMARY KEY, distance INTEGER)")
        conn.commit()

    # Generate all possible cube actions (moves)
    actions = [(r, n, d) for r in ['h', 'v', 's'] for d in [0, 1] for n in range(cube.n)]
    state = cube.stringify()
    
    # Set up parallel processing
    num_cores = os.cpu_count()
    print(f"Spawning {num_cores} parallel workers...")
    chunk_size = len(actions) // num_cores + 1

    # Compute heuristics in parallel (no database writes in workers to avoid conflicts)
    results = Parallel(n_jobs=-1)(
        delayed(build_chunked_heuristic)(state, actions, MAX_MOVES, cube.n, i, chunk_size)
        for i in range(num_cores)
    )

    # Merge results from all parallel workers
    h_db = {}
    for partial in results:
        h_db.update(partial)

    # Save all heuristics to database in a single-threaded operation
    print(f"Writing {len(h_db)} entries to SQLite...")
    save_heuristics_to_db(h_db, HEURISTIC_DB)
    print(f"Heuristic DB saved to {HEURISTIC_DB}.")

print(f"Heuristic generation/load time: {time.time() - start_time:.2f}s")

# Shuffle the cube to create a puzzle to solve
print("\n=== Shuffled Cube State (text) ===")
shuffle_sequence = cube.shuffle(l_rot=NUM_SHUFFLES, u_rot=NUM_SHUFFLES)
cube.show()
print("----------")
print("Shuffled cube state (3D):")
visualizer.update_faces(cube.faces)
visualizer.draw()
pygame.time.wait(2000)  # Wait 2 seconds to view shuffled state

# Set up the solver and threading components
solver = IDA_star({}, max_depth=15, db_file=HEURISTIC_DB)
move_queue = queue.Queue()      # For communication between solver and visualization
timing_queue = queue.Queue()    # For getting solve time from solver thread
done_event = threading.Event()  # To signal when solving is complete

# Start the solver in a separate thread
solver_thread = threading.Thread(
    target=solve_cube,
    args=(solver, cube.stringify(), cube.n, move_queue, done_event, timing_queue)
)
solver_thread.start()

print("\n=== Solving Process ===")
move_count = 0
running = True          # Main loop control
solving = True          # Whether we're still receiving moves
solution_moves = []     # Store all moves for final display

# Main visualization loop - processes moves as they come from solver
while running:
    # Handle Pygame events (like closing the window)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            pygame.quit()
            exit()

    # Redraw the cube
    visualizer.draw()

    try:
        # Check for new moves from the solver (non-blocking)
        move = move_queue.get_nowait()
        
        if move is None:
            # None signals end of solution
            solving = False
            continue

        # Apply and visualize the move
        solution_moves.append(move)
        move_count += 1
        print(f"\nMove {move_count}: {cube._move_to_notation(move)}")

        # Apply the move to the cube
        if move[0] == 'h':
            cube.horizontal_twist(move[1], move[2])
        elif move[0] == 'v':
            cube.vertical_twist(move[1], move[2])
        elif move[0] == 's':
            cube.side_twist(move[1], move[2])

        # Show updated state
        cube.show()
        visualizer.update_faces(cube.faces)
        visualizer.draw()
        pygame.time.wait(500)  # Pause between moves for visualization

    except queue.Empty:
        # No new moves available
        if not solver_thread.is_alive():
            solving = False
        pygame.time.wait(16)  # Small delay to prevent busy waiting

    if not solving:
        break

# Wait for solver thread to complete
solver_thread.join()

# Display final results and statistics
actual_solve_time = timing_queue.get()
total_runtime = time.time() - start_time

print(f"\nActual solving time : {actual_solve_time:.2f} seconds")

# Convert moves to human-readable notation
solution_notation = [cube._move_to_notation(m) for m in solution_moves if cube._move_to_notation(m)]
print("Solution moves (notation):", ' '.join(solution_notation))

if move_count > 0:
    # Display final solved state
    print("\n=== Final Solved Cube State (text) ===")
    cube.show()
    print("Final solved cube state (3D):")
    visualizer.update_faces(cube.faces)
    visualizer.draw()
    print("Cube solved:", cube.solved())
else:
    print("No solution found.")

# Keep the visualization window open for user
visualizer.run()
pygame.quit()