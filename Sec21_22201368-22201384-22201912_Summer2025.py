from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time

# Spiral puzzle constants
PUZZLE_SIZE = 400
GRID_SIZE = 4
PIECE_SIZE = PUZZLE_SIZE // GRID_SIZE
PUZZLE_TIME_LIMIT = 20  # seconds to solve the puzzle

class PuzzlePiece:
    def __init__(self, row, col):
        self.row = row
        self.col = col
        self.rotation = 0  # 0, 1, 2, 3 (0°, 90°, 180°, 270°)
        self.correct_rotation = 0
        self.x = (1000 - PUZZLE_SIZE) // 2 + col * PIECE_SIZE
        self.y = (800 - PUZZLE_SIZE) // 2 + row * PIECE_SIZE                              #fitting puzzle centre

        # Assign a random shape to this piece
        self.shape_type = random.choice(['triangle', 'pentagon', 'star'])

    def rotate(self):
        self.rotation = (self.rotation + 1) % 4

    def is_correct(self):
        return self.rotation == self.correct_rotation

    def contains_point(self, x, y):
        # Convert from GLUT coordinates to our coordinate system
        y = 800 - y  # Flip Y coordinate
        return (self.x <= x <= self.x + PIECE_SIZE and                       #checking the coords of mouse click on pieces 
                self.y <= y <= self.y + PIECE_SIZE)

    def draw(self):
        glPushMatrix()
        glTranslatef(self.x + PIECE_SIZE/2, self.y + PIECE_SIZE/2, 0)
        glRotatef(self.rotation * 90, 0, 0, 1)
        glTranslatef(-PIECE_SIZE/2, -PIECE_SIZE/2, 0)

        # Draw the shape
        self.draw_shape()

        # Draw piece border
        if self.is_correct():
            glColor3f(0.0, 1.0, 0.0)                                            # Green for correct pieces
        else:
            glColor3f(0.3, 0.3, 0.3)                                            # Gray for incorrect pieces

        glLineWidth(3)
        glBegin(GL_LINES)
        # Bottom edge
        glVertex2f(0, 0)
        glVertex2f(PIECE_SIZE, 0)
        # Right edge
        glVertex2f(PIECE_SIZE, 0)
        glVertex2f(PIECE_SIZE, PIECE_SIZE)
        # Top edge
        glVertex2f(PIECE_SIZE, PIECE_SIZE)
        glVertex2f(0, PIECE_SIZE)
        # Left edge
        glVertex2f(0, PIECE_SIZE)
        glVertex2f(0, 0)
        glEnd()


        glPopMatrix()

    def draw_shape(self):
        # Background color
        hue = (self.row * GRID_SIZE + self.col) / (GRID_SIZE * GRID_SIZE)
        r = 0.7 + 0.2 * math.sin(hue * math.pi * 2)
        g = 0.7 + 0.2 * math.sin(hue * math.pi * 2 + 2 * math.pi / 3)
        b = 0.7 + 0.2 * math.sin(hue * math.pi * 2 + 4 * math.pi / 3)
        glColor3f(r, g, b)

        # Draw background
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(PIECE_SIZE, 0)
        glVertex2f(PIECE_SIZE, PIECE_SIZE)
        glVertex2f(0, PIECE_SIZE)
        glEnd()

        # Draw shape
        glColor3f(1.0, 1.0, 1.0)
        glLineWidth(2)
        glBegin(GL_LINES)
        center = PIECE_SIZE / 2
        radius = PIECE_SIZE * 0.35

        if self.shape_type == 'triangle':
            sides = 3
        elif self.shape_type == 'pentagon':
            sides = 5
        elif self.shape_type == 'star':
            sides = 5

        points = []
        if self.shape_type != 'star':
            for i in range(sides):
                angle = 2 * math.pi * i / sides - math.pi / 2
                x = center + math.cos(angle) * radius
                y = center + math.sin(angle) * radius
                points.append((x, y))
        else:                                                                                  #number of shapes = divisions in the centre make a balanced polygon , star means skipping every other point
            for i in range(5):
                angle = i * 4 * math.pi / 5 - math.pi / 2
                x = center + math.cos(angle) * radius
                y = center + math.sin(angle) * radius
                points.append((x, y))

        # Draw lines between consecutive points
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]                                               #previously just the points were decided, here are the lines being drawn
            glVertex2f(x1, y1)
            glVertex2f(x2, y2)

        glEnd()



class WhisperingForestGame:
    def __init__(self):
        self.end_zone_pos = [random.uniform(60, 80), 0, random.uniform(60, 80)]

         # Puzzle system
        self.in_puzzle = False
        self.puzzle_enemy = None
        self.puzzle_pieces = []
        self.puzzle_start_time = 0
        self.puzzle_solved = False

        # Player and camera
        self.player_x = 0
        self.player_y = 1.5
        self.player_z = 0
        self.player_angle = 0
        self.gun_angle = 0
        self.player_health = 100
        self.player_speed = 0.3

        # Mouse control variables
        self.mouse_sensitivity = 0.15
        self.mouse_initialized = False
        self.center_x = 500
        self.center_y = 400

        # Game state
        self.current_level = 1
        self.game_over = False
        self.landmine_death = False                                                    # new Track if death was caused by landmine
        self.level_complete = False
        self.game_paused = False

        # Light trail visibility - starts hidden
        self.light_trail_visible = False
        self.light_trail_discovery_distance = 10.0                                    # Distance from player to make trail visible

        # Visual effects
        self.visibility_reduction = 0
        self.visibility_timer = 0
        self.time_offset = 0

        # Rain system
        self.rain_enabled = False
        self.rain_drops = []
        self.rain_wind_x = 0.0  # Wind direction affecting rain
        # self.max_wind_strength = 0.8  # Maximum wind bend
        # self.wind_change_speed = 0.02  # How fast wind changes
        self.num_rain_drops = 800  # Number of rain drops

        # Initialize rain drops
        self.initialize_rain()

        # Game objects
        self.bullets = []
        self.enemies = []
        self.mines = []
        self.light_trail = []

        # Arena elements - expanded for larger world
        self.trees = self.generate_trees()
        self.fireflies = self.generate_fireflies()
        self.water_bodies = self.generate_water_bodies()
        self.animals = self.generate_animals()

        # Timing
        self.last_enemy_spawn = 0
        self.last_mine_spawn = 0

        # Generate level
        self.generate_mines()
        self.generate_light_trail()

    def initialize_rain(self):
        """Initialize rain drop positions"""
        self.rain_drops = []
        for _ in range(self.num_rain_drops):
            # Create rain drops in a large area around the player
            x = random.uniform(-120, 120)
            y = random.uniform(20, 60)  # Start high up
            z = random.uniform(-120, 120)
            speed = random.uniform(0.8, 1.2)  # Varying fall speeds
            self.rain_drops.append([x, y, z, speed])

    def update_rain(self):
        """Update rain drop positions and physics"""
        if not self.rain_enabled:
            return

        for drop in self.rain_drops:
            # Apply gravity (downward movement)
            drop[1] -= drop[3]  # y position decreases by speed

            # # Apply wind effect (horizontal drift)
            drop[0] += self.rain_wind_x * 0.5  # Wind affects x position

            # Reset rain drop when it hits the ground or goes too far
            if drop[1] <= 0:
                # Reset to top with random position around player
                drop[0] = self.player_x + random.uniform(-60, 60)
                drop[1] = random.uniform(20, 60)
                drop[2] = self.player_z + random.uniform(-60, 60)
                drop[3] = random.uniform(0.8, 1.2)

            # Keep drops within reasonable bounds around player
            if abs(drop[0] - self.player_x) > 80:
                drop[0] = self.player_x + random.uniform(-60, 60)
            if abs(drop[2] - self.player_z) > 80:
                drop[2] = self.player_z + random.uniform(-60, 60)

    def draw_rain(self):
        """Draw animated rain drops"""
        if not self.rain_enabled:
            return

        # Enable line drawing for rain
        glLineWidth(1.5)
        glColor3f(0.6, 0.7, 0.8)  # Slightly blue-white rain color

        glBegin(GL_LINES)
        for drop in self.rain_drops:
            x, y, z, speed = drop

            # Only draw drops that are visible and above ground
            if y > 0 and y < 50:
                # Calculate rain streak length based on speed and wind
                streak_length = speed * 0.8
                rain_offset = self.rain_wind_x * 0.3

                # Draw rain drop as a small line (gives motion effect)
                glVertex3f(x, y, z)
                glVertex3f(x + rain_offset, y - streak_length, z)
        glEnd()

        # Add some atmosphere with subtle rain mist effect
        if random.randint(1, 100) < 5:  # Occasional mist particles
            glPointSize(2)
            glColor4f(0.5, 0.6, 0.7, 0.3)
            glBegin(GL_POINTS)
            for _ in range(20):                                                                                     #random particles
                mist_x = self.player_x + random.uniform(-15, 15)
                mist_y = random.uniform(0.5, 5)
                mist_z = self.player_z + random.uniform(-15, 15)
                glVertex3f(mist_x, mist_y, mist_z)
            glEnd()

 

    def generate_trees(self):
        """Generate dark forest trees - expanded for larger world"""
        trees = []
        # Significantly more trees for a larger, denser forest
        for _ in range(400):
            x = random.uniform(-85, 85)
            z = random.uniform(-85, 85)
            # Avoid player start area
            if abs(x) > 8 or abs(z) > 8:
                height = random.uniform(8, 25)
                trunk_radius = random.uniform(0.3, 1.2)
                crown_radius = random.uniform(6, 5)
                tree_type = random.choice(['pine', 'oak', 'dead'])
                trees.append((x, z, height, trunk_radius, crown_radius, tree_type))
        return trees

    def generate_fireflies(self):
        """Generate floating fireflies - more for larger world"""
        fireflies = []
        for _ in range(60):
            x = random.uniform(-80, 80)
            y = random.uniform(1, 8)
            z = random.uniform(-80, 80)
            phase = random.uniform(0, 2 * math.pi)
            fireflies.append([x, y, z, phase])
        return fireflies

    def generate_water_bodies(self):
        """Generate small ponds and streams - expanded"""
        water_bodies = []
        # More water bodies spread across larger area
        for _ in range(8):
            x = random.uniform(-60, 60)
            z = random.uniform(-60, 60)
            radius = random.uniform(2, 7)
            water_bodies.append(('pond', x, z, radius))
        return water_bodies

    def generate_animals(self):
        """Generate small forest animals - more for larger world"""
        animals = []
        for _ in range(12):
            x = random.uniform(-70, 70)
            z = random.uniform(-70, 70)
            animal_type = random.choice(['rabbit', 'deer', 'fox'])
            direction = random.uniform(0, 2 * math.pi)
            animals.append([x, z, animal_type, direction, 0])
        return animals

    def generate_mines(self):
        """Generate initial landmines - more spread out with pulse timing"""
        self.mines = []
        for _ in range(15 + self.current_level * 3):  # More mines
            x = random.uniform(-90, 90)  # Larger spread
            z = random.uniform(-90, 90)
            # Keep mines away from start and goal
            if (abs(x) > 5 or abs(z) > 5) and \
               (abs(x - self.end_zone_pos[0]) > 8 or abs(z - self.end_zone_pos[2]) > 8):
                # NEW: Add pulse timing offset for each mine
                pulse_offset = random.uniform(0, 2 * math.pi)
                self.mines.append([x, 0, z, pulse_offset])

    def spawn_random_mine(self):
        """Spawn a new landmine randomly every 3 seconds - adjusted for larger world"""
        current_time = time.time()
        if current_time - self.last_mine_spawn > 1.5:  # Every 1.5 seconds
            attempts = 0
            while attempts < 15:  # More attempts for larger world
                x = random.uniform(-75, 75)  # Larger spawn area
                z = random.uniform(-75, 75)

                # Check if position is safe (away from player and end zone)
                player_distance = math.sqrt((x - self.player_x)**2 + (z - self.player_z)**2)
                end_zone_distance = math.sqrt((x - self.end_zone_pos[0])**2 + (z - self.end_zone_pos[2])**2)

                if player_distance > 8 and end_zone_distance > 10:  # Larger safe distances
                    pulse_offset = random.uniform(0, 2 * math.pi)
                    self.mines.append([x, 0, z, pulse_offset])  # NEW: Add pulse offset
                    self.last_mine_spawn = current_time
                    break

                attempts += 1

    def generate_light_trail(self):
        """Generate guiding light trail - scattered across different locations"""
        self.light_trail = []

        num_segments = 5
        for segment in range(num_segments):
            # Random starting point for each segment (not near player start)
            segment_start_x = random.uniform(-60, 60)
            segment_start_z = random.uniform(-60, 60)

            # Make sure segment isn't too close to player start position
            while math.sqrt(segment_start_x**2 + segment_start_z**2) < 20:
                segment_start_x = random.uniform(-60, 60)
                segment_start_z = random.uniform(-60, 60)

            # Random direction for each segment
            segment_direction = random.uniform(0, 2 * math.pi)
            segment_length = random.uniform(10, 25)

            # Create trail points for this segment
            points_per_segment = random.randint(8, 15)
            for i in range(points_per_segment):
                t = i / (points_per_segment - 1)

                # Add curves and variations to the trail
                curve_offset_x = 3 * math.sin(t * math.pi * 3) * math.cos(segment)
                curve_offset_z = 3 * math.cos(t * math.pi * 2.5) * math.sin(segment)

                x = segment_start_x + math.cos(segment_direction) * t * segment_length + curve_offset_x
                z = segment_start_z + math.sin(segment_direction) * t * segment_length + curve_offset_z
                y = 0.3 + 0.4 * math.sin(t * math.pi * 4) + 0.2 * math.cos(t * math.pi * 6)

                self.light_trail.append([x, y, z])

        # Add some trail points closer to the goal (but still scattered)
        goal_area_trails = 3
        for _ in range(goal_area_trails):
            # Points in the general direction of the goal but not directly leading to it
            angle_to_goal = math.atan2(self.end_zone_pos[2], self.end_zone_pos[0])
            angle_variation = random.uniform(-1.5, 1.5)  # Add variation

            distance_from_goal = random.uniform(15, 35)
            trail_x = self.end_zone_pos[0] - math.cos(angle_to_goal + angle_variation) * distance_from_goal
            trail_z = self.end_zone_pos[2] - math.sin(angle_to_goal + angle_variation) * distance_from_goal
            trail_y = 0.4 + random.uniform(-0.2, 0.4)

            self.light_trail.append([trail_x, trail_y, trail_z])

    def check_light_trail_visibility(self):
        """Check if player is close enough to any trail point to make it visible"""
        if self.light_trail_visible:
            return

        for point in self.light_trail:
            dx = self.player_x - point[0]
            dz = self.player_z - point[2]
            distance = math.sqrt(dx*dx + dz*dz)

            if distance <= self.light_trail_discovery_distance:
                self.light_trail_visible = True
                break

    def draw_tree(self, x, z, height, trunk_radius, crown_radius, tree_type):
        """Draw different types of trees"""
        glPushMatrix()
        glTranslatef(x, 0, z)

        # Trunk
        if tree_type == 'dead':
            glColor3f(0.15, 0.1, 0.08)
        else:
            glColor3f(0.25, 0.15, 0.1)

        glPushMatrix()
        glRotatef(-90, 1, 0, 0)
        gluCylinder(gluNewQuadric(), trunk_radius, trunk_radius * 0.8, height, 8, 1)
        glPopMatrix()

        # Crown
        if tree_type != 'dead':
            glPushMatrix()
            glTranslatef(0, height, 0)

            if tree_type == 'pine':
                glColor3f(0.05, 0.15, 0.05)
                for layer in range(3):
                    glTranslatef(0, -1.2, 0)
                    layer_radius = crown_radius * (1 - layer * 0.25)
                    gluCylinder(gluNewQuadric(), layer_radius, 0, 2.5, 8, 1)
            else:  # oak
                glColor3f(0.08, 0.2, 0.06)
                glutSolidSphere(crown_radius, 10, 8)

            glPopMatrix()

        glPopMatrix()

    def draw_fireflies(self):
        """Draw animated fireflies"""
        glPointSize(4)
        glBegin(GL_POINTS)

        for firefly in self.fireflies:
            # Update firefly position
            firefly[3] += 0.07
            firefly[0] += 0.08 * math.sin(firefly[3])
            firefly[2] += 0.08 * math.cos(firefly[3] * 0.7)
            firefly[1] += 0.03 * math.sin(firefly[3] * 1.5)

            # Keep in bounds - larger bounds
            if abs(firefly[0]) > 80: firefly[0] *= 0.9
            if abs(firefly[2]) > 80: firefly[2] *= 0.9
            firefly[1] = max(0.5, min(8, firefly[1]))

            # Glowing effect
            glow = 0.4 + 0.6 * math.sin(firefly[3] * 4)
            glColor3f(0.9 * glow, 0.95 * glow, 0.4 * glow)
            glVertex3f(firefly[0], firefly[1], firefly[2])

        glEnd()

    def draw_water_bodies(self):
        """Draw ponds and streams"""
        glColor3f(0.05, 0.1, 0.25)

        for water in self.water_bodies:
            if water[0] == 'pond':
                _, x, z, radius = water
                glPushMatrix()
                glTranslatef(x, 0.02, z)
                glScalef(radius, 0.05, radius)
                glutSolidSphere(1, 12, 6)
                glPopMatrix()

    def draw_animals(self):###till reset level
            """Draw small forest animals"""
            for animal in self.animals:#
                animal[4] += 1
                if animal[4] % 120 == 0:
                    animal[3] = random.uniform(0, 2 * math.pi)

                # Move animal
                animal[0] += 0.015 * math.cos(animal[3])  # x
                animal[1] += 0.015 * math.sin(animal[3])  # z

                # Keep in bounds - larger bounds
                if abs(animal[0]) > 45: animal[3] += math.pi
                if abs(animal[1]) > 45: animal[3] += math.pi

                glPushMatrix()
                glTranslatef(animal[0], 0.2, animal[1])

                if animal[2] == 'rabbit':
                    glColor3f(0.4, 0.35, 0.3)
                    glutSolidSphere(0.25, 6, 4)
                elif animal[2] == 'deer':
                    glColor3f(0.35, 0.25, 0.2)
                    glutSolidSphere(0.4, 8, 6)
                elif animal[2] == 'fox':
                    glColor3f(0.5, 0.25, 0.1)
                    glutSolidSphere(0.3, 6, 4)

                glPopMatrix()

    def draw_light_trail(self):
        """Draw mystical guiding light trail"""

        glPointSize(6)  # Larger points for better visibility
        glBegin(GL_POINTS)

        for i, point in enumerate(self.light_trail):
            # Twinkling effect for each point
            base_glow = 0.6 + 0.4 * math.sin(self.time_offset * 2 + i * 0.5)

            # Different colors for variety
            color_variant = i % 3
            if color_variant == 0:
                glColor3f(0.7 * base_glow, 0.9 * base_glow, 0.4 * base_glow)  # Yellow-green
            elif color_variant == 1:
                glColor3f(0.4 * base_glow, 0.8 * base_glow, 0.9 * base_glow)  # Blue-cyan
            else:
                glColor3f(0.9 * base_glow, 0.6 * base_glow, 0.8 * base_glow)  # Purple-pink

            glVertex3f(point[0], point[1], point[2])

        glEnd()

    def draw_ground(self):
        """Draw clean forest floor without extra lines"""
        glColor3f(0.06, 0.08, 0.04)

        glBegin(GL_QUADS)
        glVertex3f(-100, 0, -100)  # Larger ground
        glVertex3f(100, 0, -100)
        glVertex3f(100, 0, 100)
        glVertex3f(-100, 0, 100)
        glEnd()


    def draw_bullets(self):
        """Draw bullets"""
        glColor3f(1, 0.9, 0.2)
        for bullet in self.bullets:
            glPushMatrix()
            glTranslatef(bullet['x'], bullet['y'], bullet['z'])
            glutSolidSphere(0.08, 6, 4)
            glPopMatrix()

    def draw_enemy_face(self, enemy_color):
        """Draw enemy face with eyes, teeth, and horns"""
        # Determine horn color based on enemy color
        if enemy_color == 'black':
            horn_color = (1.0, 0.0, 0.0)  # Red horns

        elif enemy_color == 'orange':
            horn_color = (0.0, 0.0, 0.0)  # Black horns

        elif enemy_color == 'cyan':
            horn_color = (1.0, 0.4, 0.8)  # Pink horns

        elif enemy_color == 'yellow':  # Add this condition for Faysal
            horn_color = (0.0, 0.0, 0.0)  # Black horns


        # Draw horns
        glColor3f(*horn_color)
        # Left horn
        glPushMatrix()
        glTranslatef(-0.3, 0.4, 0.3)
        glRotatef(15, 0, 0, 1)
        gluCylinder(gluNewQuadric(), 0.08, 0.02, 0.6, 6, 1)
        glPopMatrix()

        # Right horn
        glPushMatrix()
        glTranslatef(0.3, 0.4, 0.3)
        glRotatef(-15, 0, 0, 1)
        gluCylinder(gluNewQuadric(), 0.08, 0.02, 0.6, 6, 1)
        glPopMatrix()


    def draw_enemies(self):
        """Draw colorful enemies with faces"""
        for enemy in self.enemies:
            if not enemy['active']:
                continue

            glPushMatrix()
            glTranslatef(enemy['x'], enemy['y'], enemy['z'])

            # Set enemy body color based on type
            if enemy['color'] == 'black':
                glColor3f(0.1, 0.1, 0.1)  # Black
            elif enemy['color'] == 'orange':
                glColor3f(1.0, 0.5, 0.0)  # Orange
            elif enemy['color'] == 'cyan':
                glColor3f(0.0, 1.0, 1.0)  # Cyan
            elif enemy['color'] == 'yellow':  # Add this condition for Faysal
                glColor3f(1.0, 1.0, 0.0)  # Bright yellow

            # Draw main body
            if enemy['type'] == 'crawler':
                glutSolidCube(1.2)
                self.draw_enemy_face(enemy['color'])

            elif enemy['type'] == 'wraith':
                float_offset = 0.4 * math.sin(self.time_offset * 4 + enemy['spawn_time'])
                glTranslatef(0, float_offset, 0)
                glutSolidSphere(0.8, 8, 6)
                self.draw_enemy_face(enemy['color'])

            elif enemy['type'] == 'stalker':
                if not enemy.get('hiding', False):
                    glutSolidCube(1.0)
                    self.draw_enemy_face(enemy['color'])

            elif enemy['type'] == 'faysal':  # Add this condition for Faysal
                # Draw oval shape (scaled sphere)
                glScalef(1.5, 0.8, 1.0)  # Make it oval-shaped
                glutSolidSphere(0.7, 12, 8)
                # Reset scaling for face drawing
                glScalef(1/1.5, 1/0.8, 1.0)
                self.draw_enemy_face(enemy['color'])

            glPopMatrix()

    def draw_mines(self):
        """Draw landmines with red body, white dots, and pulsing effect"""
        for mine in self.mines:
            glPushMatrix()
            glTranslatef(mine[0], mine[1] + 0.1, mine[2])

            # NEW: Calculate pulsing effect using mine's individual pulse offset
            pulse_intensity = 0.7 + 0.3 * math.sin(self.time_offset * 3 + mine[3])  # mine[3] is pulse_offset
            pulse_size = 0.25 + 0.05 * math.sin(self.time_offset * 3 + mine[3])  # Size pulsing

            # Draw main red mine body with pulsing color intensity
            glColor3f(0.8 * pulse_intensity, 0.1 * pulse_intensity, 0.1 * pulse_intensity)
            glutSolidSphere(pulse_size, 8, 6)

            # Draw white dots on the mine with pulsing brightness
            glColor3f(pulse_intensity, pulse_intensity, pulse_intensity)  # Pulsing white color
            dot_positions = [
                (0.2, 0.1, 0.1),
                (-0.1, 0.2, 0.05),
                (0.05, -0.2, 0.1),
                (-0.15, -0.1, 0.15),
                (0.1, 0.05, -0.2),
                (-0.05, 0.15, -0.1)
            ]

            for dx, dy, dz in dot_positions:
                glPushMatrix()
                # Scale dot positions with the mine size
                glTranslatef(dx * (pulse_size / 0.25), dy * (pulse_size / 0.25), dz * (pulse_size / 0.25))
                glutSolidSphere(0.03 * (pulse_size / 0.25), 6, 4)
                glPopMatrix()

            glPopMatrix()

    def draw_end_zone(self):
        """Draw the goal area"""
        glPushMatrix()
        glTranslatef(self.end_zone_pos[0], 0, self.end_zone_pos[2])

        glow = 0.6 + 0.4 * math.sin(self.time_offset * 2.5)
        glColor3f(0.15, 0.7 * glow, 0.15)

        glRotatef(-90, 1, 0, 0)
        gluCylinder(gluNewQuadric(), 3.0, 3.0, 0.4, 12, 1)  # Slightly larger goal
        glPopMatrix()



    def update_enemy_speeds(self):
        """Update enemy speeds based on rain status"""
        rain_modifier = 0.2 if self.rain_enabled else 1.0  # 40% slower when raining

        for enemy in self.enemies:
            if enemy['active']:
                # Update speed based on rain status and base speed
                enemy['speed'] = enemy['base_speed'] * rain_modifier

    def spawn_enemy(self):
        """Spawn enemies around the player"""
        current_time = time.time()
        if current_time - self.last_enemy_spawn > 1.5:
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(10, 20)  # Spawn farther away
            x = self.player_x + math.cos(angle) * distance
            z = self.player_z + math.sin(angle) * distance

            # Add 'faysal' to the enemy types
            enemy_type = random.choice(['crawler', 'wraith', 'stalker', 'faysal'])
            enemy_color = random.choice(['black', 'orange', 'cyan'])

            # Base speed (increased from original)
            base_speed = 0.055 + (self.current_level - 1) * 0.005  # Increased from 0.018

            # Apply rain modifier if rain is enabled
            current_speed = base_speed * 0.6 if self.rain_enabled else base_speed

            enemy = {
                'type': enemy_type,
                'color': enemy_color,
                'x': x, 'y': 0.6, 'z': z,
                'health': 1,
                'base_speed': base_speed,  # Store base speed
                'speed': current_speed,    # Current speed (affected by rain)
                'active': True,
                'spawn_time': current_time,
                'behavior_timer': 0
            }

            if enemy_type == 'wraith':
                enemy['y'] = 2.5
            elif enemy_type == 'stalker':
                enemy['hiding'] = True
            elif enemy_type == 'faysal':  # Add this condition
                enemy['y'] = 1.2  # Slightly higher than crawlers
                enemy['color'] = 'yellow'  # Force yellow color for Faysal

            self.enemies.append(enemy)
            self.last_enemy_spawn = current_time

    def update_enemies(self):
        """Update enemy behavior"""
        for enemy in self.enemies:
            if not enemy['active']:
                continue

            dx = self.player_x - enemy['x']
            dz = self.player_z - enemy['z']
            distance = math.sqrt(dx*dx + dz*dz)

            if enemy['type'] == 'crawler':
                enemy['behavior_timer'] += 1
                if enemy['behavior_timer'] % 80 < 60:  # Move then pause
                    if distance > 0.8:
                        enemy['x'] += (dx / distance) * enemy['speed']
                        enemy['z'] += (dz / distance) * enemy['speed']

            elif enemy['type'] == 'wraith':
                angle = math.atan2(dz, dx) + math.sin(self.time_offset + enemy['spawn_time']) * 0.6
                enemy['x'] += math.cos(angle) * enemy['speed']
                enemy['z'] += math.sin(angle) * enemy['speed']

                if distance < 4:
                    enemy['y'] = max(0.6, enemy['y'] - 0.08)
                    if enemy['y'] <= 0.6:
                        self.visibility_reduction = 0.4
                        self.visibility_timer = 40
                else:
                    enemy['y'] = min(2.5, enemy['y'] + 0.04)

            elif enemy['type'] == 'stalker':
                if enemy.get('hiding', False):
                    enemy['behavior_timer'] += 1
                    if enemy['behavior_timer'] > 100:
                        enemy['hiding'] = False
                        enemy['behavior_timer'] = 0
                else:
                    if distance < 3:
                        if distance > 0:
                            enemy['x'] -= (dx / distance) * enemy['speed'] * 1.5
                            enemy['z'] -= (dz / distance) * enemy['speed'] * 1.5

            # Add behavior for Faysal enemy
            elif enemy['type'] == 'faysal':
                # Faysal moves in a zig-zag pattern
                enemy['behavior_timer'] += 1
                zigzag = math.sin(self.time_offset * 3 + enemy['spawn_time']) * 0.5
                if distance > 1.5:  # Keep some distance from player
                    angle = math.atan2(dz, dx) + zigzag
                    enemy['x'] += math.cos(angle) * enemy['speed'] * 0.8
                    enemy['z'] += math.sin(angle) * enemy['speed'] * 0.8

    def update_bullets(self):
        """Update bullet positions"""
        for bullet in self.bullets[:]:
            bullet['x'] += math.cos(math.radians(bullet['angle'])) * bullet['speed']
            bullet['z'] += math.sin(math.radians(bullet['angle'])) * bullet['speed']
            bullet['lifetime'] -= 1

            if bullet['lifetime'] <= 0:
                self.bullets.remove(bullet)

    def trigger_faysal_puzzle(self, enemy):
        """Trigger Faysal puzzle if not already in puzzle"""
        if not self.in_puzzle:
            self.in_puzzle = True
            self.puzzle_enemy = enemy
            self.generate_puzzle()

    def check_collisions(self):
        """Check all collision types"""
        # Bullet-enemy collisions
        for bullet in self.bullets[:]:
            for enemy in self.enemies:
                if enemy['active']:
                    dx = bullet['x'] - enemy['x']
                    dz = bullet['z'] - enemy['z']
                    if dx*dx + dz*dz < 1.5:
                        # Trigger puzzle ONLY for Faysal enemy
                        if enemy['type'] == 'faysal':
                            self.trigger_faysal_puzzle(enemy)
                            if bullet in self.bullets:
                                self.bullets.remove(bullet)
                            continue

                        # For all other enemies (including wraith), just deactivate them
                        enemy['active'] = False
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        break

        # Player-enemy collisions
        for enemy in self.enemies:
            if enemy['active']:
                dx = self.player_x - enemy['x']
                dz = self.player_z - enemy['z']
                if dx*dx + dz*dz < 1.8:
                    self.player_health -= 8
                    enemy['active'] = False
                    if self.player_health <= 0:
                        self.game_over = True

        # Player-mine collisions - MODIFIED FOR INSTANT DEATH
        for mine in self.mines:
            dx = self.player_x - mine[0]
            dz = self.player_z - mine[2]
            if dx*dx + dz*dz < 0.8:
                # NEW: Instant death from landmine
                self.game_over = True
                self.landmine_death = True  # Flag that death was caused by landmine

        # Player-end zone collision
        dx = self.player_x - self.end_zone_pos[0]
        dz = self.player_z - self.end_zone_pos[2]
        if dx*dx + dz*dz < 9:  # Larger collision area for bigger goal
            self.level_complete = True

    def update_game(self):
        """Main game update loop"""
        if self.game_over or self.level_complete:
            return

        # Handle puzzle logic
        if self.in_puzzle:
            elapsed = time.time() - self.puzzle_start_time
            if elapsed > PUZZLE_TIME_LIMIT:
                # Time's up, player loses health
                self.player_health -= 25
                self.in_puzzle = False
                if self.player_health <= 0:
                    self.game_over = True
            elif self.puzzle_solved:
                # Puzzle solved, Faysal dies
                if self.puzzle_enemy:
                    self.puzzle_enemy['active'] = False
                self.in_puzzle = False
            return  # Don't update other game elements while in puzzle

        # Normal game updates
        self.time_offset += 0.03

        # Update rain system
        self.update_rain()

        # Check if light trail should become visible
        self.check_light_trail_visibility()

        self.spawn_enemy()
        self.spawn_random_mine()
        self.update_enemies()
        self.update_bullets()
        self.check_collisions()

        if self.visibility_timer > 0:
            self.visibility_timer -= 1
        else:
            self.visibility_reduction = max(0, self.visibility_reduction - 0.025)


    def reset_level(self):
        """Reset current level"""
        self.player_x = 0
        self.player_z = 0
        self.player_health = 100
        self.bullets = []
        self.enemies = []
        self.game_over = False
        self.level_complete = False
        self.visibility_reduction = 0
        self.light_trail_visible = False  # Reset light trail visibility
        self.last_mine_spawn = time.time()

        # Reset rain system
        self.rain_enabled = False
        self.rain_wind_x = 0.0
        self.initialize_rain()

        # Update enemy speeds (in case any enemies are spawned during reset)
        self.update_enemy_speeds()

        # Generate new far goal position
        self.end_zone_pos = [random.uniform(60, 80), 0, random.uniform(60, 80)]
        self.generate_mines()
        self.generate_light_trail()



    def next_level(self):
        """Advance to next level"""
        self.current_level += 1
        self.reset_level()

    def fire_bullet(self):
        """Create a new bullet"""
        bullet = {
            'x': self.player_x,
            'y': self.player_y,
            'z': self.player_z,
            'angle': self.player_angle,
            'speed': 0.8,
            'lifetime': 150  # Longer lifetime for larger world
        }
        self.bullets.append(bullet)

    def generate_puzzle(self):
        """Create a new spiral puzzle for Wraith encounter"""
        self.puzzle_pieces = []
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                piece = PuzzlePiece(row, col)
                piece.rotation = random.randint(0, 3)
                piece.correct_rotation = 0  # All pieces should be at 0 rotation to win
                self.puzzle_pieces.append(piece)
        self.puzzle_start_time = time.time()
        self.puzzle_solved = False


    def handle_puzzle_click(self, mouse_x, mouse_y):
        """Handle mouse clicks on puzzle"""
        if not self.in_puzzle:
            return

        for piece in self.puzzle_pieces:
            if piece.contains_point(mouse_x, mouse_y):
                piece.rotate()
                break

        # Check if puzzle is solved
        self.puzzle_solved = all(piece.is_correct() for piece in self.puzzle_pieces)

    def draw_puzzle(self):
        """Draw the spiral puzzle overlay"""
        if not self.in_puzzle:
            return

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        # Semi-transparent black background
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, 1000, 0, 800)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glColor4f(0, 0, 0, 0.7)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(1000, 0)
        glVertex2f(1000, 800)
        glVertex2f(0, 800)
        glEnd()

        # Draw puzzle pieces
        for piece in self.puzzle_pieces:
            piece.draw()

        # Draw timer
        elapsed = time.time() - self.puzzle_start_time
        time_left = max(0, PUZZLE_TIME_LIMIT - elapsed)

        glColor3f(1, 1, 1)
        glRasterPos2f(450, 100)
        time_text = f"Time: {int(time_left)}s"
        for char in time_text:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(char))

        # Draw instructions
        glRasterPos2f(350, 150)
        instr_text = "Rotate all pieces to 0° position"
        for char in instr_text:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(char))

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)


    def draw_scene(self):
        """Main drawing function"""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(60, 1000/800, 0.1, 300.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        # First-person camera
        look_x = self.player_x + math.cos(math.radians(self.player_angle))
        look_z = self.player_z + math.sin(math.radians(self.player_angle))

        gluLookAt(
            self.player_x, self.player_y, self.player_z,
            look_x, self.player_y, look_z,
            0, 1, 0
        )

        # Draw all game elements
        self.draw_ground()
        for x, z, height, trunk_radius, crown_radius, tree_type in self.trees:
            self.draw_tree(x, z, height, trunk_radius, crown_radius, tree_type)
        self.draw_water_bodies()
        self.draw_animals()
        self.draw_fireflies()
        self.draw_light_trail()
        self.draw_end_zone()
        self.draw_mines()
        self.draw_enemies()
        self.draw_bullets()
        self.draw_rain()
        

        # Apply visibility effects
        if self.visibility_reduction > 0:
            glDisable(GL_DEPTH_TEST)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(0, 0, 0, self.visibility_reduction)

            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            gluOrtho2D(0, 1, 0, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()

            glBegin(GL_QUADS)
            glVertex2f(0, 0)
            glVertex2f(1, 0)
            glVertex2f(1, 1)
            glVertex2f(0, 1)
            glEnd()

            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
            glLoadIdentity()
            glDisable(GL_BLEND)
            glEnable(GL_DEPTH_TEST)

        self.draw_puzzle()
# Global game instance
game = None

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def init_opengl():
    """Initialize OpenGL settings"""
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glClearColor(0.008, 0.015, 0.04, 1.0)  # Very dark night sky

    glMatrixMode(GL_PROJECTION)
    gluPerspective(60, 1000/800, 0.1, 300.0)  # Increased far clipping
    glMatrixMode(GL_MODELVIEW)
    game.setup_lighting()
    game.setup_fog()

def display():
    """Display callback"""
    game.draw_scene()

    # Draw UI overlay
    draw_text(10, 770, f"Level: {game.current_level}")
    draw_text(10, 740, f"Health: {game.player_health}")
    draw_text(10, 710, f"Enemies: {len([e for e in game.enemies if e['active']])}")

    # Add distance to goal indicator
    dx = game.player_x - game.end_zone_pos[0]
    dz = game.player_z - game.end_zone_pos[2]
    distance_to_goal = math.sqrt(dx*dx + dz*dz)
    draw_text(10, 680, f"Distance to Goal: {distance_to_goal:.1f}")


    # Show puzzle status if active
    if game.in_puzzle:
        elapsed = time.time() - game.puzzle_start_time
        time_left = max(0, PUZZLE_TIME_LIMIT - elapsed)
        draw_text(400, 400, f"SOLVE THE PUZZLE! Time: {int(time_left)}s")
        draw_text(350, 370, "Rotate all pieces to 0° position")

    if game.game_over:
        draw_text(350, 400, "GAME OVER - Press R to restart")
    elif game.level_complete:
        draw_text(300, 400, "LEVEL COMPLETE - Press N for next level")
    elif game.game_paused:
        draw_text(400, 400, "PAUSED - Press P to continue")

    draw_text(10, 80, "WASD: Move, Mouse: Look Around, Click: Shoot, P: Pause")
    draw_text(10, 55, "B: Toggle Rain")
    draw_text(10, 30, "Explore the forest to discover the goal!")

    if game.game_over or game.level_complete or game.game_paused or game.in_puzzle:
        glutSetCursor(GLUT_CURSOR_LEFT_ARROW)  # restore normal cursor
    else:
        glutSetCursor(GLUT_CURSOR_NONE)  # hide during gameplay

    glutSwapBuffers()

def keyboardListener(key, x, y):
    """Handle keyboard input"""
    global game

    if key == b'r':
        if game.game_over:
            game.current_level = 1
            game.reset_level()
        return

    if key == b'p':
        game.game_paused = not game.game_paused
        return

    if key == b'n' and game.level_complete:
        game.next_level()
        return

    # Rain toggle - works even when game is paused/over
    if key == b'b':
        game.rain_enabled = not game.rain_enabled
        if game.rain_enabled:
            game.initialize_rain()  # Reinitialize rain drops

        # Update enemy speeds when rain is toggled
        game.update_enemy_speeds()
        return

    if game.game_over or game.level_complete or game.game_paused:
        return

    # Player movement - increased bounds for larger world
    if key == b'w':
        new_x = game.player_x + math.cos(math.radians(game.player_angle)) * game.player_speed
        new_z = game.player_z + math.sin(math.radians(game.player_angle)) * game.player_speed
        if abs(new_x) < 90 and abs(new_z) < 90:  # Larger movement bounds
            game.player_x = new_x
            game.player_z = new_z

    if key == b's':
        new_x = game.player_x - math.cos(math.radians(game.player_angle)) * game.player_speed
        new_z = game.player_z - math.sin(math.radians(game.player_angle)) * game.player_speed
        if abs(new_x) < 90 and abs(new_z) < 90:  # Larger movement bounds
            game.player_x = new_x
            game.player_z = new_z

    if key == b'd':
        game.player_angle += 3
        game.gun_angle = game.player_angle

    if key == b'a':
        game.player_angle -= 3
        game.gun_angle = game.player_angle


def mouseListener(button, state, x, y):
    """Handle mouse input"""
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        if game.in_puzzle:
            game.handle_puzzle_click(x, y)
        elif not (game.game_over or game.level_complete or game.game_paused):
            game.fire_bullet()


def idle():
    """Idle callback for continuous updates"""
    game.update_game()


    glutPostRedisplay()

def showScreen():
    """Wrapper for display function"""
    display()

def main():
    """Main function"""
    global game

    # Initialize game instance
    game = WhisperingForestGame()

    # Initialize GLUT
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    wind = glutCreateWindow(b"Whispering Forest Escape ")

    # Enable depth testing for 3D
    glEnable(GL_DEPTH_TEST)

    # Set up callbacks
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutMouseFunc(mouseListener)
    glutSetCursor(GLUT_CURSOR_LEFT_ARROW)  # Show normal cursor

    glutIdleFunc(idle)

    glutMainLoop()

if __name__ == "__main__":
    main()
wwwwwwwww