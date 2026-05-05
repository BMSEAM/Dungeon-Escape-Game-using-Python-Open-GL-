# ===== OpenGL 2D Point Drawing Example =====
# This program displays a single yellow point using PyOpenGL + GLUT.

import random

from random import random

from OpenGL.GL import *     # Core OpenGL functions (drawing, colors, etc.)
from OpenGL.GLUT import *   # GLUT library (window creation, display, loop)
from OpenGL.GLU import *    # OpenGL Utility Library (projection utilities)

# --- Global coordinates of the point ---
x, y = 250, 250


# ===== Function to draw a single point =====
def draw_points(x, y):
    glPointSize(5)          # Set pixel size of the point (default = 1)
    glBegin(GL_POINTS)      # Start drawing points
    glVertex2f(x, y)        # Specify the (x, y) coordinate of the point
    glEnd()                 # Finish drawing
    
    
    #practice:
    glLineWidth(3)          # Set line width (default = 1)
    glBegin(GL_LINES)       # Start drawing lines
    glColor3f(0.0, 0.0, 1.0)  # Set color (R, G, B) → blue
    glVertex2f(0, 0)        # Line start point (0, 0)
    glVertex2f(500, 500)    # Line end point (500, 500)
    
    
    glColor3f(0.0, 1.0, 0.0)  # Set a random color for the next line
    glVertex2f(250,0)     # Line start point (250, 0)
    glVertex2f(250,500)   # Line end point (250, 500)
    glEnd()                 # Finish drawing
    
    #triangle
    glBegin(GL_TRIANGLES)   # Start drawing triangles
    glColor3f(1.0, 0.0, 0.0)  # Set color (R, G, B) → Red
    glVertex2f(100, 100)   # Triangle vertex 1
    glColor3f(0.0, 1.0, 0.0)  # Set color (R, G, B) → Green
    glVertex2f(200, 100)   # Triangle vertex 2
    glColor3f(0.0, 0.0, 1.0)  # Set color (R, G, B) → Blue
    glVertex2f(150, 200)   # Triangle vertex 3
    glEnd()                 # Finish drawing
    
    #quad
    glBegin(GL_QUADS)       # Start drawing quadrilaterals
    glVertex2f(100,0)     # Quad vertex 1
    glVertex2f(100,100)   # Quad vertex 2
    glVertex2f(0,100)   # Quad vertex 3
    glVertex2f(0,0)   # Quad vertex 4
    glEnd()                 # Finish drawing


# ===== Set up 2D coordinate system =====
def setup_projection():
    glViewport(0, 0, 500, 500)     # Define the portion of the window to render to
    glMatrixMode(GL_PROJECTION)    # Switch to the projection matrix
    glLoadIdentity()               # Reset the projection matrix
    glOrtho(0.0, 500, 0.0, 500, 0.0, 1.0)  # Define a 2D orthographic projection
    glMatrixMode(GL_MODELVIEW)     # Switch back to the modelview matrix


# ===== Display callback =====
def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)  # Clear screen and depth buffer
    glLoadIdentity()                                    # Reset transformations
    setup_projection()                                  # Set up coordinate system
    glColor3f(1.0, 1.0, 0.0)                            # Set color (R, G, B) → Yellow
    draw_points(x, y)                                   # Draw the point
    glutSwapBuffers()                                   # Swap buffers (double buffering)


# ===== Main entry point =====
def main():
    glutInit()                               # Initialize GLUT
    glutInitDisplayMode(GLUT_RGBA)           # Set display mode: RGBA color
    glutInitWindowSize(500, 500)             # Set window size (width, height)
    glutInitWindowPosition(0, 0)             # Set window position (top-left corner)
    glutCreateWindow(b"OpenGL 2D Point")     # Create window with a title
    glutDisplayFunc(display)                 # Register display callback
    glutMainLoop()                           # Start the main event-processing loop


# ===== Run the program =====
if __name__ == "__main__":
    main()
