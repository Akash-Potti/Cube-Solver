import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

class CubeVisualizer:
    """
    3D OpenGL visualization for Rubik's Cube using Pygame.
    
    This class provides interactive 3D rendering of the cube with mouse controls
    for rotation and zooming. Each individual cubie is rendered with appropriate
    face colors based on the current cube state.
    """
    
    def __init__(self, cube_size=2, faces=None):
        """
        Initialize the 3D cube visualizer.
        
        Args:
            cube_size: Dimension of the cube (n for nxnxn cube)
            faces: Dictionary of face grids with colors, or None for default solved state
        """
        self.cube_size = cube_size
        
        # Initialize cube faces with default solved state colors if none provided
        self.faces = faces or {
            'U': [['w'] * cube_size for _ in range(cube_size)],  # Top - White
            'D': [['y'] * cube_size for _ in range(cube_size)],  # Bottom - Yellow
            'F': [['g'] * cube_size for _ in range(cube_size)],  # Front - Green
            'B': [['b'] * cube_size for _ in range(cube_size)],  # Back - Blue
            'L': [['o'] * cube_size for _ in range(cube_size)],  # Left - Orange
            'R': [['r'] * cube_size for _ in range(cube_size)],  # Right - Red
        }
        
        # Display and camera settings
        self.display = (800, 600)          # Window dimensions
        self.angle_x, self.angle_y = 30, -30  # Initial rotation angles for better view
        self.zoom = -5                     # Camera distance (negative = away from origin)
        
        # Mouse interaction state
        self.dragging = False              # Whether user is currently dragging
        self.last_pos = (0, 0)            # Last mouse position for drag calculation
        
        # Color mapping from single character to RGB tuples
        self.color_map = {
            'w': (1, 1, 1),     # White
            'y': (1, 1, 0),     # Yellow
            'o': (1, 0.5, 0),   # Orange
            'r': (1, 0, 0),     # Red
            'g': (0, 1, 0),     # Green
            'b': (0, 0, 1)      # Blue
        }

        # Initialize OpenGL context and settings
        pygame.display.set_mode(self.display, DOUBLEBUF | OPENGL)
        gluPerspective(45, (self.display[0] / self.display[1]), 0.1, 50.0)  # Set perspective projection
        glTranslatef(0.0, 0.0, self.zoom)  # Initial camera position
        
        # Enable OpenGL features for better rendering quality
        glEnable(GL_DEPTH_TEST)      # Enable depth testing for proper 3D rendering
        glEnable(GL_LINE_SMOOTH)     # Smooth line rendering
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)  # Best quality line smoothing
        glEnable(GL_MULTISAMPLE)     # Anti-aliasing

    def update_faces(self, faces):
        """
        Update the cube's face colors for rendering.
        
        Args:
            faces: Dictionary mapping face names to 2D color grids
        """
        self.faces = faces

    def draw_cube(self):
        """
        Render the complete 3D cube by drawing individual cubies.
        
        Each cubie is positioned in a 3D grid and rendered with appropriate
        face colors based on whether it's on the exterior of the cube.
        """
        # Clear the screen and depth buffer
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Save current transformation matrix
        glPushMatrix()
        
        # Apply user-controlled rotations
        glRotatef(self.angle_x, 1, 0, 0)  # Rotate around X-axis
        glRotatef(self.angle_y, 0, 1, 0)  # Rotate around Y-axis
        
        # Calculate cubie dimensions and spacing
        size = 2.0  # Total cube size
        gap = 0.001  # Small gap between cubies for visual separation
        cubie_size = (size - (self.cube_size - 1) * gap) / self.cube_size
        offset = (self.cube_size - 1) * (cubie_size + gap) / 2  # Center the cube
        
        # Render each cubie in the 3D grid
        for i in range(self.cube_size):
            for j in range(self.cube_size):
                for k in range(self.cube_size):
                    # Calculate position of this cubie
                    x = i * (cubie_size + gap) - offset
                    y = j * (cubie_size + gap) - offset
                    z = k * (cubie_size + gap) - offset
                    
                    # Save transformation state
                    glPushMatrix()
                    glTranslatef(x, y, z)  # Move to cubie position
                    
                    # Draw the cubie with appropriate colors
                    self.draw_cubie(cubie_size, i, j, k)
                    
                    # Restore transformation state
                    glPopMatrix()

        # Restore original transformation matrix
        glPopMatrix()
        
        # Display the rendered frame
        pygame.display.flip()

    def draw_cubie(self, cubie_size, x_idx, y_idx, z_idx):
        """
        Draw a single cubie (small cube) with appropriate face colors.
        
        Only exterior faces are colored according to the cube state;
        interior faces that are never visible are rendered in gray.
        
        Args:
            cubie_size: Size of the individual cubie
            x_idx, y_idx, z_idx: Position indices in the cube grid
        """
        hs = cubie_size / 2  # Half-size for vertex calculations
        
        # Define the 8 vertices of a cube centered at origin
        vertices = [
            (-hs, -hs, hs), ( hs, -hs, hs), ( hs, hs, hs), (-hs, hs, hs),  # Front face vertices
            (-hs, -hs, -hs), ( hs, -hs, -hs), ( hs, hs, -hs), (-hs, hs, -hs),  # Back face vertices
        ]
        
        # Define the 6 faces of the cube using vertex indices
        cube_faces = [
            (0, 1, 2, 3),  # Front face (positive Z)
            (4, 7, 6, 5),  # Back face (negative Z)
            (3, 2, 6, 7),  # Top face (positive Y)
            (4, 5, 1, 0),  # Bottom face (negative Y)
            (4, 0, 3, 7),  # Left face (negative X)
            (1, 5, 6, 2),  # Right face (positive X)
        ]
        
        # Initialize all faces to gray (for interior faces)
        face_colors = {
            'F': (0.5, 0.5, 0.5), 'B': (0.5, 0.5, 0.5),
            'U': (0.5, 0.5, 0.5), 'D': (0.5, 0.5, 0.5),
            'L': (0.5, 0.5, 0.5), 'R': (0.5, 0.5, 0.5),
        }
        
        cs = self.cube_size  # Shorthand for cube size
        
        # Set colors for exterior faces based on cube state
        # Each condition checks if this cubie is on the exterior of that face
        
        if z_idx == cs - 1:  # Front face (maximum Z)
            color_key = self.faces['F'][cs - 1 - y_idx][x_idx]
            face_colors['F'] = self.color_map.get(color_key, (0.5, 0.5, 0.5))
            
        if z_idx == 0:  # Back face (minimum Z)
            color_key = self.faces['B'][cs - 1 - y_idx][cs - 1 - x_idx]
            face_colors['B'] = self.color_map.get(color_key, (0.5, 0.5, 0.5))
            
        if y_idx == cs - 1:  # Top face (maximum Y)
            color_key = self.faces['U'][cs - 1 - z_idx][x_idx]
            face_colors['U'] = self.color_map.get(color_key, (0.5, 0.5, 0.5))
            
        if y_idx == 0:  # Bottom face (minimum Y)
            color_key = self.faces['D'][z_idx][cs - 1 - x_idx]
            face_colors['D'] = self.color_map.get(color_key, (0.5, 0.5, 0.5))
            
        if x_idx == 0:  # Left face (minimum X)
            color_key = self.faces['L'][cs - 1 - y_idx][z_idx]
            face_colors['L'] = self.color_map.get(color_key, (0.5, 0.5, 0.5))
            
        if x_idx == cs - 1:  # Right face (maximum X)
            color_key = self.faces['R'][cs - 1 - y_idx][cs - 1 - z_idx]
            face_colors['R'] = self.color_map.get(color_key, (0.5, 0.5, 0.5))

        # Render each face of the cubie
        face_names = ['F', 'B', 'U', 'D', 'L', 'R']
        for i, face in enumerate(cube_faces):
            face_name = face_names[i]
            
            # Draw filled face with appropriate color
            glBegin(GL_QUADS)
            glColor3fv(face_colors[face_name])
            for vertex_index in face:
                glVertex3fv(vertices[vertex_index])
            glEnd()
            
            # Draw black border around face for visual definition
            glBegin(GL_LINE_LOOP)
            glColor3fv((0, 0, 0))  # Black color for borders
            for vertex_index in face:
                glVertex3fv(vertices[vertex_index])
            glEnd()

    def draw(self):
        """
        Handle user input events and render a single frame.
        
        This method processes mouse events for interaction and updates
        the display. Should be called continuously in the main loop.
        """
        # Process all pending events
        for event in pygame.event.get():
            if event.type == QUIT:
                # User closed the window
                pygame.quit()
                return
            elif event.type == MOUSEBUTTONDOWN:
                if event.button == 4:  # Mouse wheel up
                    self.zoom += 0.5  # Zoom in
                elif event.button == 5:  # Mouse wheel down
                    self.zoom -= 0.5  # Zoom out
                elif event.button == 1:  # Left mouse button
                    self.dragging = True
                    self.last_pos = event.pos
            elif event.type == MOUSEBUTTONUP:
                if event.button == 1:  # Left mouse button released
                    self.dragging = False
            elif event.type == MOUSEMOTION and self.dragging:
                # Calculate mouse movement delta
                dx, dy = event.pos[0] - self.last_pos[0], event.pos[1] - self.last_pos[1]
                
                # Update rotation angles based on mouse movement
                self.angle_y += dx * 0.2  # Horizontal movement rotates around Y-axis
                self.angle_x += dy * 0.2  # Vertical movement rotates around X-axis
                
                # Update last position for next frame
                self.last_pos = event.pos

        # Reset and configure the view matrix
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluPerspective(45, (self.display[0] / self.display[1]), 0.1, 50.0)
        glTranslatef(0.0, 0.0, self.zoom)  # Apply zoom level
        
        # Render the cube
        self.draw_cube()

    def run(self):
        """
        Run the main visualization loop.
        
        Continuously processes events and renders frames until the user
        closes the window. This is the main entry point for standalone usage.
        """
        running = True
        while running:
            # Check if window was closed in draw()
            self.draw()
            
            # Small delay to prevent excessive CPU usage
            pygame.time.wait(10)
            
        # Clean up when done
        pygame.quit()

# Example usage for standalone testing (commented out)
# if __name__ == "__main__":
#     visualizer = CubeVisualizer(cube_size=2)
#     visualizer.run()