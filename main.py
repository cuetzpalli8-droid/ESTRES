import array
import json
import math
import os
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

# Inicializar audio antes de pygame.init() para menor latencia
try:
    pygame.mixer.pre_init(22050, -16, 1, 512)
except Exception:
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


# --- Generador de sonidos por código (sin archivos externos) ---
sonido_activo = True
MIXER_OK = False
try:
    if not pygame.mixer.get_init():
        pygame.mixer.init(22050, -16, 1, 512)
    MIXER_OK = True
except Exception:
    MIXER_OK = False


def crear_tono(frecuencia, duracion=0.09, volumen=0.35, tipo="sine", decaimiento=True):
    if not MIXER_OK:
        return None
    sample_rate = 22050
    n_muestras = int(sample_rate * duracion)
    muestras = array.array("h")
    amp = int(32767 * volumen)

    for i in range(n_muestras):
        t = i / sample_rate
        env = max(0.0, 1.0 - (i / n_muestras)) ** 2 if decaimiento else 1.0
        fase = 2.0 * math.pi * frecuencia * t
        if tipo == "sine":
            val = math.sin(fase)
        elif tipo == "wood":
            # Golpe seco estilo madera: mezcla de seno y armónico corto con caída rápida
            val = 0.7 * math.sin(fase) + 0.3 * math.sin(fase * 2.4)
            env = math.exp(-t * 28.0)
        elif tipo == "square":
            val = 0.6 if math.sin(fase) >= 0 else -0.6
        else:
            val = math.sin(fase)
        muestras.append(int(amp * val * env))

    try:
        return pygame.mixer.Sound(buffer=muestras.tobytes())
    except Exception:
        return None


def crear_acorde(frecuencias, duracion=0.22, volumen=0.22):
    if not MIXER_OK:
        return None
    sample_rate = 22050
    n_muestras = int(sample_rate * duracion)
    muestras = array.array("h")
    amp = int(32767 * volumen)
    k = max(1, len(frecuencias))

    for i in range(n_muestras):
        t = i / sample_rate
        env = max(0.0, 1.0 - (i / n_muestras)) ** 1.4
        suma = sum(math.sin(2.0 * math.pi * f * t) for f in frecuencias) / k
        muestras.append(int(amp * suma * env))

    try:
        return pygame.mixer.Sound(buffer=muestras.tobytes())
    except Exception:
        return None


SONIDO_GOLPE_BASE = [crear_tono(190 + i * 28, 0.09, 0.45, "wood") for i in range(6)]
SONIDO_DORADA = crear_acorde([587.33, 880.0, 1174.66], 0.24, 0.30)
SONIDO_FALLO = crear_tono(115, 0.11, 0.25, "sine")
SONIDO_NIVEL = crear_acorde([440.0, 554.37, 659.25, 880.0], 0.36, 0.28)


def reproducir(sonido):
    if sonido_activo and sonido is not None:
        try:
            sonido.play()
        except Exception:
            pass


# --- Guardado de récord local ---
ARCHIVO_RECORD = "record_estres.json"


def cargar_record():
    try:
        if os.path.exists(ARCHIVO_RECORD):
            with open(ARCHIVO_RECORD, "r", encoding="utf-8") as f:
                data = json.load(f)
                return int(data.get("max_pts", 0)), int(data.get("max_combo", 0))
    except Exception:
        pass
    return 0, 0


def guardar_record(pts, cmb):
    try:
        with open(ARCHIVO_RECORD, "w", encoding="utf-8") as f:
            json.dump({"max_pts": pts, "max_combo": cmb}, f)
    except Exception:
        pass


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
fuente_grande = pygame.font.SysFont(None, esc(58))
fuente_titulo = pygame.font.SysFont(None, esc(36))
fuente_normal = pygame.font.SysFont(None, esc(28))
fuente_chica = pygame.font.SysFont(None, esc(21))

# Altura del panel superior
PANEL_H = esc(120)

# Estado general
en_menu = True

# Variables del juego
puntuacion = 0
combo = 0
mejor_combo = 0
record_pts, record_combo = cargar_record()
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

# Botones superiores
btn_w, btn_h = esc(92), esc(34)
rect_reiniciar = pygame.Rect(ANCHO - btn_w - esc(14), esc(16), btn_w, btn_h)
btn_snd_w = esc(44)
rect_sonido = pygame.Rect(rect_reiniciar.x - btn_snd_w - esc(8), esc(16), btn_snd_w, btn_h)

# Botón grande del menú de inicio
menu_btn_w, menu_btn_h = esc(220), esc(64)
rect_jugar = pygame.Rect(ANCHO // 2 - menu_btn_w // 2, ALTO // 2 + esc(20), menu_btn_w, menu_btn_h)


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
        return self.rect.inflate(esc(26), esc(26))

    def dibujar(self, sup, ox=0, oy=0):
        rx = self.x + ox
        ry = int(self.y) + oy
        color_base = DORADO if self.es_especial else MARRON_MEDIO
        color_veta = DORADO_VETA if self.es_especial else MARRON_CLARO

        pygame.draw.rect(sup, (15, 13, 12), (rx + esc(4), ry + esc(6), self.ancho, self.alto), border_radius=esc(8))
        pygame.draw.rect(sup, color_base, (rx, ry, self.ancho, self.alto), border_radius=esc(8))
        for v in self.vetas:
            pygame.draw.line(sup, color_veta, (rx + esc(12), ry + v), (rx + self.ancho - esc(12), ry + v), max(2, esc(3)))
        pygame.draw.rect(sup, MARRON_OSCURO, (rx, ry, self.ancho, self.alto), max(2, esc(4)), border_radius=esc(8))


def soltar_aserrin(x, y, cantidad=22, color=None):
    for _ in range(cantidad):
        particulas.append(Particula(x, y, color))


def dibujar_fondo(sup):
    sup.fill(FONDO)
    paso = esc(60)
    for y in range(PANEL_H, ALTO, paso):
        pygame.draw.line(sup, LINEA_FONDO, (0, y), (ANCHO, y), max(1, esc(2)))


def dibujar_menu(sup):
    dibujar_fondo(sup)

    titulo = fuente_grande.render("TALLER ZEN", True, DORADO)
    subtitulo = fuente_normal.render("Parte tablas y suelta el estrés", True, ASERRIN)
    sup.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, ALTO // 2 - esc(140)))
    sup.blit(subtitulo, (ANCHO // 2 - subtitulo.get_width() // 2, ALTO // 2 - esc(80)))

    # Récords en el menú
    txt_rec = fuente_chica.render(f"Récord: {record_pts} tablas   |   Mejor racha: x{record_combo}", True, VERDE_ZEN)
    sup.blit(txt_rec, (ANCHO // 2 - txt_rec.get_width() // 2, ALTO // 2 - esc(28)))

    # Botón JUGAR
    pygame.draw.rect(sup, (15, 13, 12), (rect_jugar.x + esc(4), rect_jugar.y + esc(6), rect_jugar.w, rect_jugar.h), border_radius=esc(14))
    pygame.draw.rect(sup, MARRON_MEDIO, rect_jugar, border_radius=esc(14))
    pygame.draw.rect(sup, DORADO, rect_jugar, max(2, esc(3)), border_radius=esc(14))
    txt_j = fuente_titulo.render("JUGAR", True, BLANCO)
    sup.blit(txt_j, (rect_jugar.centerx - txt_j.get_width() // 2,
                     rect_jugar.centery - txt_j.get_height() // 2))

    # Consejo de abajo
    tip = fuente_chica.render("Tablas doradas = +3 puntos", True, GRIS_TEXTO)
    sup.blit(tip, (ANCHO // 2 - tip.get_width() // 2, ALTO - esc(65)))


def dibujar_interfaz(sup):
    pygame.draw.rect(sup, (22, 20, 18), (0, 0, ANCHO, PANEL_H))
    pygame.draw.line(sup, MARRON_OSCURO, (0, PANEL_H), (ANCHO, PANEL_H), max(2, esc(3)))

    # Puntuación, Nivel y Récord
    txt_pts = fuente_titulo.render(f"Tablas: {puntuacion}", True, BLANCO)
    sup.blit(txt_pts, (esc(14), esc(14)))

    txt_lvl = fuente_chica.render(f"Nivel {nivel}", True, VERDE_ZEN)
    sup.blit(txt_lvl, (esc(14), esc(52)))

    txt_rec = fuente_chica.render(f"Récord: {record_pts}", True, GRIS_TEXTO)
    sup.blit(txt_rec, (esc(92), esc(52)))

    if combo >= 3:
        txt_combo = fuente_chica.render(f"x{combo}", True, DORADO)
        sup.blit(txt_combo, (esc(192), esc(52)))

    # Botón sonido
    pygame.draw.rect(sup, BOTON_BG, rect_sonido, border_radius=esc(8))
    pygame.draw.rect(sup, VERDE_ZEN if sonido_activo else GRIS_TEXTO, rect_sonido, max(1, esc(1)), border_radius=esc(8))
    txt_s = fuente_chica.render("ON" if sonido_activo else "OFF", True, VERDE_ZEN if sonido_activo else GRIS_TEXTO)
    sup.blit(txt_s, (rect_sonido.centerx - txt_s.get_width() // 2,
                     rect_sonido.centery - txt_s.get_height() // 2))

    # Botón reiniciar
    pygame.draw.rect(sup, BOTON_BG, rect_reiniciar, border_radius=esc(8))
    pygame.draw.rect(sup, MARRON_CLARO, rect_reiniciar, max(1, esc(1)), border_radius=esc(8))
    txt_r = fuente_chica.render("Reiniciar", True, BLANCO)
    sup.blit(txt_r, (rect_reiniciar.centerx - txt_r.get_width() // 2,
                     rect_reiniciar.centery - txt_r.get_height() // 2))

    # Barra de progreso Zen
    barra_x, barra_y, barra_w, barra_h = esc(14), esc(86), ANCHO - esc(28), esc(18)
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
    reproducir(SONIDO_GOLPE_BASE[0])


# Primer bloque listo para cuando empiece
bloques.append(Bloque())

# Bucle principal
while True:
    if en_menu:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.MOUSEBUTTONDOWN:
                if rect_jugar.collidepoint(evento.pos):
                    en_menu = False
                    reiniciar_juego()
        dibujar_menu(pantalla)
        pygame.display.flip()
        reloj.tick(60)
        continue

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
            if rect_sonido.collidepoint(pos):
                sonido_activo = not sonido_activo
                vibrar(15)
                continue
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

                    # Guardar récord si se supera
                    if puntuacion > record_pts or mejor_combo > record_combo:
                        record_pts = max(record_pts, puntuacion)
                        record_combo = max(record_combo, mejor_combo)
                        guardar_record(record_pts, record_combo)

                    # Sonido y vibración háptica
                    if bloque.es_especial:
                        reproducir(SONIDO_DORADA)
                        vibrar(65)
                    else:
                        idx = min(combo - 1, len(SONIDO_GOLPE_BASE) - 1)
                        reproducir(SONIDO_GOLPE_BASE[idx])
                        vibrar(28)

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
                        reproducir(SONIDO_NIVEL)
                        textos_flotantes.append(TextoFlotante(ANCHO // 2, ALTO // 2 - esc(40), f"¡Nivel Zen {nivel}!", VERDE_ZEN))

                    vel = min(3.2 + nivel * 0.45, 9.5)
                    bloques.append(Bloque(vel))
                    golpeo = True
                    break

            if not golpeo and pos[1] > PANEL_H:
                combo = 0
                reproducir(SONIDO_FALLO)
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
