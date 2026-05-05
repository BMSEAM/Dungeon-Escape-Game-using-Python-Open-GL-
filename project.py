from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import math

# ══════════════════════════════════════════════
#  STATS SUMMARY
#  LEVEL 1 – Player: 5 lives, 10 miss limit
#            Slimes: speed 0.35, 1 hit kill
#            Giant:  3 hits, speed 0.6
#  LEVEL 2 – Player: 7 lives, 20 ammo, shield(E), dash(Space)
#            Golem:  speed 0.3(chase) 0.45(patrol), 2 hits, fires every ~5sec
#  LEVEL 3 – Player: player_hp=100, loses 8 per fireball, 0.3/frame from boss touch
#            Boss:   100 HP, 3 phases, fireballs + minions + rotating pillars
#            Win:    Shoot boss 100 times → VICTORY screen, game stops
# ══════════════════════════════════════════════

current_level = 1
game_state    = "playing"   # "playing" / "dead" / "gameclear"

# ── CAMERA ────────────────────────────────────
view_mode    = "third"
orbit_angle  = 45
orbit_height = 900
orbit_radius = 900
FOV          = 80

# ── PLAYER ────────────────────────────────────
HERO_SCALE    = 3.0
hero_pos      = [0, 0, 0]
hero_facing   = 0
lives         = 5
score         = 0
missed_total  = 0
is_dead       = False
auto_fire     = False
scan_vision   = False
shot_ticker   = 0
SHOT_INTERVAL = 8

# ── SCENE ─────────────────────────────────────
FIELD_SIZE = 650

# ── PLAYER BULLETS ────────────────────────────
SHOT_SPEED  = 11
BULLET_SIZE = 9
shot_list   = []

# ── ENEMY BULLETS ─────────────────────────────
enemy_shot_list  = []
ENEMY_SHOT_SPEED = 3

# ── LEVEL 1 VARS ──────────────────────────────
foe_list        = []
FOE_SPEED       = 0.04          # reduced speed for level 1
kill_count      = 0
giant_spawned   = False
giant_alive     = False
giant_hp        = 3
giant_pos       = [300, 300]
giant_blob      = 7.0
giant_expanding = True
key_spawned     = False
key_pos         = [0, 0]
key_collected   = False
exit_open       = False

# ── LEVEL 2 VARS ──────────────────────────────
golem_list          = []
GOLEM_CHASE_SPEED   = 0.04      # reduced further for level 2
GOLEM_PATROL_SPEED  = 0.07      # reduced further for level 2
golem_key_spawned   = False
golem_key_collected = False
golem_key_pos       = [0, 0]
ammo_pickup_list    = []
ammo_timer          = 0
ammo                = 20
MAX_AMMO            = 20
shield_active       = False
shield_timer        = 0
SHIELD_DURATION     = 200       # ~3.3 sec protection
shield_cooldown     = 0
SHIELD_MAX_CD       = 240

# ── LEVEL 3 VARS ──────────────────────────────
# POWER CHART (easier + more dragon features):
#   Boss HP        = 60   (2 dmg per bullet → 30 shots to kill)
#   Fireball dmg   = 5    per hit (was 8)
#   Fireball speed = 3.5  (was 5.5, easier to dodge)
#   Boss touch     = 0.15 per frame (was 0.3)
#   Pillar touch   = 0.2  per frame (was 0.4)
#   Minion touch   = 0.15 per frame + minion dies on touch
#   Phase3 speed   = 2.0  (was 3.5)
#   Player lives   = 7    (was 5)
#   Health pickup  = green sphere, restores 30 HP, spawns every 10 sec
#   Dragon ROAR    = Phase2+ knocks hero back + red flash
#   Dragon STOMP   = Phase3 sends ring of cubes outward as shockwave
boss_hp          = 60
boss_max_hp      = 60
boss_pos         = [0, 400]
boss_angle       = 0
boss_phase       = 1
boss_fire_timer  = 0
boss_fireballs   = []
pillar_angles    = [0, 90, 180, 270]
PILLAR_ORBIT     = 320
player_hp        = 100
player_max_hp    = 100
minion_list_l3   = []
gameclear_timer  = 0
# Dragon special abilities
roar_timer       = 0
roar_active      = 0       # frames of roar flash remaining
stomp_timer      = 0
stomp_ring       = []      # list of {x,y,r} expanding shockwave rings
# Health pickups
hp_pickup_list   = []
hp_pickup_timer  = 0

# ══════════════════════════════════════════════
#  VECTOR HELPERS
# ══════════════════════════════════════════════
def forward_vector():
    return -math.sin(math.radians(hero_facing)), math.cos(math.radians(hero_facing))

def right_vector():
    fx, fy = forward_vector()
    return fy, -fx

def bullet_direction():
    fx, fy = forward_vector()
    return math.degrees(math.atan2(fy, fx))

def muzzle_position():
    S = HERO_SCALE
    fx, fy = forward_vector()
    rx, ry = right_vector()
    return (hero_pos[0]-rx*(7.8*S)+fx*(16.0*S),
            hero_pos[1]-ry*(7.8*S)+fy*(16.0*S),
            -40+19.2*S)

# ══════════════════════════════════════════════
#  DRAW TEXT
# ══════════════════════════════════════════════
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18, color=(1,1,1)):
    glColor3f(*color)
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text: glutBitmapCharacter(font, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION); glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

# ══════════════════════════════════════════════
#  CAMERA
# ══════════════════════════════════════════════
def setupCamera():
    glMatrixMode(GL_PROJECTION); glLoadIdentity()
    gluPerspective(FOV, 1.25, 0.1, 6000)
    glMatrixMode(GL_MODELVIEW); glLoadIdentity()
    if view_mode == "third":
        cx = orbit_radius*math.cos(math.radians(orbit_angle))
        cy = orbit_radius*math.sin(math.radians(orbit_angle))
        gluLookAt(cx, cy, orbit_height, 0, 0, 0, 0, 0, 1)
    else:
        fx, fy = forward_vector()
        ex, ey, ez = hero_pos[0], hero_pos[1], -40+24*HERO_SCALE
        tx, ty, tz = ex+fx*500, ey+fy*500, ez
        if auto_fire and scan_vision:
            ex -= fx*60; ey -= fy*60; ez += 30; tz = ez-40
        gluLookAt(ex, ey, ez, tx, ty, tz, 0, 0, 1)

# ══════════════════════════════════════════════
#  HERO RENDER
# ══════════════════════════════════════════════
def render_hero():
    S = HERO_SCALE
    if view_mode == "first" and not is_dead:
        glPushMatrix(); glLoadIdentity(); glTranslatef(0, -10, -20)
        for tx2 in [-4.5*S, 4.5*S]:
            glPushMatrix(); glColor3f(0.95,0.78,0.65)
            glTranslatef(tx2,-3.0*S,-2.0*S); glRotatef(180,1,0,0)
            gluCylinder(gluNewQuadric(),2.0*S,1.5*S,11*S,10,10); glPopMatrix()
        glPushMatrix(); glColor3f(0.35,0.35,0.35)
        glTranslatef(0,-2.2*S,-3.2*S); glRotatef(180,1,0,0)
        gluCylinder(gluNewQuadric(),1.5*S,1.5*S,18*S,10,10); glPopMatrix()
        glPopMatrix(); return

    glPushMatrix()
    glTranslatef(hero_pos[0], hero_pos[1], -40)
    if not is_dead: glRotatef(hero_facing, 0, 0, 1)
    else:           glRotatef(-90, 1, 0, 0)
    # Legs
    for sx in [-3.0*S, 3.0*S]:
        glPushMatrix(); glColor3f(0.75,0.05,0.05); glTranslatef(sx,0,0)
        gluCylinder(gluNewQuadric(),2.1*S,1.5*S,12*S,10,10); glPopMatrix()
    # Torso
    glPushMatrix(); glTranslatef(0,0,18*S); glColor3f(0.08,0.12,0.55)
    glScalef(8*S,5.5*S,11*S); glutSolidCube(1.0); glPopMatrix()
    # Head
    glPushMatrix(); glColor3f(0.95,0.78,0.65); glTranslatef(0,0,30*S)
    gluSphere(gluNewQuadric(),3.8*S,20,20); glPopMatrix()
    # Arms
    for sx, ln in [(6.2*S,4.5*S),(-6.2*S,4.0*S)]:
        glPushMatrix(); glColor3f(0.95,0.78,0.65); glTranslatef(sx,0,20*S)
        glRotatef(90,1,0,0); gluCylinder(gluNewQuadric(),1.9*S,1.4*S,ln,10,10); glPopMatrix()
    # Gun
    glPushMatrix(); glColor3f(0.35,0.35,0.35); glTranslatef(-7.8*S,2.0*S,19.2*S)
    glRotatef(-90,1,0,0); gluCylinder(gluNewQuadric(),1.3*S,1.1*S,4.0*S,10,10); glPopMatrix()
    glPushMatrix(); glColor3f(0.35,0.35,0.35); glTranslatef(-7.8*S,6.0*S,19.2*S)
    glRotatef(-90,1,0,0); gluCylinder(gluNewQuadric(),0.9*S,0.8*S,10.0*S,10,10); glPopMatrix()
    # Shield bubble – large bright blue sphere (Level 2 only)
    if shield_active:
        glPushMatrix(); glTranslatef(0,0,15*S)
        glColor3f(0.0, 0.5, 1.0)
        gluSphere(gluNewQuadric(), 15*S, 20, 20)
        glPopMatrix()
    glPopMatrix()

# ══════════════════════════════════════════════
#  FLOOR + WALLS
# ══════════════════════════════════════════════
def draw_arena(fc=((1,1,1),(0.78,0.68,0.98))):
    ts = (2*FIELD_SIZE)/20
    for col in range(20):
        for row in range(20):
            glColor3f(*fc[(col+row)%2])
            tx2=-FIELD_SIZE+col*ts; ty=-FIELD_SIZE+row*ts
            glBegin(GL_QUADS)
            glVertex3f(tx2,ty,-40); glVertex3f(tx2+ts,ty,-40)
            glVertex3f(tx2+ts,ty+ts,-40); glVertex3f(tx2,ty+ts,-40)
            glEnd()
    fz,wt=-40,120
    for wc,vs in zip(
        [(0,0.9,0.9),(0.95,0.95,0.95),(0.4,0.9,0.4),(0.1,0.1,0.95)],
        [[(-FIELD_SIZE,-FIELD_SIZE,fz),(-FIELD_SIZE,FIELD_SIZE,fz),(-FIELD_SIZE,FIELD_SIZE,wt),(-FIELD_SIZE,-FIELD_SIZE,wt)],
         [( FIELD_SIZE,-FIELD_SIZE,fz),( FIELD_SIZE,FIELD_SIZE,fz),( FIELD_SIZE,FIELD_SIZE,wt),( FIELD_SIZE,-FIELD_SIZE,wt)],
         [(-FIELD_SIZE, FIELD_SIZE,fz),( FIELD_SIZE,FIELD_SIZE,fz),( FIELD_SIZE,FIELD_SIZE,wt),(-FIELD_SIZE, FIELD_SIZE,wt)],
         [(-FIELD_SIZE,-FIELD_SIZE,fz),( FIELD_SIZE,-FIELD_SIZE,fz),( FIELD_SIZE,-FIELD_SIZE,wt),(-FIELD_SIZE,-FIELD_SIZE,wt)]]):
        glColor3f(*wc); glBegin(GL_QUADS)
        for v in vs: glVertex3f(*v)
        glEnd()

# ══════════════════════════════════════════════
#  PLAYER BULLET
# ══════════════════════════════════════════════
class Projectile:
    def __init__(self,px,py,pz,direction,auto=False):
        self.px=px; self.py=py; self.pz=pz
        self.direction=direction; self.active=True; self.hit=False; self.auto=auto
    def advance(self):
        self.px+=SHOT_SPEED*math.cos(math.radians(self.direction))
        self.py+=SHOT_SPEED*math.sin(math.radians(self.direction))
        if abs(self.px)>FIELD_SIZE or abs(self.py)>FIELD_SIZE: self.active=False
    def render(self):
        glPushMatrix(); glColor3f(1.0,0.45,0.0)
        glTranslatef(self.px,self.py,self.pz); glutSolidCube(BULLET_SIZE); glPopMatrix()

def launch_shot(auto=False):
    global ammo
    if current_level==2 and not auto:
        if ammo<=0: return
        ammo-=1
    sx,sy,sz=muzzle_position()
    shot_list.append(Projectile(sx,sy,sz,bullet_direction(),auto=auto))

# ══════════════════════════════════════════════
#  ENEMY BULLET
# ══════════════════════════════════════════════
class EnemyProjectile:
    def __init__(self,px,py,pz,dx,dy,color=(0.8,0.3,0.0)):
        self.px=px; self.py=py; self.pz=pz
        self.dx=dx; self.dy=dy; self.active=True; self.color=color
    def advance(self):
        self.px+=self.dx; self.py+=self.dy
        if abs(self.px)>FIELD_SIZE or abs(self.py)>FIELD_SIZE: self.active=False
    def render(self):
        glPushMatrix(); glColor3f(*self.color)
        glTranslatef(self.px,self.py,self.pz); glutSolidCube(14); glPopMatrix()

# ══════════════════════════════════════════════
#  LEVEL 1 – SLIME
# ══════════════════════════════════════════════
class Foe:
    def __init__(self): self.respawn()
    def respawn(self):
        span=(FIELD_SIZE-45)*2-90
        while True:
            self.fx=-FIELD_SIZE+45+random.random()*span
            self.fy=-FIELD_SIZE+45+random.random()*span
            if abs(self.fx)>180 or abs(self.fy)>180: break
        self.blob_size=3; self.expanding=True
    def update(self):
        if key_collected: return
        dx=hero_pos[0]-self.fx; dy=hero_pos[1]-self.fy
        dist=math.sqrt(dx*dx+dy*dy)
        if dist!=0: self.fx+=FOE_SPEED*dx/dist; self.fy+=FOE_SPEED*dy/dist
        if self.expanding:
            self.blob_size+=0.005
            if self.blob_size>=8: self.expanding=False
        else:
            self.blob_size-=0.005
            if self.blob_size<=5: self.expanding=True
    def render(self):
        br=self.blob_size*3
        glPushMatrix(); glTranslatef(self.fx,self.fy,-40)
        # Skull head
        glColor3f(0.6,0.0,0.8)
        glPushMatrix(); glTranslatef(0,0,br*3.2)
        gluSphere(gluNewQuadric(),br*0.9,14,14); glPopMatrix()
        # Eye sockets
        glColor3f(0.1,0.0,0.15)
        for ex2 in [-br*0.3, br*0.3]:
            glPushMatrix(); glTranslatef(ex2,br*0.85,br*3.45)
            glScalef(br*0.25,br*0.1,br*0.25); glutSolidCube(1); glPopMatrix()
        # Spine cylinder body
        glColor3f(0.55,0.0,0.75)
        glPushMatrix(); glTranslatef(0,0,br*1.2)
        gluCylinder(gluNewQuadric(),br*0.22,br*0.22,br*2.0,8,6); glPopMatrix()
        # Ribcage – 3 pairs of angled cylinders
        glColor3f(0.65,0.0,0.85)
        for rz,ra in [(br*3.0,40),(br*2.6,35),(br*2.2,30)]:
            for side in [-1,1]:
                glPushMatrix(); glTranslatef(0,0,rz)
                glRotatef(side*ra,0,0,1)
                gluCylinder(gluNewQuadric(),br*0.1,br*0.1,br*1.1,6,4); glPopMatrix()
        # Pelvis
        glColor3f(0.5,0.0,0.7)
        glPushMatrix(); glTranslatef(0,0,br*1.1)
        glScalef(br*1.1,br*0.5,br*0.35); glutSolidCube(1); glPopMatrix()
        # Arms
        for sx in [-1,1]:
            glColor3f(0.6,0.0,0.8)
            glPushMatrix(); glTranslatef(sx*br*0.9,0,br*2.8)
            glRotatef(90,0,1,0)
            gluCylinder(gluNewQuadric(),br*0.15,br*0.15,br*0.9,8,4); glPopMatrix()
            glColor3f(0.5,0.0,0.65)
            glPushMatrix(); glTranslatef(sx*br*0.9,0,br*2.0)
            glRotatef(90,0,1,0)
            gluCylinder(gluNewQuadric(),br*0.12,br*0.12,br*0.9,8,4); glPopMatrix()
        # Legs
        for lx in [-br*0.3, br*0.3]:
            glColor3f(0.55,0.0,0.72)
            glPushMatrix(); glTranslatef(lx,0,br*0.6)
            gluCylinder(gluNewQuadric(),br*0.15,br*0.15,br*0.65,8,4); glPopMatrix()
            glColor3f(0.45,0.0,0.60)
            glPushMatrix(); glTranslatef(lx,0,0)
            gluCylinder(gluNewQuadric(),br*0.12,br*0.12,br*0.65,8,4); glPopMatrix()
        glPopMatrix()

# ══════════════════════════════════════════════
#  LEVEL 2 – GOLEM
#  hp=2  (yellow dot=full, red dot=1 hit left)
#  Takes 2 bullets to kill
#  Fires only when within 450 units
#  Slow chase 0.30, slow patrol 0.45
# ══════════════════════════════════════════════
class Golem:
    def __init__(self,gx,gy,patrol=False):
        self.gx=gx; self.gy=gy; self.patrol=patrol
        self.dir=random.choice([1,-1])
        self.fire_timer=random.randint(380,560)  # longer first delay
        self.alive=True; self.hp=2
    def update(self):
        if not self.alive: return
        dx=hero_pos[0]-self.gx; dy=hero_pos[1]-self.gy
        dist=math.sqrt(dx*dx+dy*dy)
        if self.patrol:
            if dist<400:
                if dist!=0:
                    self.gx+=GOLEM_CHASE_SPEED*dx/dist
                    self.gy+=GOLEM_CHASE_SPEED*dy/dist
            else:
                self.gx+=GOLEM_PATROL_SPEED*self.dir
                if abs(self.gx)>FIELD_SIZE-80: self.dir*=-1
        else:
            if dist!=0:
                self.gx+=GOLEM_CHASE_SPEED*dx/dist
                self.gy+=GOLEM_CHASE_SPEED*dy/dist
        # Only fire when close enough
        if dist<450:
            self.fire_timer-=1
            if self.fire_timer<=0:
                self.fire_timer=random.randint(380,560)
                if dist!=0:
                    ndx=(dx/dist)*ENEMY_SHOT_SPEED
                    ndy=(dy/dist)*ENEMY_SHOT_SPEED
                    enemy_shot_list.append(
                        EnemyProjectile(self.gx,self.gy,30,ndx,ndy,(0.9,0.3,0.0)))
    def render(self):
        if not self.alive: return
        glPushMatrix(); glTranslatef(self.gx,self.gy,0)
        # Body
        glColor3f(0.5,0.4,0.3)
        glPushMatrix(); glTranslatef(0,0,55); glScalef(40,40,70); glutSolidCube(1); glPopMatrix()
        # Head
        glColor3f(0.6,0.5,0.35)
        glPushMatrix(); glTranslatef(0,0,105); gluSphere(gluNewQuadric(),22,16,16); glPopMatrix()
        # Red eyes
        glColor3f(1.0,0.0,0.0)
        for ex2 in [-8,8]:
            glPushMatrix(); glTranslatef(ex2,22,110); glutSolidCube(6); glPopMatrix()
        # Arms
        for sx in [-30,30]:
            glPushMatrix(); glColor3f(0.5,0.4,0.3); glTranslatef(sx,0,70)
            glRotatef(90,0,1,0); gluCylinder(gluNewQuadric(),10,8,30,10,10); glPopMatrix()
        # HP indicator above head: yellow=2hp, red=1hp
        glPushMatrix(); glTranslatef(0,0,145)
        glColor3f(1.0,1.0,0.0) if self.hp==2 else glColor3f(1.0,0.0,0.0)
        glutSolidCube(14); glPopMatrix()
        glPopMatrix()

# ══════════════════════════════════════════════
#  LEVEL 2 – AMMO PICKUP (cyan sphere)
# ══════════════════════════════════════════════
class AmmoPickup:
    def __init__(self):
        self.px=random.randint(-int(FIELD_SIZE)+80,int(FIELD_SIZE)-80)
        self.py=random.randint(-int(FIELD_SIZE)+80,int(FIELD_SIZE)-80)
        self.active=True
    def render(self):
        if not self.active: return
        glPushMatrix(); glColor3f(0.0,1.0,1.0)
        glTranslatef(self.px,self.py,15)
        gluSphere(gluNewQuadric(),18,12,12); glPopMatrix()

# ══════════════════════════════════════════════
#  LEVEL 3 – MINION (small red chaser)
# ══════════════════════════════════════════════
class Minion:
    def __init__(self):
        a=random.random()*360
        self.mx=math.cos(math.radians(a))*480
        self.my=math.sin(math.radians(a))*480
        self.alive=True
    def update(self):
        dx=hero_pos[0]-self.mx; dy=hero_pos[1]-self.my
        dist=math.sqrt(dx*dx+dy*dy)
        if dist!=0: self.mx+=0.6*dx/dist; self.my+=0.6*dy/dist
    def render(self):
        if not self.alive: return
        glPushMatrix(); glTranslatef(self.mx,self.my,-10)
        glColor3f(0.9,0.1,0.1); gluSphere(gluNewQuadric(),22,14,14); glPopMatrix()

# ══════════════════════════════════════════════
#  DRAGON BOSS (Level 3)
# ══════════════════════════════════════════════
def draw_dragon(bx,by):
    glPushMatrix(); glTranslatef(bx,by,0)
    dx=hero_pos[0]-bx; dy=hero_pos[1]-by
    glRotatef(math.degrees(math.atan2(dy,dx))-90,0,0,1)
    glScalef(4.5,4.5,4.5)
    # Body
    glColor3f(0.7,0.0,0.0)
    gluCylinder(gluNewQuadric(),18,12,70,20,20)
    # Head
    glPushMatrix(); glTranslatef(0,0,80)
    glColor3f(0.85,0.05,0.05); gluSphere(gluNewQuadric(),22,20,20)
    # Eyes
    glColor3f(1.0,1.0,0.0)
    for ex2 in [-7,7]:
        glPushMatrix(); glTranslatef(ex2,20,5); glScalef(2,0.5,0.5)
        glutSolidCube(9); glPopMatrix()
    glPopMatrix()
    # Wings
    for sx,ang in [(-1,-45),(1,45)]:
        glPushMatrix(); glTranslatef(sx*20,0,38); glRotatef(ang,0,1,0)
        glColor3f(0.55,0.0,0.0); gluCylinder(gluNewQuadric(),7,1,65,10,10); glPopMatrix()
    # Horns
    glPushMatrix(); glTranslatef(0,0,97)
    for hx in [-9,9]:
        glPushMatrix(); glTranslatef(hx,0,0); glRotatef(45,0,1,0)
        glColor3f(0.15,0.15,0.15)
        gluCylinder(gluNewQuadric(),4,0,32,10,10); glPopMatrix()
    glPopMatrix()
    glPopMatrix()

# ══════════════════════════════════════════════
#  ROTATING PILLARS (Level 3 hazard)
# ══════════════════════════════════════════════
def draw_pillars():
    for pa in pillar_angles:
        px2=math.cos(math.radians(pa))*PILLAR_ORBIT
        py2=math.sin(math.radians(pa))*PILLAR_ORBIT
        glPushMatrix(); glTranslatef(px2,py2,-40)
        glColor3f(0.55,0.28,0.0)
        gluCylinder(gluNewQuadric(),16,16,170,16,16)
        glTranslatef(0,0,170); glColor3f(0.85,0.5,0.1)
        glutSolidCube(32); glPopMatrix()

# ══════════════════════════════════════════════
#  HP BARS (Level 3) – drawn in 2D ortho
# ══════════════════════════════════════════════
def draw_hp_bars():
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0,1000,0,800)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    # Boss HP bar (top centre, red)
    for c,fv in [((0.3,0,0),1.0),((1.0,0,0),max(0.0,boss_hp/boss_max_hp))]:
        glColor3f(*c); glBegin(GL_QUADS)
        glVertex3f(250,758,0); glVertex3f(250+500*fv,758,0)
        glVertex3f(250+500*fv,778,0); glVertex3f(250,778,0); glEnd()
    # Player HP bar (bottom-left, green)
    for c,fv in [((0,0.3,0),1.0),((0,1.0,0),max(0.0,player_hp/player_max_hp))]:
        glColor3f(*c); glBegin(GL_QUADS)
        glVertex3f(10,40,0); glVertex3f(10+220*fv,40,0)
        glVertex3f(10+220*fv,56,0); glVertex3f(10,56,0); glEnd()
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)

# ══════════════════════════════════════════════
#  INIT FUNCTIONS
# ══════════════════════════════════════════════
def init_level1():
    global foe_list,kill_count,giant_spawned,giant_alive,giant_hp,giant_pos
    global key_spawned,key_pos,key_collected,exit_open
    global lives,score,missed_total,is_dead,shot_list,enemy_shot_list
    global auto_fire,scan_vision,shot_ticker,hero_pos,hero_facing,game_state
    foe_list=[Foe() for _ in range(5)]
    kill_count=0; giant_spawned=False; giant_alive=False; giant_hp=3; giant_pos=[300,300]
    key_spawned=False; key_pos=[0,0]; key_collected=False; exit_open=False
    lives=5; score=0; missed_total=0; is_dead=False
    shot_list=[]; enemy_shot_list=[]
    auto_fire=False; scan_vision=False; shot_ticker=0
    hero_pos=[0,0,0]; hero_facing=0; game_state="playing"

def init_level2():
    global golem_list,enemy_shot_list,ammo_pickup_list
    global golem_key_spawned,golem_key_collected,golem_key_pos
    global ammo,shield_active,shield_timer,shield_cooldown
    global lives,score,missed_total,is_dead,shot_list
    global auto_fire,scan_vision,shot_ticker,hero_pos,hero_facing,ammo_timer,game_state
    golem_list=[
        Golem(-350,  350, patrol=True),
        Golem( 350, -350, patrol=True),
        Golem(   0,  450, patrol=True),
        Golem(-430, -150, patrol=False),
        Golem( 430,  150, patrol=False),
    ]
    enemy_shot_list=[]
    ammo_pickup_list=[AmmoPickup(), AmmoPickup()]   # 2 pickups at start
    golem_key_spawned=False; golem_key_collected=False; golem_key_pos=[0,0]
    ammo=MAX_AMMO; shield_active=False; shield_timer=0; shield_cooldown=0
    lives=7; score=0; missed_total=0; is_dead=False
    shot_list=[]; auto_fire=False; scan_vision=False; shot_ticker=0; ammo_timer=0
    hero_pos=[0,0,0]; hero_facing=0; game_state="playing"

def init_level3():
    global boss_hp,boss_pos,boss_angle,boss_phase,boss_fire_timer
    global boss_fireballs,pillar_angles,player_hp,minion_list_l3,gameclear_timer
    global lives,score,is_dead,shot_list,enemy_shot_list
    global auto_fire,scan_vision,shot_ticker,hero_pos,hero_facing,game_state
    global roar_timer,roar_active,stomp_timer,stomp_ring,hp_pickup_list,hp_pickup_timer
    boss_hp=60; boss_max_hp=60; boss_pos=[0,400]; boss_angle=0
    boss_phase=1; boss_fire_timer=0
    boss_fireballs=[]; pillar_angles=[0,90,180,270]; player_hp=100
    minion_list_l3=[]; lives=7; score=0; is_dead=False; gameclear_timer=0
    roar_timer=0; roar_active=0; stomp_timer=0; stomp_ring=[]; hp_pickup_list=[]; hp_pickup_timer=0
    shot_list=[]; enemy_shot_list=[]
    auto_fire=False; scan_vision=False; shot_ticker=0
    hero_pos=[0,-550,0]; hero_facing=0; game_state="playing"

def constrain_hero():
    m=20
    hero_pos[0]=max(-FIELD_SIZE+m,min(hero_pos[0],FIELD_SIZE-m))
    hero_pos[1]=max(-FIELD_SIZE+m,min(hero_pos[1],FIELD_SIZE-m))

# ══════════════════════════════════════════════
#  UPDATE LEVEL 1
# ══════════════════════════════════════════════
def update_level1():
    global shot_list,missed_total,is_dead,score,kill_count
    global giant_spawned,giant_alive,giant_hp,giant_pos,giant_blob,giant_expanding
    global key_spawned,key_pos,key_collected,exit_open
    global lives,game_state,current_level,shot_ticker,hero_facing
    if is_dead: return
    # Advance bullets
    alive=[]
    for s in shot_list:
        s.advance()
        if s.active:
            hit=False
            for f in foe_list:
                if math.sqrt((s.px-f.fx)**2+(s.py-f.fy)**2)<32:
                    score+=1; kill_count+=1; s.active=False; hit=True; f.respawn(); break
            if not hit and giant_alive:
                if math.sqrt((s.px-giant_pos[0])**2+(s.py-giant_pos[1])**2)<55:
                    giant_hp-=1; s.active=False
                    if giant_hp<=0:
                        giant_alive=False; score+=5; kill_count+=1
                        key_spawned=True; key_pos=[0,0]
            if s.active: alive.append(s)
        else:
            if not s.hit and not s.auto:
                missed_total+=1
                if missed_total>=10: is_dead=True
    shot_list=alive
    # Slimes
    for f in foe_list:
        f.update()
        if not key_collected:
            if math.sqrt((f.fx-hero_pos[0])**2+(f.fy-hero_pos[1])**2)<50:
                lives-=1; f.respawn()
                if lives<=0: is_dead=True
    # Giant spawn
    if kill_count>=5 and not giant_spawned:
        giant_spawned=True; giant_alive=True; giant_hp=3
    # Giant movement
    if giant_alive:
        dx=hero_pos[0]-giant_pos[0]; dy=hero_pos[1]-giant_pos[1]
        dist=math.sqrt(dx*dx+dy*dy)
        if dist!=0: giant_pos[0]+=0.20*dx/dist; giant_pos[1]+=0.20*dy/dist
        if dist<65: lives-=1; giant_pos=[300,300]
        if lives<=0: is_dead=True
        if giant_expanding:
            giant_blob+=0.01
            if giant_blob>=9: giant_expanding=False
        else:
            giant_blob-=0.01
            if giant_blob<=6: giant_expanding=True
    # Key pickup
    if key_spawned and not key_collected:
        if math.sqrt((hero_pos[0]-key_pos[0])**2+(hero_pos[1]-key_pos[1])**2)<60:
            key_collected=True; exit_open=True
    # Exit trigger (left wall)
    if exit_open:
        if hero_pos[0]<-FIELD_SIZE+80 and abs(hero_pos[1])<150:
            current_level=2; init_level2(); return
    # Cheat auto-fire
    if auto_fire:
        hero_facing+=1.5 if view_mode=="third" else 0.4
        shot_ticker+=1
        if shot_ticker>=SHOT_INTERVAL:
            shot_ticker=0; fx,fy=forward_vector()
            for f in foe_list:
                ddx=f.fx-hero_pos[0]; ddy=f.fy-hero_pos[1]
                dist=math.sqrt(ddx*ddx+ddy*ddy)
                if dist==0: continue
                if fx*(ddx/dist)+fy*(ddy/dist)>=math.cos(math.radians(15)):
                    launch_shot(auto=True)
    if is_dead: game_state="dead"

# ══════════════════════════════════════════════
#  UPDATE LEVEL 2
# ══════════════════════════════════════════════
def update_level2():
    global shot_list,enemy_shot_list,missed_total,is_dead,score
    global golem_key_spawned,golem_key_collected,lives,game_state,current_level
    global shield_active,shield_timer,shield_cooldown,ammo_pickup_list,ammo_timer,ammo
    global shot_ticker,hero_facing
    if is_dead: return

    # Shield timer
    if shield_active:
        shield_timer+=1
        if shield_timer>=SHIELD_DURATION:
            shield_active=False; shield_timer=0; shield_cooldown=SHIELD_MAX_CD
    elif shield_cooldown>0:
        shield_cooldown-=1

    # Player bullets
    alive=[]
    for s in shot_list:
        s.advance()
        if s.active:
            hit=False
            for g in golem_list:
                if g.alive and math.sqrt((s.px-g.gx)**2+(s.py-g.gy)**2)<45:
                    g.hp-=1
                    if g.hp<=0: g.alive=False; score+=1
                    s.active=False; hit=True; break
            if s.active: alive.append(s)
        else:
            if not s.hit and not s.auto:
                missed_total+=1
                if missed_total>=25: is_dead=True
    shot_list=alive

    # Enemy bullets
    alive_e=[]
    for es in enemy_shot_list:
        es.advance()
        if es.active:
            if math.sqrt((es.px-hero_pos[0])**2+(es.py-hero_pos[1])**2)<40:
                es.active=False
                if not shield_active:   # shield fully blocks bullet
                    lives-=1
                    if lives<=0: is_dead=True
            else: alive_e.append(es)
    enemy_shot_list[:]=alive_e

    # Ammo pickups
    ammo_timer+=1
    if ammo_timer>=900: ammo_timer=0; ammo_pickup_list.append(AmmoPickup())
    for pk in ammo_pickup_list:
        if pk.active and math.sqrt((pk.px-hero_pos[0])**2+(pk.py-hero_pos[1])**2)<40:
            pk.active=False; ammo=min(ammo+8,MAX_AMMO)
    ammo_pickup_list=[pk for pk in ammo_pickup_list if pk.active]

    # Golem update + touch damage
    for g in golem_list: g.update()
    for g in golem_list:
        if g.alive and math.sqrt((g.gx-hero_pos[0])**2+(g.gy-hero_pos[1])**2)<55:
            if not shield_active: lives-=1
            if lives<=0: is_dead=True
            # Bounce golem away
            g.gx+=random.uniform(-130,130); g.gy+=random.uniform(-130,130)

    # All golems dead → key spawns at centre
    if all(not g.alive for g in golem_list) and not golem_key_spawned:
        golem_key_spawned=True

    # Key pickup
    if golem_key_spawned and not golem_key_collected:
        if math.sqrt((hero_pos[0]-golem_key_pos[0])**2+(hero_pos[1]-golem_key_pos[1])**2)<70:
            golem_key_collected=True

    # Exit trigger (right wall)
    if golem_key_collected:
        if hero_pos[0]>FIELD_SIZE-80 and abs(hero_pos[1])<150:
            current_level=3; init_level3(); return

    # Cheat auto-fire
    if auto_fire:
        hero_facing+=1.5; shot_ticker+=1
        if shot_ticker>=SHOT_INTERVAL:
            shot_ticker=0; fx,fy=forward_vector()
            for g in golem_list:
                if not g.alive: continue
                ddx=g.gx-hero_pos[0]; ddy=g.gy-hero_pos[1]
                dist=math.sqrt(ddx*ddx+ddy*ddy)
                if dist==0: continue
                if fx*(ddx/dist)+fy*(ddy/dist)>=math.cos(math.radians(15)):
                    launch_shot(auto=True)
    if is_dead: game_state="dead"

# ══════════════════════════════════════════════
#  UPDATE LEVEL 3
#  Win condition: boss_hp <= 0  → game_state="gameclear"
#  Game freezes (no more updates), victory text shown
#  Press R resets level 3
# ══════════════════════════════════════════════
def update_level3():
    global shot_list,boss_fireballs,is_dead,score
    global boss_hp,boss_pos,boss_angle,boss_phase,boss_fire_timer
    global pillar_angles,player_hp,minion_list_l3,lives
    global game_state,shot_ticker,hero_facing,gameclear_timer
    global roar_timer,roar_active,stomp_timer,stomp_ring
    global hp_pickup_list,hp_pickup_timer

    # ── WIN: freeze everything, show screen ───────
    if game_state=="gameclear":
        gameclear_timer+=1; return
    if game_state=="dead" or is_dead: return

    # ── Phase (based on boss HP out of 60) ────────
    boss_phase = 1 if boss_hp>40 else (2 if boss_hp>20 else 3)

    # ── Boss movement ─────────────────────────────
    boss_angle += 0.06 + boss_phase*0.04   # was 0.12 + phase*0.08
    if boss_phase==3:
        dx=hero_pos[0]-boss_pos[0]; dy=hero_pos[1]-boss_pos[1]
        dist=math.sqrt(dx*dx+dy*dy)
        if dist!=0:
            boss_pos[0]+=0.5*dx/dist    # was 1.0
            boss_pos[1]+=0.5*dy/dist
    else:
        orbit_r = 280 - (boss_phase-1)*60
        tx=math.cos(math.radians(boss_angle))*orbit_r
        ty=math.sin(math.radians(boss_angle))*orbit_r
        boss_pos[0]+=(tx-boss_pos[0])*0.007   # was 0.012
        boss_pos[1]+=(ty-boss_pos[1])*0.007

    # ── Boss fires fireballs ──────────────────────
    # Phase 1: 1 ball every 6 sec
    # Phase 2: 2 spread balls every 4 sec
    # Phase 3: 3 spread balls every 3 sec
    boss_fire_timer+=1
    fire_intervals=[360, 240, 180]          # was [240, 150, 110]
    if boss_fire_timer>=fire_intervals[boss_phase-1]:
        boss_fire_timer=0
        dx=hero_pos[0]-boss_pos[0]; dy=hero_pos[1]-boss_pos[1]
        base_ang=math.degrees(math.atan2(dy,dx))
        spread_sets=[[0],[(-14,14)],[(-20,0,20)]][boss_phase-1]
        for ang in spread_sets:
            a=math.radians(base_ang+ang)
            boss_fireballs.append(EnemyProjectile(
                boss_pos[0],boss_pos[1],25,
                math.cos(a)*2.5, math.sin(a)*2.5,   # was 3.5
                (1.0,0.35,0.0)))

    # ── DRAGON ROAR (Phase 2+) ────────────────────
    if boss_phase>=2:
        roar_timer+=1
        if roar_timer>=700:             # was 480 (~8sec), now ~12sec
            roar_timer=0; roar_active=40
            dx=hero_pos[0]-boss_pos[0]; dy=hero_pos[1]-boss_pos[1]
            dist=math.sqrt(dx*dx+dy*dy)
            if dist!=0:
                hero_pos[0]+=40*(dx/dist)   # was 60
                hero_pos[1]+=40*(dy/dist)
            constrain_hero()
            player_hp-=3                # was 5
    if roar_active>0: roar_active-=1

    # ── DRAGON STOMP (Phase 3 only) ───────────────
    if boss_phase==3:
        stomp_timer+=1
        if stomp_timer>=480 and len(stomp_ring)<2:  # was 300 (~5sec), now ~8sec
            stomp_timer=0
            stomp_ring.append({"x":boss_pos[0],"y":boss_pos[1],"r":0})
    new_rings=[]
    for ring in stomp_ring:
        ring["r"]+=3                    # was 5,cx expand slower
        if ring["r"] < FIELD_SIZE:
            dist_to_ring=abs(math.sqrt(
                (hero_pos[0]-ring["x"])**2+(hero_pos[1]-ring["y"])**2)-ring["r"])
            if dist_to_ring<30:
                player_hp-=6            # was 10
            new_rings.append(ring)
    stomp_ring=new_rings

    # ── Spawn minions ─────────────────────────────
    max_minions=[0,1,2][boss_phase-1]   # was [0,2,3] – fewer minions
    minion_list_l3[:] = [m for m in minion_list_l3 if m.alive]
    if len(minion_list_l3)<max_minions:
        minion_list_l3.append(Minion())
    for m in minion_list_l3: m.update()

    # ── Rotate pillars ────────────────────────────
    for i in range(len(pillar_angles)):
        pillar_angles[i]=(pillar_angles[i]+0.25)%360   # was 0.5, half speed

    # ── Pillar collision ──────────────────────────
    for pa in pillar_angles:
        px2=math.cos(math.radians(pa))*PILLAR_ORBIT
        py2=math.sin(math.radians(pa))*PILLAR_ORBIT
        if math.sqrt((px2-hero_pos[0])**2+(py2-hero_pos[1])**2)<52:
            player_hp-=0.2

    # ── Fireballs – hard cap at 20, remove oldest if exceeded ──
    if len(boss_fireballs)>20:
        boss_fireballs[:]=boss_fireballs[-20:]
    alive_fb=[]
    for fb in boss_fireballs:
        fb.advance()
        if fb.active:
            if math.sqrt((fb.px-hero_pos[0])**2+(fb.py-hero_pos[1])**2)<42:
                fb.active=False; player_hp-=5
            else: alive_fb.append(fb)
    boss_fireballs=alive_fb             # cleaned every frame

    # ── Minion touch ──────────────────────────────
    for m in minion_list_l3:
        if m.alive and math.sqrt((m.mx-hero_pos[0])**2+(m.my-hero_pos[1])**2)<48:
            player_hp-=0.15; m.alive=False

    # ── Boss body touch (0.15/frame, was 0.3) ─────
    if math.sqrt((boss_pos[0]-hero_pos[0])**2+(boss_pos[1]-hero_pos[1])**2)<130:
        player_hp-=0.15

    # ── HEALTH PICKUPS (green sphere = +30 HP) ────
    hp_pickup_timer+=1
    if hp_pickup_timer>=600 and len(hp_pickup_list)<3:
        hp_pickup_timer=0
        # Safe spawn – no while loop, just pick a random edge-safe position
        hx=random.choice([-400,-300,-200,-100,0,100,200,300,400])
        hy=random.choice([-400,-300,-200,-100,0,100,200,300,400])
        hp_pickup_list.append({"x":hx,"y":hy,"active":True})
    for pk in hp_pickup_list:
        if pk["active"] and math.sqrt((pk["x"]-hero_pos[0])**2+(pk["y"]-hero_pos[1])**2)<40:
            pk["active"]=False
            player_hp=min(player_max_hp, player_hp+30)
    hp_pickup_list=[pk for pk in hp_pickup_list if pk["active"]]  # pruned every frame

    # ── HP ≤ 0 → lose life, reset ─────────────────
    if player_hp<=0 and game_state!="gameclear":
        player_hp=100; lives-=1
        hero_pos[0]=0; hero_pos[1]=-550
        boss_fireballs.clear()           # clear fireballs on respawn (fair restart)
        stomp_ring.clear()               # clear stomp rings too
        if lives<=0: is_dead=True; game_state="dead"

    # ── Player bullets hit boss (2 dmg each) ──────
    if len(shot_list)>25: shot_list[:]=shot_list[-25:]  # hard cap
    alive_s=[]
    for s in shot_list:
        s.advance()
        if s.active:
            if math.sqrt((s.px-boss_pos[0])**2+(s.py-boss_pos[1])**2)<85:
                s.active=False; boss_hp-=2; score+=1
                if boss_hp<=0: boss_hp=0; game_state="gameclear"
            else: alive_s.append(s)
    shot_list=alive_s

    # ── Cheat auto-aim ────────────────────────────
    if auto_fire:
        hero_facing+=1.5; shot_ticker+=1
        if shot_ticker>=SHOT_INTERVAL:
            shot_ticker=0; fx,fy=forward_vector()
            ddx=boss_pos[0]-hero_pos[0]; ddy=boss_pos[1]-hero_pos[1]
            dist=math.sqrt(ddx*ddx+ddy*ddy)
            if dist!=0 and fx*(ddx/dist)+fy*(ddy/dist)>=math.cos(math.radians(20)):
                launch_shot(auto=True)

# ══════════════════════════════════════════════
#  DISPLAY
# ══════════════════════════════════════════════
def showScreen():
    try:
        _showScreen_inner()
    except Exception as e:
        import traceback
        traceback.print_exc()
        glutSwapBuffers()

def _showScreen_inner():
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
    glLoadIdentity(); glViewport(0,0,1000,800)
    setupCamera()

    # ── LEVEL 1 ──────────────────────────────────
    if current_level==1:
        draw_arena(((1,1,1),(0.78,0.68,0.98)))
        update_level1()
        for f in foe_list: f.render()
        if giant_alive:
            br=giant_blob*3.5
            glPushMatrix(); glTranslatef(giant_pos[0],giant_pos[1],-40+br)
            glColor3f(0.0,0.7,0.0); gluSphere(gluNewQuadric(),br,24,24)
            glColor3f(0.0,0.4,0.0); glTranslatef(0,0,br+giant_blob*2)
            gluSphere(gluNewQuadric(),giant_blob*2,20,20); glPopMatrix()
        if key_spawned and not key_collected:
            glPushMatrix(); glColor3f(1.0,0.85,0.0)
            glTranslatef(key_pos[0],key_pos[1],10); glScalef(30,8,8)
            glutSolidCube(1); glPopMatrix()
            glPushMatrix(); glColor3f(1.0,1.0,0.0)
            glTranslatef(key_pos[0],key_pos[1],42)
            gluSphere(gluNewQuadric(),20,16,16); glPopMatrix()
        # Exit door – left wall
        glColor3f(0.0,1.0,0.8) if exit_open else glColor3f(0.3,0.3,0.3)
        glPushMatrix(); glTranslatef(-FIELD_SIZE+5,0,20)
        glScalef(8,160,90); glutSolidCube(1); glPopMatrix()
        for s in shot_list: s.render()
        render_hero()
        # HUD
        draw_text(10,770,f"Lives: {lives}")
        draw_text(10,750,f"Score: {score}")
        draw_text(10,730,f"Missed: {missed_total}/10")
        draw_text(10,710,f"Kills: {kill_count}")
        if not giant_spawned:
            draw_text(240,40,f"Kill 5 slimes to spawn Giant! ({kill_count}/5)",color=(1,1,0))
        elif giant_alive:
            draw_text(300,40,f"Defeat the GIANT SLIME!  HP:{giant_hp}  (3 hits)",color=(1,0.3,0))
        elif key_spawned and not key_collected:
            draw_text(320,40,"Collect the GOLDEN KEY at centre!",color=(1,0.85,0))
        elif exit_open:
            draw_text(265,40,"Reach the CYAN EXIT DOOR on LEFT WALL!",color=(0,1,0.8))
        if auto_fire: draw_text(10,690,"CHEAT MODE ON",color=(1,1,0))
        if is_dead: draw_text(285,400,"GAME OVER!  Press R to Restart",color=(1,0,0))
        draw_text(10,20,"LEVEL 1: The Slime Pit",color=(0.8,0.8,1))

    # ── LEVEL 2 ──────────────────────────────────
    elif current_level==2:
        draw_arena(((1.0,0.45,0.2),(0.65,0.12,0.0)))
        update_level2()
        # Stone corner pillars
        for px2,py2 in [(-430,370),(430,370),(-430,-370),(430,-370)]:
            glPushMatrix(); glTranslatef(px2,py2,-40); glColor3f(0.4,0.4,0.4)
            gluCylinder(gluNewQuadric(),28,28,150,16,16)
            glTranslatef(0,0,150); glColor3f(0.6,0.6,0.6)
            glutSolidCube(56); glPopMatrix()
        for g in golem_list: g.render()
        for ep in enemy_shot_list: ep.render()
        for pk in ammo_pickup_list: pk.render()
        # Key at centre with yellow beacon sphere
        if golem_key_spawned and not golem_key_collected:
            glPushMatrix(); glColor3f(0.0,1.0,0.8)
            glTranslatef(golem_key_pos[0],golem_key_pos[1],15)
            glScalef(36,10,10); glutSolidCube(1); glPopMatrix()
            glPushMatrix(); glColor3f(1.0,1.0,0.0)
            glTranslatef(golem_key_pos[0],golem_key_pos[1],50)
            gluSphere(gluNewQuadric(),24,16,16); glPopMatrix()
        # Exit door – right wall
        glColor3f(0.0,1.0,0.8) if golem_key_collected else glColor3f(0.3,0.3,0.3)
        glPushMatrix(); glTranslatef(FIELD_SIZE-5,0,20)
        glScalef(8,160,90); glutSolidCube(1); glPopMatrix()
        for s in shot_list: s.render()
        render_hero()
        # HUD
        draw_text(10,770,f"Lives: {lives}")
        draw_text(10,750,f"Score: {score}")
        draw_text(10,730,f"Ammo: {ammo}/{MAX_AMMO}",color=(1,1,0))
        alive_g=sum(1 for g in golem_list if g.alive)
        draw_text(10,710,f"Golems left: {alive_g}",color=(1,0.5,0))
        if shield_active:
            secs=max(1,int((SHIELD_DURATION-shield_timer)/60)+1)
            draw_text(10,690,f"SHIELD ACTIVE: {secs}s",color=(0.0,0.9,1.0))
        elif shield_cooldown>0:
            draw_text(10,690,f"Shield CD: {shield_cooldown//60+1}s",color=(0.5,0.5,1.0))
        else:
            draw_text(10,690,"Shield [E]: READY",color=(0.0,1.0,0.5))
        if not golem_key_spawned:
            draw_text(230,40,f"Kill ALL Golems (2 hits each) to get KEY! ({alive_g} left)",color=(1,0.5,0))
        elif not golem_key_collected:
            draw_text(310,40,"KEY at CENTRE – go collect it!",color=(1,1,0))
        else:
            draw_text(265,40,"KEY collected! Reach RIGHT WALL exit!",color=(0,1,0.8))
        draw_text(660,770,"[E]=Shield  [Space]=Dash",color=(0,0.8,1))
        if auto_fire: draw_text(10,670,"CHEAT MODE ON",color=(1,1,0))
        if is_dead: draw_text(285,400,"GAME OVER!  Press R to Restart",color=(1,0,0))
        draw_text(10,20,"LEVEL 2: The Golem Forge",color=(0.8,0.8,1))

    # ── LEVEL 3 ──────────────────────────────────
    elif current_level==3:
        draw_arena(((0.13,0.13,0.18),(0.20,0.16,0.12)))
        update_level3()
        draw_pillars()
        draw_dragon(boss_pos[0],boss_pos[1])

        # Fireballs
        for fb in boss_fireballs: fb.render()

        # Minions
        for m in minion_list_l3: m.render()

        # STOMP shockwave rings – expanding ring of orange cubes
        for ring in list(stomp_ring):   # copy list to avoid mutation during iteration
            if ring["r"] < 10: continue  # skip rings not yet expanded
            steps=8                      # reduced from 16 to 8 for performance
            for i in range(steps):
                ang=i*(360.0/steps)
                rx=ring["x"]+math.cos(math.radians(ang))*ring["r"]
                ry=ring["y"]+math.sin(math.radians(ang))*ring["r"]
                # Only draw if inside arena bounds
                if abs(rx)<FIELD_SIZE and abs(ry)<FIELD_SIZE:
                    glPushMatrix(); glColor3f(1.0,0.5,0.0)
                    glTranslatef(rx,ry,5); glutSolidCube(18); glPopMatrix()

        # HEALTH PICKUPS – bright green spheres with yellow beacon
        for pk in hp_pickup_list:
            if pk["active"]:
                glPushMatrix(); glColor3f(0.0,1.0,0.2)
                glTranslatef(pk["x"],pk["y"],15)
                gluSphere(gluNewQuadric(),22,14,14); glPopMatrix()
                glPushMatrix(); glColor3f(1.0,1.0,0.0)
                glTranslatef(pk["x"],pk["y"],45)
                gluSphere(gluNewQuadric(),10,10,10); glPopMatrix()

        # ROAR FLASH – show warning text when dragon roars (no full screen quad)
        if roar_active>0:
            draw_text(350,420,"!! DRAGON ROARS !!",color=(1,0,0))
            draw_text(340,390,"You were knocked back!",color=(1,0.5,0))

        for s in shot_list: s.render()
        render_hero()
        draw_hp_bars()

        # HUD
        draw_text(10,770,f"Lives: {lives}")
        draw_text(10,750,f"Score: {score}")
        draw_text(250,782,f"DRAGON HP: {max(0,int(boss_hp))}/60",color=(1,0.15,0.15))
        draw_text(10,730,f"Your HP: {max(0,int(player_hp))}/100",color=(0.2,1,0.2))
        draw_text(10,710,f"Phase: {boss_phase}/3",color=(1,0.6,0))
        minion_count=sum(1 for m in minion_list_l3 if m.alive)
        draw_text(10,690,f"Minions: {minion_count}",color=(1,0.3,0.3))

        # Phase warnings
        if boss_phase==2: draw_text(370,60,"DRAGON ENRAGED! ROAR incoming!",color=(1,0.5,0))
        if boss_phase==3: draw_text(355,60,"DRAGON BERSERK!!! Watch the STOMP!",color=(1,0,0))

        # Tips
        draw_text(10,60,"Shoot Dragon 30x (2dmg/bullet) to win!",color=(0.9,0.9,0.3))
        draw_text(10,40,"GREEN spheres = +30 HP!  Avoid pillars!",color=(0.4,1,0.4))

        if auto_fire: draw_text(10,670,"CHEAT MODE ON",color=(1,1,0))
        if game_state=="gameclear":
            draw_text(180,460,"YOU DEFEATED THE DRAGON!",color=(1,1,0))
            draw_text(170,420,"YOU ESCAPED THE DUNGEON!",color=(0,1,0))
            draw_text(295,380,"Press R to Play Again",color=(0.8,0.8,1))
        elif game_state=="dead":
            draw_text(285,420,"GAME OVER!  Press R to Restart",color=(1,0,0))
        draw_text(10,20,"LEVEL 3: Dragon Boss Chamber",color=(0.8,0.8,1))

    glutSwapBuffers()

# ══════════════════════════════════════════════
#  INPUT
# ══════════════════════════════════════════════
def keyboardListener(key,x,y):
    global hero_facing,auto_fire,scan_vision,is_dead,FOV
    global shot_ticker,view_mode,game_state,current_level
    global shield_active,shield_timer,shield_cooldown,ammo

    if key==b'r':
        if   current_level==1: init_level1()
        elif current_level==2: init_level2()
        elif current_level==3: init_level3()
        return

    if is_dead or game_state in ("dead","gameclear"): return

    step = 3.0 if view_mode=="first" else 4.5
    if   key==b'w':
        hero_pos[0]+=step*math.sin(math.radians(hero_facing))
        hero_pos[1]+=step*math.cos(math.radians(hero_facing))
    elif key==b's':
        hero_pos[0]-=step*math.sin(math.radians(hero_facing))
        hero_pos[1]-=step*math.cos(math.radians(hero_facing))
    elif key==b'a': hero_facing-=3
    elif key==b'd': hero_facing+=3
    elif key==b'e' and current_level==2:
        if not shield_active and shield_cooldown<=0:
            shield_active=True; shield_timer=0
    elif key==b' ' and current_level==2:
        fx,fy=forward_vector()
        hero_pos[0]+=fx*120; hero_pos[1]+=fy*120
    elif key==b'c':
        auto_fire=not auto_fire
        if not auto_fire: scan_vision=False
    elif key==b'v':
        if auto_fire and view_mode=="first": scan_vision=not scan_vision
    elif key==b'n': FOV=max(30,FOV-1)
    elif key==b'm': FOV=min(150,FOV+1)
    constrain_hero()

def specialKeyListener(key,x,y):
    global orbit_angle,orbit_height
    if   key==GLUT_KEY_UP:    orbit_height+=15
    elif key==GLUT_KEY_DOWN:  orbit_height-=15
    elif key==GLUT_KEY_LEFT:  orbit_angle+=5
    elif key==GLUT_KEY_RIGHT: orbit_angle-=5

def mouseListener(button,state,x,y):
    global view_mode
    if is_dead or game_state=="gameclear": return
    if button==GLUT_LEFT_BUTTON and state==GLUT_DOWN: launch_shot()
    elif button==GLUT_RIGHT_BUTTON and state==GLUT_DOWN:
        view_mode="first" if view_mode=="third" else "third"

def idle():
    glutPostRedisplay()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE|GLUT_RGB|GLUT_DEPTH)
    glutInitWindowSize(1000,800); glutInitWindowPosition(0,0)
    glutCreateWindow(b"Dungeon Escape - 3D Arena Crawler")
    glEnable(GL_DEPTH_TEST)
    init_level1()
    glutDisplayFunc(showScreen); glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener); glutMouseFunc(mouseListener)
    glutIdleFunc(idle); glutMainLoop()

if __name__=="__main__":
    main()