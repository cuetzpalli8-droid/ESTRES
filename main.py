import random
import sys
import pygame

# Intentar activar vibración nativa en Android (en PC se omite sin errores)
try:
    from jnius import autoclass
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    Context = autoclass('android.content.Context')
    activity = PythonActivity.mActivity
    vibrator = activity.getSystemService(Context.VIBRATOR_SERVICE)

    def vibrar(ms=30):
        try:
            vibrator.vibrate(ms)
        except Exception:
            pass
except Exception:
    def vibrar(ms=30):
        pass

# Inicializar Pygame
pygame.init()

# Resolución adaptable al celular (vertical)
INFO = pygame.display.Info()
ANCHO = INFO.current_w if INFO.current_w > 0 else 420
ALTO = INFO.current_h if INFO.current_h > 0 else 740
pantalla = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Estres - Taller Zen")

# Escala proporcional basada en 420px de referencia
ESCALA = max(0.85, min(ANCHO / 420.0, 2.2))

def esc(valor):
    return int(valor * ESCALA)

# Paleta de colores cálidos de carpintería
FONDO = (28, 25, 23)
LINEA_FONDO = (38, 34, 30)
MARRON_OSCURO = (68, 40, 20)
MARRON_MEDIO = (139, 90, 43)
MARRON_CLARO = (196, 144, 84)
ASERRIN = (230, 198, 150)
DORADO = (245, 190, 75)
DORADO_VETA = (255, 225, 130)
VERDE_ZEN = (90, 210, 140)
VERDE_OSCURO = (40, 85, 60)
BLANCO = (245, 245, 245)
GRIS_TEXTO = (170, 165, 160)
BOTON_BG = (55, 50, 46)

reloj = pygame.time.Clock()
fuente_titulo = pygame.font.SysFont(None, esc(38))
fuente_normal = pygame.font.SysFont(None, esc(28))
fuente_chica = pygame.font.SysFont(None, esc(22))

# Altura del panel superior
PANEL_H = esc(114)

# Variables del juego
puntuacion = 0
combo = 0
mejor_combo = 0
nivel = 1
progreso_nivel = 0
meta_nivel = 10
shake = 0
flash_nivel = 0

bloques = []
particulas = []
mitades = []
ondas = []
textos_flotantes = []

# Botón de reinicio
btn_w, btn_h = esc(96), esc(34)
rect_reiniciar = pygame.Rect(ANCHO - btn_w - esc(16), esc(18), btn_w, btn_h)


class Particula:
    def __init__(self, x, y, color=None):
        self.x = x
        self.y = y
        self.vx = random.uniform(-7 * ESCALA, 7 * ESCALA)
        self.vy = random.uniform(-9 * ESCALA, -1 * ESCALA)
        self.tam = random.randint(esc(4), esc(9))
        self.vida = random.randint(22, 40)
        self.color = color if color else random.choice([ASERRIN, MARRON_CLARO, MARRON_MEDIO])

    def mover(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.35 * ESCALA
        self.vida -= 1

    def dibujar(self, sup):
        if self.vida > 0:
            pygame.draw.rect(sup, self.color, (int(self.x), int(self.y), self.tam, self.tam))


class MitadTabla:
    def __init__(self, x, y, ancho, alto, lado, es_especial=False):
        self.x = x
        self.y = y
        self.ancho = ancho
        self.alto = alto
        self.vx = (-random.uniform(2.8, 5.5) if lado == "izq" else random.uniform(2.8, 5.5)) * ESCALA
        self.vy = -random.uniform(2.2, 5.2) * ESCALA
        self.vida = 45
        self.color = DORADO if es_especial else MARRON_MEDIO

    def mover(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.45 * ESCALA
        self.vida -= 1

    def dibujar(self, sup):
        if self.vida > 0:
            rect = (int(self.x), int(self.y), self.ancho, self.alto)
            pygame.draw.rect(sup, self.color, rect, border_radius=esc(5))
            pygame.draw.rect(sup, MARRON_OSCURO, rect, max(2, esc(3)), border_radius=esc(5))


class Onda:
    def __init__(self, x, y, color=BLANCO):
        self.x = x
        self.y = y
        self.radio = esc(8)
        self.vida = 18
        self.color = color

    def mover(self):
        self.radio += esc(5)
        self.vida -= 1

    def dibujar(self, sup):
        if self.vida > 0:
            grosor = max(1, (self.vida // 4) * max(1, int(ESCALA * 0.7)))
            pygame.draw.circle(sup, self.color, (int(self.x), int(self.y)), self.radio, grosor)


class TextoFlotante:
    def __init__(self, x, y, texto, color=ASERRIN):
        self.x = x
        self.y = y
        self.texto = texto
        self.color = color
        self.vida = 42

    def mover(self):
        self.y -= 1.6 * ESCALA
        self.vida -= 1

    def dibujar(self, sup):
        if self.vida > 0:
            img = fuente_normal.render(self.texto, True, self.color)
            sup.blit(img, (int(self.x) - img.get_width() // 2, int(self.y)))


class Bloque:
    def __init__(self, velocidad_base=3.2):
        min_w = int(ANCHO * 0.46)
        max_w = int(ANCHO * 0.72)
        self.ancho = random.randint(min_w, max_w)
        self.alto = esc(62)
        margen = esc(22)
        self.x = random.randint(margen, max(margen, ANCHO - self.ancho - margen))
        self.y = PANEL_H - self.alto
        self.velocidad = velocidad_base * ESCALA
        self.rect = pygame.Rect(self.x, int(self.y), self.ancho, self.alto)
        self.vetas = [random.randint(esc(12), self.alto - esc(12)) for _ in range(3)]
        self.es_especial = random.random() < 0.16

    def mover(self):
        self.y += self.velocidad
        self.rect.topleft = (self.x, int(self.y))

    def hitbox_tactil(self):
        # Margen extra invisible para que sea cómodo tocar con el dedo
        return self.rect.inflate(esc(26), esc(26))

    def dibujar(self, sup, ox=0, oy=0):
        rx = self.x + ox
        ry = int(self.y) + oy
        color_base = DORADO if self.es_especial else MARRON_MEDIO
        color_veta = DORADO_VETA if self.es_especial else MARRON_CLARO

        # Sombra suave
        pygame.draw.rect(sup, (15, 13, 12), (rx + esc(4), ry + esc(6), self.ancho, self.alto), border_radius=esc(8))
        # Tabla
        pygame.draw.rect(sup, color_base, (rx, ry, self.ancho, self.alto), border_radius=esc(8))
        # Vetas
        for v in self.vetas:
            pygame.draw.line(sup, color_veta, (rx + esc(12), ry + v), (rx + self.ancho - esc(12), ry + v), max(2, esc(3)))
        # Borde
        pygame.draw.rect(sup, MARRON_OSCURO, (rx, ry, self.ancho, self.alto), max(2, esc(4)), border_radius=esc(8))


def soltar_aserrin(x, y, cantidad=22, color=None):
    for _ in range(cantidad):
        particulas.append(Particula(x, y, color))


def dibujar_fondo(sup):
    sup.fill(FONDO)
    paso = esc(60)
    for y in range(PANEL_H, ALTO, paso):
        pygame.draw.line(sup, LINEA_FONDO, (0, y), (ANCHO, y), max(1, esc(2)))


def dibujar_interfaz(sup):
    # Panel superior
    pygame.draw.rect(sup, (22, 20, 18), (0, 0, ANCHO, PANEL_H))
    pygame.draw.line(sup, MARRON_OSCURO, (0, PANEL_H), (ANCHO, PANEL_H), max(2, esc(3)))

    # Puntuación y Nivel
    txt_pts = fuente_titulo.render(f"Tablas: {puntuacion}", True, BLANCO)
    sup.blit(txt_pts, (esc(16), esc(16)))

    txt_lvl = fuente_chica.render(f"Nivel Zen {nivel}", True, VERDE_ZEN)
    sup.blit(txt_lvl, (esc(16), esc(54)))

    if combo >= 3:
        txt_combo = fuente_chica.render(f"Racha x{combo}", True, DORADO)
        sup.blit(txt_combo, (esc(120), esc(54)))

    # Botón reiniciar
    pygame.draw.rect(sup, BOTON_BG, rect_reiniciar, border_radius=esc(8))
    pygame.draw.rect(sup, MARRON_CLARO, rect_reiniciar, max(1, esc(1)), border_radius=esc(8))
    txt_r = fuente_chica.render("Reiniciar", True, BLANCO)
    sup.blit(txt_r, (rect_reiniciar.centerx - txt_r.get_width() // 2,
                     rect_reiniciar.centery - txt_r.get_height() // 2))

    # Barra de progreso Zen
    barra_x, barra_y, barra_w, barra_h = esc(16), esc(82), ANCHO - esc(32), esc(18)
    pygame.draw.rect(sup, VERDE_OSCURO, (barra_x, barra_y, barra_w, barra_h), border_radius=esc(9))
    ratio = min(progreso_nivel / meta_nivel, 1.0)
    ancho_lleno = int(barra_w * ratio)
    if ancho_lleno > 0:
        pygame.draw.rect(sup, VERDE_ZEN, (barra_x, barra_y, ancho_lleno, barra_h), border_radius=esc(9))
    pygame.draw.rect(sup, (120, 230, 160), (barra_x, barra_y, barra_w, barra_h), max(1, esc(2)), border_radius=esc(9))


def reiniciar_juego():
    global puntuacion, combo, mejor_combo, nivel, progreso_nivel, meta_nivel, shake, flash_nivel
    puntuacion = 0
    combo = 0
    mejor_combo = 0
    nivel = 1
    progreso_nivel = 0
    meta_nivel = 10
    shake = 0
    flash_nivel = 0
    bloques.clear()
    particulas.clear()
    mitades.clear()
    ondas.clear()
    textos_flotantes.clear()
    bloques.append(Bloque())
    vibrar(40)


# Primer bloque
bloques.append(Bloque())

# Bucle principal
while True:
    ox = random.randint(-shake, shake) if shake > 0 else 0
    oy = random.randint(-shake, shake) if shake > 0 else 0
    if shake > 0:
        shake -= 1

    dibujar_fondo(pantalla)

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if evento.type == pygame.MOUSEBUTTONDOWN:
            pos = evento.pos
            if rect_reiniciar.collidepoint(pos):
                reiniciar_juego()
                continue

            golpeo = False
            for bloque in bloques[:]:
                if bloque.hitbox_tactil().collidepoint(pos):
                    bloques.remove(bloque)
                    puntos_ganados = 3 if bloque.es_especial else 1
                    puntuacion += puntos_ganados
                    progreso_nivel += 1
                    combo += 1
                    mejor_combo = max(mejor_combo, combo)
                    shake = esc(8) if bloque.es_especial else esc(5)

                    # Vibración háptica
                    vibrar(65 if bloque.es_especial else 28)

                    # Partir tabla en dos
                    mitad_w = bloque.ancho // 2
                    mitades.append(MitadTabla(bloque.x, bloque.y, mitad_w, bloque.alto, "izq", bloque.es_especial))
                    mitades.append(MitadTabla(bloque.x + mitad_w, bloque.y, mitad_w, bloque.alto, "der", bloque.es_especial))

                    # Efectos
                    color_fx = DORADO if bloque.es_especial else None
                    soltar_aserrin(pos[0], pos[1], 30 if bloque.es_especial else 20, color_fx)
                    ondas.append(Onda(pos[0], pos[1], DORADO if bloque.es_especial else ASERRIN))
                    msg = f"+{puntos_ganados} ¡Dorada!" if bloque.es_especial else f"+{puntos_ganados}"
                    textos_flotantes.append(TextoFlotante(pos[0], pos[1] - esc(10), msg, DORADO if bloque.es_especial else BLANCO))

                    # Subir nivel si se llena la barra
                    if progreso_nivel >= meta_nivel:
                        nivel += 1
                        progreso_nivel = 0
                        meta_nivel += 5
                        flash_nivel = 18
                        vibrar(90)
                        textos_flotantes.append(TextoFlotante(ANCHO // 2, ALTO // 2 - esc(40), f"¡Nivel Zen {nivel}!", VERDE_ZEN))

                    vel = min(3.2 + nivel * 0.45, 9.5)
                    bloques.append(Bloque(vel))
                    golpeo = True
                    break

            if not golpeo and pos[1] > PANEL_H:
                combo = 0
                ondas.append(Onda(pos[0], pos[1], GRIS_TEXTO))

    # Desde nivel 2, permitir una segunda tabla cuando la primera ya bajó lo suficiente
    if nivel >= 2 and len(bloques) < 2 and all(b.y > PANEL_H + (ALTO - PANEL_H) * 0.45 for b in bloques):
        vel = min(3.2 + nivel * 0.45, 9.5)
        bloques.append(Bloque(vel))

    # Actualizar bloques
    for bloque in bloques[:]:
        bloque.mover()
        bloque.dibujar(pantalla, ox, oy)
        if bloque.y > ALTO:
            bloques.remove(bloque)
            combo = 0
            if len(bloques) == 0:
                vel = min(3.2 + nivel * 0.45, 9.5)
                bloques.append(Bloque(vel))

    # Actualizar mitades partidas
    for m in mitades[:]:
        m.mover()
        m.dibujar(pantalla)
        if m.vida <= 0:
            mitades.remove(m)

    # Actualizar ondas
    for o in ondas[:]:
        o.mover()
        o.dibujar(pantalla)
        if o.vida <= 0:
            ondas.remove(o)

    # Actualizar partículas
    for p in particulas[:]:
        p.mover()
        p.dibujar(pantalla)
        if p.vida <= 0:
            particulas.remove(p)

    # Actualizar textos flotantes
    for t in textos_flotantes[:]:
        t.mover()
        t.dibujar(pantalla)
        if t.vida <= 0:
            textos_flotantes.remove(t)

    # Destello suave al subir de nivel
    if flash_nivel > 0:
        overlay = pygame.Surface((ANCHO, ALTO))
        overlay.set_alpha(flash_nivel * 5)
        overlay.fill(VERDE_ZEN)
        pantalla.blit(overlay, (0, 0))
        flash_nivel -= 1

    dibujar_interfaz(pantalla)
    pygame.display.flip()
    reloj.tick(60)
