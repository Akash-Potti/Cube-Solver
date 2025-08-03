# Rubik's Cube Solver

A comprehensive 3D Rubik's Cube solver with interactive visualization, implementing the IDA* search algorithm with heuristic databases for optimal solving.

## Features

- **3D Interactive Visualization**: Real-time 3D cube rendering using OpenGL and Pygame
- **Optimal Solving**: IDA* algorithm with pattern database heuristics
- **Configurable Cube Sizes**: Support for 2x2x2, 3x3x3, and larger cubes
- **Heuristic Database**: SQLite-based persistent storage for precomputed heuristics
- **Parallel Processing**: Multi-threaded heuristic computation for faster database generation
- **Visual Solving Animation**: Step-by-step solution visualization with move-by-move animation

## Project Structure

```
cube_solver/
├── main.py          # Main application entry point
├── cube.py          # Cube class with state management and moves
├── solver.py        # IDA* solver with heuristic database generation
├── visualize.py     # 3D OpenGL visualization
├── heuristic.db     # Generated SQLite database (created on first run)
└── README.md        # This file
```

## Requirements

### Python Version
- Python 3.7 or higher

### Dependencies
Install the required packages using pip:

```bash
pip install pygame PyOpenGL PyOpenGL_accelerate sqlite3 joblib tqdm
```

**Note**: `sqlite3` is included with Python standard library, but other packages need to be installed.

### Detailed Package Information:
- **pygame**: For window management and event handling
- **PyOpenGL & PyOpenGL_accelerate**: For 3D graphics rendering
- **sqlite3**: Database storage for heuristics (built-in with Python)
- **joblib**: Parallel processing for heuristic computation
- **tqdm**: Progress bars for long-running operations

## Installation

1. **Clone or download the project**:
   ```bash
   git clone <repository-url>
   cd cube_solver
   ```

2. **Install dependencies**:
   ```bash
   pip install pygame PyOpenGL PyOpenGL_accelerate joblib tqdm
   ```

3. **Verify installation**:
   ```bash
   python -c "import pygame, OpenGL.GL, sqlite3, joblib, tqdm; print('All dependencies installed successfully!')"
   ```

## Usage

### Basic Usage

Run the main application:
```bash
python main.py
```

This will:
1. Initialize a solved cube
2. Generate/load heuristic database (first run may take several minutes)
3. Shuffle the cube with random moves
4. Solve the cube using IDA* algorithm
5. Display the solution with 3D visualization

### Configuration

Edit the constants in `main.py` to customize behavior:

```python
MAX_MOVES = 6              # Maximum depth for heuristic database
NEW_HEURISTICS = False     # Set to True to regenerate heuristic database
HEURISTIC_DB = 'heuristic.db'  # Database file location
DIMENSION = 4              # Cube size (2 for 2x2x2, 3 for 3x3x3, etc.)
NUM_SHUFFLES = 6          # Number of random moves to scramble cube
```

### Interactive Controls

When the 3D visualization window is open:
- **Mouse Drag**: Rotate the cube view
- **Mouse Wheel**: Zoom in/out
- **Close Window**: Exit the application

## How It Works

### 1. Cube Representation
- Each cube is represented as a 3D array of colored faces
- State serialization allows for efficient storage and comparison
- Support for standard cube notation (U, D, L, R, F, B faces)

### 2. Move Generation
Three types of moves are supported:
- **Horizontal twists**: Rotating horizontal layers
- **Vertical twists**: Rotating vertical layers  
- **Side twists**: Rotating side layers

### 3. Solving Algorithm
- **IDA*** (Iterative Deepening A*): Finds optimal solutions
- **Pattern Database Heuristics**: Precomputed minimum distances for fast estimation
- **Breadth-First Search**: For heuristic database generation

### 4. Visualization
- **OpenGL Rendering**: Hardware-accelerated 3D graphics
- **Real-time Updates**: Cube state updates during solving
- **Interactive Camera**: Mouse controls for viewing angles

## Performance Notes

### First Run
The first execution will generate a heuristic database, which may take:
- **2x2x2 cube**: ~30 seconds to 2 minutes
- **3x3x3 cube**: 5-15 minutes (depending on MAX_MOVES setting)
- **Larger cubes**: Significantly longer

### Subsequent Runs
Once the heuristic database is generated, startup is much faster (~1-5 seconds).

### Memory Usage
- Heuristic databases can be large (10MB-1GB depending on cube size and depth)
- RAM usage scales with cube complexity

## Troubleshooting

### Common Issues

**1. Import Error for OpenGL**
```bash
pip install PyOpenGL PyOpenGL_accelerate
```

**2. Pygame Installation Issues**
```bash
# On Windows, try:
pip install pygame --user

# On Linux, you may need:
sudo apt-get install python3-pygame
```

**3. "No module named 'OpenGL.GL'"**
Ensure PyOpenGL is properly installed:
```bash
pip uninstall PyOpenGL PyOpenGL_accelerate
pip install PyOpenGL PyOpenGL_accelerate
```

**4. Database Lock Error**
If you see SQLite database lock errors:
- Close all instances of the program
- Delete `heuristic.db` and let it regenerate
- Ensure no other process is using the database file

**5. Slow Performance**
- Reduce `MAX_MOVES` in configuration (trades solution optimality for speed)
- Close other applications to free up RAM
- Consider using a smaller cube size for testing

### Debug Mode

To run with verbose output, modify `main.py` to include debug prints or reduce `NUM_SHUFFLES` for faster testing.

## Advanced Configuration

### Custom Cube States
You can initialize the cube with a specific state by modifying the `Cube` initialization in `main.py`.

### Algorithm Parameters
- Adjust `MAX_MOVES` to balance database size vs. heuristic quality
- Modify parallel processing parameters in the heuristic generation functions

### Visualization Settings
Customize colors, camera angles, and rendering options in `visualize.py`.

## Algorithm Details

### IDA* Search
- **Admissible Heuristic**: Pattern database ensures optimal solutions
- **Memory Efficient**: Uses iterative deepening to control memory usage
- **Complete**: Guaranteed to find a solution if one exists

### Heuristic Database
- **Breadth-First Generation**: Ensures minimum distance values
- **SQLite Storage**: Persistent caching across program runs
- **Parallel Computation**: Multi-core support for faster generation

## Contributing

To contribute to this project:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source. Please check the license file for specific terms.

## Acknowledgments

- IDA* algorithm implementation based on standard AI search techniques
- 3D visualization inspired by interactive Rubik's cube simulators
- Pattern database concepts from cube solving research

---

**Note**: This solver finds optimal solutions, which may take time for complex scrambles. For faster (but potentially non-optimal) solutions, consider implementing additional heuristics or relaxing the optimality requirement.
