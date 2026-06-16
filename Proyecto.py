import pygame
import random
import sys
import time
from pathlib import Path


ESTADO_CRUDO = "crudo"
ESTADO_PREPARADO = "preparado"
ESTADO_COCINADO = "cocinado"
ESTADO_QUEMADO = "quemado"

ANCHO_TILE = 64
FILAS = 9
COLUMNAS = 16
PANEL = 360
ANCHO = COLUMNAS * ANCHO_TILE + PANEL
ALTO = FILAS * ANCHO_TILE + 96
FPS = 60

COLOR_FONDO = (28, 30, 34)
COLOR_PISO = (56, 58, 62)
COLOR_LINEA = (75, 77, 82)
COLOR_PANEL = (239, 235, 220)
COLOR_TEXTO = (35, 35, 38)
COLOR_BLANCO = (255, 255, 255)
COLOR_ROJO = (204, 66, 66)
COLOR_VERDE = (68, 156, 96)
COLOR_AZUL = (64, 118, 190)
COLOR_AMARILLO = (232, 176, 64)
COLOR_MORADO = (139, 99, 190)
RUTA_BASE = Path(__file__).resolve().parent


class Ingrediente:
    def __init__(
        self,
        nombre,
        categoria,
        estacion_preparacion=None,
        tiempo_preparacion=2,
        tiempo_maximo=None,
        color=(230, 220, 170),
    ):
        self.nombre = nombre
        self.categoria = categoria
        self.estacion_preparacion = estacion_preparacion
        self.tiempo_preparacion = tiempo_preparacion
        self.tiempo_maximo = tiempo_maximo
        self.color = color
        self.estado = ESTADO_CRUDO if estacion_preparacion else ESTADO_PREPARADO
        self.inicio_preparacion = None

    def iniciar_preparacion(self):
        self.actualizar_estado()
        if self.estado in (ESTADO_PREPARADO, ESTADO_COCINADO, ESTADO_QUEMADO):
            return False
        if self.inicio_preparacion is None:
            self.inicio_preparacion = time.time()
            return True
        return False

    def actualizar_estado(self):
        if self.inicio_preparacion is None:
            return
        transcurrido = time.time() - self.inicio_preparacion
        if self.estacion_preparacion == "Cocina":
            if self.tiempo_maximo and transcurrido > self.tiempo_maximo:
                self.estado = ESTADO_QUEMADO
            elif transcurrido >= self.tiempo_preparacion:
                self.estado = ESTADO_COCINADO
        elif transcurrido >= self.tiempo_preparacion:
            self.estado = ESTADO_PREPARADO

    def progreso(self):
        if self.inicio_preparacion is None:
            return 0
        return min(1, (time.time() - self.inicio_preparacion) / self.tiempo_preparacion)

    def esta_listo(self):
        self.actualizar_estado()
        return self.estado in (ESTADO_PREPARADO, ESTADO_COCINADO)

    def copia(self):
        return self.__class__(
            self.nombre,
            self.categoria,
            self.estacion_preparacion,
            self.tiempo_preparacion,
            self.tiempo_maximo,
            self.color,
        )

    def clave_receta(self):
        estado_final = ESTADO_COCINADO if self.estacion_preparacion == "Cocina" else ESTADO_PREPARADO
        return (self.nombre, estado_final)

    def clave_actual(self):
        self.actualizar_estado()
        return (self.nombre, self.estado)


class VegetalFruta(Ingrediente):
    pass


class PanBase(Ingrediente):
    pass


class Proteina(Ingrediente):
    pass


class Receta:
    def __init__(self, nombre, ingredientes):
        self.nombre = nombre
        self.ingredientes = ingredientes
        self.puntos_originales = 60 + len(self.ingredientes) * 30
        self.puntos_actuales = self.puntos_originales
        self.max_time_receta = 25 + len(self.ingredientes) * 12
        self.creada_en = time.time()
        self.siguiente_castigo = self.creada_en + self.max_time_receta

    def actualizar_puntos(self):
        ahora = time.time()
        while self.puntos_actuales > 0 and ahora >= self.siguiente_castigo:
            self.puntos_actuales //= 2
            self.siguiente_castigo += self.max_time_receta

    def expirada(self):
        self.actualizar_puntos()
        return self.puntos_actuales <= 0

    def segundos_restantes(self):
        return max(0, int(self.siguiente_castigo - time.time()))

    def claves_requeridas(self):
        return sorted(ingrediente.clave_receta() for ingrediente in self.ingredientes)

    def comparar_receta(self, ingredientes_entregados):
        claves_entregadas = sorted(ingrediente.clave_actual() for ingrediente in ingredientes_entregados)
        print("Esperado:", self.claves_requeridas())
        print("Entregado:", claves_entregadas)
        return claves_entregadas == self.claves_requeridas()


class Estacion:
    def __init__(
        self,
        nombre,
        tipo,
        fila,
        columna,
        color,
        ingrediente_base=None,
        etiqueta=None,
        ancho=1,
        alto=1,
        visible=True,
    ):
        self.nombre = nombre
        self.tipo = tipo
        self.fila = fila
        self.columna = columna
        self.color = color
        self.ingrediente_base = ingrediente_base
        self.etiqueta = etiqueta
        self.ancho = ancho
        self.alto = alto
        self.visible = visible
        self.ingrediente_procesando = None

    def posicion(self):
        return (self.fila, self.columna)

    def contiene(self, posicion):
        fila, columna = posicion
        return self.fila <= fila < self.fila + self.alto and self.columna <= columna < self.columna + self.ancho

    def interactuar(self, cocina, chef):
        if self.tipo == "despensa":
            return self.usar_despensa(chef)
        if self.tipo == "entrega":
            return cocina.entregar(chef)
        return self.preparar(chef)

    def usar_despensa(self, chef):
        if chef.ingrediente is not None:
            return f"{chef.nombre} ya lleva un ingrediente."
        chef.ingrediente = self.ingrediente_base.copia()
        return f"{chef.nombre} tomo {chef.ingrediente.nombre}."

    def preparar(self, chef):
        if self.ingrediente_procesando is not None:
            self.ingrediente_procesando.actualizar_estado()
            if self.ingrediente_procesando.estado == ESTADO_QUEMADO:
                self.ingrediente_procesando = None
                return f"{self.nombre}: se quemo y se descarto."
            if not self.ingrediente_procesando.esta_listo():
                return f"{self.nombre}: preparando {self.ingrediente_procesando.nombre}."
            if chef.ingrediente is not None:
                return f"{self.nombre}: {self.ingrediente_procesando.nombre} esta listo, pero {chef.nombre} tiene las manos ocupadas."
            chef.ingrediente = self.ingrediente_procesando
            self.ingrediente_procesando = None
            chef.ingrediente.inicio_preparacion = None   # detener el temporizador

            return f"{chef.nombre} recogio {chef.ingrediente.nombre} listo."

        ingrediente = chef.ingrediente
        if ingrediente is None:
            return f"{chef.nombre} no lleva nada."
        if ingrediente.estacion_preparacion != self.nombre:
            return f"{ingrediente.nombre} no se prepara en {self.nombre}."
        if ingrediente.iniciar_preparacion():
            self.ingrediente_procesando = ingrediente
            chef.ingrediente = None
            return f"{chef.nombre} dejo {ingrediente.nombre} en {self.nombre}."
        ingrediente.actualizar_estado()
        return f"{ingrediente.nombre}: {ingrediente.estado}."


IMAGENES_POR_NIVEL = {
    1: {
        "jugador1": ("imagenes/tortuga1.png", (100, 100)),
        "jugador2": ("imagenes/tortuga2.png",    (100, 100)),
    },
    2: {
        "jugador1": ("imagenes/bob2.png", (80, 80)),
        "jugador2": ("imagenes/patricio2.png",    (100, 100)), 
    },
    3: {
        "jugador1": ("imagenes/remy1.png", (110, 110)),
        "jugador2": ("imagenes/remy2.png",    (140, 140)),
    },
}


class Chef:
    def __init__(self, nombre, fila, columna, color, controles, accion, imagen_path, tamaño):
        self.nombre = nombre
        self.fila = fila
        self.columna = columna
        self.color = color
        self.controles = controles
        self.accion = accion
        self.ingrediente = None
        self.mirando = (0, 1)
        self.ultimo_movimiento = 0

        raw = pygame.image.load(RUTA_BASE / imagen_path)
        self.imagen = pygame.transform.scale(raw, tamaño)
        self.rect = self.imagen.get_rect()


    def posicion(self):
        return (self.fila, self.columna)

    def mover(self, df, dc, cocina, ahora_ms):
        if ahora_ms - self.ultimo_movimiento < 125:
            return
        self.mirando = (df, dc)
        nueva = (self.fila + df, self.columna + dc)
        if cocina.celda_libre(nueva, self):
            self.fila, self.columna = nueva
            self.ultimo_movimiento = ahora_ms


class Cocina:
    def __init__(self, escenario, nivel=1):
        self.escenario = escenario
        self.tiempo_total = 180
        self.inicio = time.time()
        posiciones_chefs = escenario.get("chefs", [(7, 2), (7, 10)])
        config_imagenes = IMAGENES_POR_NIVEL.get(nivel, IMAGENES_POR_NIVEL[1])

        self.chefs = [
            Chef("Chef WASD", posiciones_chefs[0][0], posiciones_chefs[0][1], COLOR_AZUL, {
                pygame.K_w: (-1, 0),
                pygame.K_s: (1, 0),
                pygame.K_a: (0, -1),
                pygame.K_d: (0, 1),
            }, (pygame.K_e,),
                imagen_path=config_imagenes["jugador1"][0],
                tamaño=config_imagenes["jugador1"][1],
            ),
            Chef("Chef Flechas", posiciones_chefs[1][0], posiciones_chefs[1][1], COLOR_ROJO, {
                pygame.K_UP: (-1, 0),
                pygame.K_DOWN: (1, 0),
                pygame.K_LEFT: (0, -1),
                pygame.K_RIGHT: (0, 1),
            }, (pygame.K_RETURN, pygame.K_RCTRL),
                imagen_path=config_imagenes["jugador2"][0],
                tamaño=config_imagenes["jugador2"][1],
            ),
        ]
        
        self.estaciones = escenario["estaciones"]
        self.recetas_base = escenario["recetas"]
        self.ordenes = []
        self.bandeja = []
        self.puntos = 0
        self.mensaje = "WASD mueve al azul. Flechas mueven al rojo."
        self.ultimo_spawn = 0
        self.max_ordenes = 3
        self.max_ingredientes_receta = max(len(r.ingredientes) for r in self.recetas_base)

    def tiempo_restante(self):
        return max(0, int(self.tiempo_total - (time.time() - self.inicio)))

    def generar_receta(self):
        base = random.choice(self.recetas_base)
        self.ordenes.append(Receta(base.nombre, [i.copia() for i in base.ingredientes]))

    def actualizar(self):
        ahora = time.time()
        if len(self.ordenes) < self.max_ordenes and ahora - self.ultimo_spawn >= self.escenario["spawn"]:
            self.generar_receta()
            self.ultimo_spawn = ahora
        for receta in list(self.ordenes):
            if receta.expirada():
                self.ordenes.remove(receta)
                self.puntos = max(0, self.puntos - receta.puntos_originales)
                self.mensaje = f"Orden perdida: {receta.nombre}. -{receta.puntos_originales}"
        for chef in self.chefs:
            if chef.ingrediente:
                chef.ingrediente.actualizar_estado()
        for estacion in self.estaciones:
            if estacion.ingrediente_procesando:
                estacion.ingrediente_procesando.actualizar_estado()

    def celda_libre(self, posicion, chef_actual):
        fila, columna = posicion
        if not (0 <= fila < FILAS and 0 <= columna < COLUMNAS):
            return False
        if any(e.contiene(posicion) for e in self.estaciones):
            return False
        if any(c is not chef_actual and c.posicion == posicion for c in self.chefs):
            return False
        return True

    def estacion_frente_a(self, chef):
        df, dc = chef.mirando
        objetivo = (chef.fila + df, chef.columna + dc)
        for estacion in self.estaciones:
            if estacion.contiene(objetivo):
                return estacion
        return None

    def interactuar(self, chef):
        estacion = self.estacion_frente_a(chef)
        if estacion is None:
            self.mensaje = f"{chef.nombre} no tiene estacion enfrente."
            return
        self.mensaje = estacion.interactuar(self, chef)

    def entregar(self, chef):
        if chef.ingrediente is None:
            return self.revisar_bandeja()
        
        chef.ingrediente.actualizar_estado()
        if chef.ingrediente.estado == ESTADO_QUEMADO:
            chef.ingrediente = None
            return "Ingrediente quemado descartado."
        if not chef.ingrediente.esta_listo():
            return "El ingrediente todavia no esta listo."
        
        self.bandeja.append(chef.ingrediente)
        chef.ingrediente = None
        return f"Ingrediente agregado. Bandeja: {len(self.bandeja)} items. Entrega sin ingrediente para enviar."

    def revisar_bandeja(self):
        if not self.bandeja:
            return "La bandeja esta vacia."
        
        print("Bandeja:")
        for i in self.bandeja:
            print(i.nombre, i.estado)
        
        for receta in list(self.ordenes):
            if receta.comparar_receta(self.bandeja):
                self.ordenes.remove(receta)
                self.puntos += receta.puntos_actuales
                nombre = receta.nombre
                puntos = receta.puntos_actuales
                self.bandeja.clear()
                return f"Entregaste {nombre}. +{puntos} puntos."
        
        self.bandeja.clear()
        self.puntos = max(0, self.puntos - 20)
        return "Pedido incorrecto, bandeja descartada. -20 puntos."


def texto(superficie, fuente, contenido, x, y, color=COLOR_TEXTO):
    superficie.blit(fuente.render(contenido, True, color), (x, y))


def recortar(contenido, max_chars):
    return contenido if len(contenido) <= max_chars else contenido[:max_chars - 3] + "..."


class JuegoPygame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Crazy Snack Rush TEC")
        self.pantalla = pygame.display.set_mode((ANCHO, ALTO))
        self.reloj = pygame.time.Clock()
        self.fuente = pygame.font.SysFont("arial", 18)
        self.fuente_mediana = pygame.font.SysFont("arial", 24, bold=True)
        self.fuente_grande = pygame.font.SysFont("arial", 36, bold=True)
        self.escenarios = niveles()
        self.fondos = {}
        self.estado = "inicio"
        self.cocina = None

        ruta = RUTA_BASE / "assets/overcooked.png"
        if ruta.exists():
            imagen = pygame.image.load(str(ruta)).convert()
            self.fondo_inicio = pygame.transform.smoothscale(imagen, (ANCHO, ALTO))
        else:
            self.fondo_inicio = None

        ruta2 = RUTA_BASE / "assets/fondo4.png"
        if ruta2.exists():
            imagen = pygame.image.load(str(ruta2)).convert()
            self.fondo_menu = pygame.transform.smoothscale(imagen, (ANCHO, ALTO))
        else:
            self.fondo_menu = None

        ruta_fin = RUTA_BASE / "assets/fondo5.png"
        if ruta_fin.exists():
            imagen = pygame.image.load(str(ruta_fin)).convert()
            self.fondo_fin = pygame.transform.smoothscale(imagen, (ANCHO, ALTO))
        else:
            self.fondo_fin = None


    def dibujar_inicio(self):
        if self.fondo_inicio:
            self.pantalla.blit(self.fondo_inicio, (0, 0))
        else:
            self.pantalla.fill((20, 24, 30))

        texto(self.pantalla, self.fuente_mediana, "Presiona ESPACIO para comenzar",
            ANCHO // 2 - 250, ALTO // 2 + 250, COLOR_AMARILLO)

    def ejecutar(self):
        while True:
            if self.estado == "inicio":
                self.eventos_inicio()
                self.dibujar_inicio()
            elif self.estado == "menu":
                self.eventos_menu()
                self.dibujar_menu()
            elif self.estado == "juego":
                self.eventos_juego()
                self.actualizar_juego()
                self.dibujar_juego()
            elif self.estado == "fin":
                self.eventos_fin()
                self.dibujar_fin()
            pygame.display.flip()
            self.reloj.tick(FPS)

    def eventos_menu(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    self.iniciar_nivel(evento.key - pygame.K_1)
                if evento.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()


    def eventos_inicio(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    self.estado = "menu"
                if evento.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

    def iniciar_nivel(self, indice):
        self.cocina = Cocina(self.escenarios[indice], nivel=indice+1)
        self.cargar_fondo(self.cocina.escenario)
        self.estado = "juego"

    def cargar_fondo(self, escenario):
        fondo = escenario.get("fondo")
        if not fondo or fondo in self.fondos:
            return
        ruta = RUTA_BASE / fondo
        if ruta.exists():
            imagen = pygame.image.load(str(ruta)).convert()
            self.fondos[fondo] = pygame.transform.smoothscale(
                imagen,
                (COLUMNAS * ANCHO_TILE, FILAS * ANCHO_TILE),
            )

    def eventos_juego(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    self.estado = "menu"

                if evento.key == pygame.K_y:
                    chefs = self.cocina.chefs
                    chefs[0].imagen, chefs[1].imagen = chefs[1].imagen, chefs[0].imagen
                    chefs[0].nombre, chefs[1].nombre = chefs[1].nombre, chefs[0].nombre
                for chef in self.cocina.chefs:
                    if evento.key in chef.accion:
                        self.cocina.interactuar(chef)

        teclas = pygame.key.get_pressed()
        ahora_ms = pygame.time.get_ticks()
        for chef in self.cocina.chefs:
            for tecla, direccion in chef.controles.items():
                if teclas[tecla]:
                    chef.mover(direccion[0], direccion[1], self.cocina, ahora_ms)
                    break

    def actualizar_juego(self):
        self.cocina.actualizar()
        if self.cocina.tiempo_restante() <= 0:
            self.estado = "fin"

    def eventos_fin(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    self.estado = "menu"
                if evento.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

    def dibujar_menu(self):
        if self.fondo_menu:
            self.pantalla.blit(self.fondo_menu, (0, 0))
        else:
            self.pantalla.fill((36, 42, 48))


        texto(self.pantalla, self.fuente_grande, "Crazy Snack Rush TEC", 48, 48, COLOR_BLANCO)
        texto(self.pantalla, self.fuente_mediana, "Selecciona un nivel con 1, 2 o 3", 52, 104, (235, 230, 208))
        tarjetas = [
            ("1", "Tortugas Ninja", "Pizza de queso | Pizza de jamon y queso", COLOR_VERDE),
            ("2", "Cangrejo Cascarudo", "Cangreburger | Coral Bits | Kelp Shake", COLOR_AZUL),
            ("3", "Gusteau's", "Ratatouille | Boeuf Bourguignon | Soupe a l'oignon | Confit", COLOR_ROJO),
        ]
        y = 170
        for numero, titulo, recetas, color in tarjetas:
            rect = pygame.Rect(58, y, ANCHO - 800, 96)
            pygame.draw.rect(self.pantalla, (246, 242, 226), rect, border_radius=8)
            pygame.draw.rect(self.pantalla, color, (rect.x, rect.y, 78, rect.h), border_radius=8)
            texto(self.pantalla, self.fuente_grande, numero, rect.x + 28, rect.y + 24, COLOR_BLANCO)
            texto(self.pantalla, self.fuente_mediana, titulo, rect.x + 100, rect.y + 18)
            texto(self.pantalla, self.fuente, recetas, rect.x + 100, rect.y + 54)
            y += 120
        texto(self.pantalla, self.fuente, "Controles: Chef azul WASD + E. Chef rojo flechas + Enter/Right Ctrl.", 58, ALTO - 56, COLOR_BLANCO)

    def dibujar_juego(self):
        self.pantalla.fill(COLOR_FONDO)
        self.dibujar_tablero()
        self.dibujar_panel()

    def dibujar_tablero(self):
        fondo = self.cocina.escenario.get("fondo")
        if fondo in self.fondos:
            self.pantalla.blit(self.fondos[fondo], (0, 96))
            sombra = pygame.Surface((COLUMNAS * ANCHO_TILE, FILAS * ANCHO_TILE), pygame.SRCALPHA)
            sombra.fill((0, 0, 0, 24))
            self.pantalla.blit(sombra, (0, 96))
            grid = pygame.Surface((COLUMNAS * ANCHO_TILE, FILAS * ANCHO_TILE), pygame.SRCALPHA)
            for fila in range(FILAS + 1):
                y = fila * ANCHO_TILE
                pygame.draw.line(grid, (230, 245, 230, 70), (0, y), (COLUMNAS * ANCHO_TILE, y), 1)
            for columna in range(COLUMNAS + 1):
                x = columna * ANCHO_TILE
                pygame.draw.line(grid, (230, 245, 230, 70), (x, 0), (x, FILAS * ANCHO_TILE), 1)
            self.pantalla.blit(grid, (0, 96))
        else:
            for fila in range(FILAS):
                for columna in range(COLUMNAS):
                    rect = pygame.Rect(columna * ANCHO_TILE, fila * ANCHO_TILE + 96, ANCHO_TILE, ANCHO_TILE)
                    pygame.draw.rect(self.pantalla, COLOR_PISO, rect)
                    pygame.draw.rect(self.pantalla, COLOR_LINEA, rect, 1)

        for estacion in self.cocina.estaciones:
            x = estacion.columna * ANCHO_TILE
            y = estacion.fila * ANCHO_TILE + 96
            rect = pygame.Rect(
                x + 5,
                y + 5,
                estacion.ancho * ANCHO_TILE - 10,
                estacion.alto * ANCHO_TILE - 10,
            )
            if not estacion.visible:
                if estacion.ingrediente_procesando:
                    cx = x + estacion.ancho * ANCHO_TILE // 2
                    cy = y + estacion.alto * ANCHO_TILE // 2
                    pygame.draw.circle(self.pantalla, estacion.ingrediente_procesando.color, (cx, cy), 13)
                    if not estacion.ingrediente_procesando.esta_listo():
                        barra = pygame.Rect(cx - 22, cy + 18, 44, 6)
                        pygame.draw.rect(self.pantalla, (30, 30, 30), barra)
                        pygame.draw.rect(
                            self.pantalla,
                            COLOR_VERDE,
                            (barra.x, barra.y, int(barra.w * estacion.ingrediente_procesando.progreso()), barra.h),
                        )
                continue
            if fondo in self.fondos:
                marca = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                marca.fill((*estacion.color, 92))
                self.pantalla.blit(marca, rect.topleft)
                pygame.draw.rect(self.pantalla, COLOR_BLANCO, rect, 2, border_radius=8)
            else:
                pygame.draw.rect(self.pantalla, estacion.color, rect, border_radius=8)
            etiqueta = self.etiqueta_estacion(estacion)
            texto(self.pantalla, self.fuente_mediana, etiqueta, x + 18, y + 16, COLOR_BLANCO)
            if estacion.ingrediente_procesando:
                pygame.draw.circle(self.pantalla, estacion.ingrediente_procesando.color, (rect.right - 14, rect.y + 14), 10)

        for chef in self.cocina.chefs:
            x = chef.columna * ANCHO_TILE
            y = chef.fila * ANCHO_TILE + 96
            centro = (x + ANCHO_TILE // 2, y + ANCHO_TILE // 2)
            
            img_rect = chef.imagen.get_rect(center=centro)
            self.pantalla.blit(chef.imagen, img_rect)
          
            df, dc = chef.mirando
            punta = (centro[0] + dc * 25, centro[1] + df * 25)
            pygame.draw.line(self.pantalla, COLOR_BLANCO, centro, punta, 4)
            
            if chef.ingrediente:
                pygame.draw.circle(self.pantalla, chef.ingrediente.color, (x + 50, y + 14), 10)

        pygame.draw.rect(self.pantalla, (42, 46, 52), (0, 0, COLUMNAS * ANCHO_TILE, 96))
        texto(self.pantalla, self.fuente_grande, self.cocina.escenario["nombre"], 24, 18, COLOR_BLANCO)
        texto(self.pantalla, self.fuente_mediana, f"Tiempo: {self.cocina.tiempo_restante()}s", 24, 58, (245, 220, 120))
        texto(self.pantalla, self.fuente_mediana, f"Puntos: {self.cocina.puntos}", 210, 58, (142, 226, 160))
        texto(self.pantalla, self.fuente, self.cocina.mensaje, 380, 62, COLOR_BLANCO)

    def etiqueta_estacion(self, estacion):
        if estacion.etiqueta:
            return estacion.etiqueta
        if estacion.tipo == "entrega":
            return "E"
        if estacion.nombre == "Cocina":
            return "C"
        if estacion.nombre == "Tabla":
            return "T"
        if estacion.nombre == "Freidora":
            return "F"
        return estacion.nombre[0].upper()

    def dibujar_panel(self):
        x0 = COLUMNAS * ANCHO_TILE
        pygame.draw.rect(self.pantalla, COLOR_PANEL, (x0, 0, PANEL, ALTO))
        texto(self.pantalla, self.fuente_mediana, "Ordenes", x0 + 20, 18)
        y = 58
        for receta in self.cocina.ordenes:
            receta.actualizar_puntos()
            rect = pygame.Rect(x0 + 16, y, PANEL - 32, 92)
            pygame.draw.rect(self.pantalla, COLOR_BLANCO, rect, border_radius=8)
            pygame.draw.rect(self.pantalla, (205, 198, 180), rect, 2, border_radius=8)
            texto(self.pantalla, self.fuente_mediana, recortar(receta.nombre, 22), rect.x + 12, rect.y + 8)
            texto(self.pantalla, self.fuente, f"{receta.puntos_actuales} pts | castigo: {receta.segundos_restantes()}s", rect.x + 12, rect.y + 38)
            ingredientes = ", ".join(i.nombre for i in receta.ingredientes)
            texto(self.pantalla, self.fuente, recortar(ingredientes, 32), rect.x + 12, rect.y + 62)
            y += 104

        texto(self.pantalla, self.fuente_mediana, "Chefs", x0 + 20, y + 12)
        y += 48
        for chef in self.cocina.chefs:
            carga = chef.ingrediente.nombre if chef.ingrediente else "nada"
            estado = chef.ingrediente.estado if chef.ingrediente else ""
            pygame.draw.circle(self.pantalla, chef.color, (x0 + 32, y + 14), 12)
            texto(self.pantalla, self.fuente, f"{chef.nombre}: {recortar(carga, 20)} {estado}", x0 + 52, y + 2)
            if chef.ingrediente and chef.ingrediente.inicio_preparacion is not None:
                barra = pygame.Rect(x0 + 52, y + 26, 180, 8)
                pygame.draw.rect(self.pantalla, (210, 205, 190), barra)
                pygame.draw.rect(self.pantalla, COLOR_VERDE, (barra.x, barra.y, int(barra.w * chef.ingrediente.progreso()), barra.h))
            y += 54

        texto(self.pantalla, self.fuente_mediana, "Bandeja", x0 + 20, y + 8)
        y += 42
        if self.cocina.bandeja:
            for ingrediente in self.cocina.bandeja:
                pygame.draw.circle(self.pantalla, ingrediente.color, (x0 + 30, y + 10), 9)
                texto(self.pantalla, self.fuente, f"{ingrediente.nombre} ({ingrediente.estado})", x0 + 48, y)
                y += 24
        else:
            texto(self.pantalla, self.fuente, "vacia", x0 + 20, y)

        texto(self.pantalla, self.fuente, "Accion azul: E", x0 + 20, ALTO - 68)
        texto(self.pantalla, self.fuente, "Accion rojo: Enter o Ctrl derecho", x0 + 20, ALTO - 42)

    def dibujar_fin(self):
        if self.fondo_fin:
            self.pantalla.blit(self.fondo_fin, (0, 0))
        else:
            self.pantalla.fill((34, 38, 44))
        texto(self.pantalla, self.fuente_grande, "Partida terminada", 70, 120, COLOR_BLANCO)
        texto(self.pantalla, self.fuente_grande, f"Puntaje final: {self.cocina.puntos}", 70, 180, (245, 220, 120))
        texto(self.pantalla, self.fuente_mediana, "Presiona ESPACIO para volver al menu o ESC para salir.", 70, 260, COLOR_BLANCO)


def crear_escenario(nombre, recetas, ingredientes, spawn, fondo=None): 
    estaciones = [
        Estacion("Entrega", "entrega", 0, 7, COLOR_VERDE),
        Estacion("Cocina", "trabajo", 2, 0, COLOR_ROJO),
        Estacion("Tabla", "trabajo", 2, 15, COLOR_AZUL),
        Estacion("Freidora", "trabajo", 0, 0, COLOR_AMARILLO),]
    
    posiciones = [(8, 0), (8, 2), (8, 4), (8, 6), (8, 8), (8, 10), (8, 12), (8, 14), (4, 15)]
    for ingrediente, posicion in zip(ingredientes, posiciones):
        estaciones.append(
            Estacion(f"Despensa {ingrediente.nombre}", "despensa", posicion[0], posicion[1], COLOR_MORADO, ingrediente)
        )
    escenario = {"nombre": nombre, "recetas": recetas, "estaciones": estaciones, "spawn": spawn}
    if fondo:
        escenario["fondo"] = fondo
    return escenario


def crear_escenario_tortugas(recetas, masa, queso, jamon):
    estaciones = [
        Estacion("Entrega", "entrega", 1, 6, COLOR_VERDE, etiqueta="P", ancho=3, alto=1, visible=False),
        Estacion("Cocina", "trabajo", 1, 1, COLOR_ROJO, etiqueta="C", ancho=2, alto=2, visible=False),
        Estacion("Tabla", "trabajo", 3, 10, COLOR_AZUL, etiqueta="T", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {masa.nombre}", "despensa", 7, 6, COLOR_MORADO, masa, etiqueta="M", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {queso.nombre}", "despensa", 7, 8, COLOR_MORADO, queso, etiqueta="Q", ancho=3, alto=2, visible=False),
        Estacion(f"Despensa {jamon.nombre}", "despensa", 7, 11, COLOR_MORADO, jamon, etiqueta="J", ancho=2, alto=2, visible=False),
    ]
    return {
        "nombre": "Nivel 1 - Tortugas Ninja",
        "recetas": recetas,
        "estaciones": estaciones,
        "spawn": 10,
        "fondo": "assets/tortugas_ninja_cocina.png",
        "chefs": [(6, 6), (6, 12)],
    }

def crear_escenario_cangrejo(recetas, pan, carne, lechuga, papa, kelp, hielo):
    estaciones = [
        Estacion("Entrega", "entrega", 1, 7, COLOR_VERDE, etiqueta="E", ancho=2, alto=2, visible=False),
        Estacion("Cocina", "trabajo", 3, 1, COLOR_ROJO, etiqueta="C", ancho=2, alto=2, visible=False),
        Estacion("Tabla", "trabajo", 3, 15, COLOR_AZUL, etiqueta="T", ancho=2, alto=2, visible=False),
        Estacion("Freidora", "trabajo", 1, 1, COLOR_AMARILLO, etiqueta="F", ancho=2, alto=1, visible=False),
        Estacion(f"Despensa {pan.nombre}", "despensa", 6, 3, COLOR_MORADO, pan, etiqueta="P", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {carne.nombre}", "despensa", 6, 5, COLOR_MORADO, carne, etiqueta="Ca", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {lechuga.nombre}", "despensa", 6, 7, COLOR_MORADO, lechuga, etiqueta="L", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {papa.nombre}", "despensa", 6, 9, COLOR_MORADO, papa, etiqueta="Pa", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {kelp.nombre}", "despensa", 6, 11, COLOR_MORADO, kelp, etiqueta="K", ancho=2, alto=2, visible=False),
        Estacion(f"Despensa {hielo.nombre}", "despensa", 6, 13, COLOR_MORADO, hielo, etiqueta="H", ancho=2, alto=2, visible=False),
    ]
    return {
        "nombre": "Nivel 2 - Cangrejo Cascarudo",
        "recetas": recetas,
        "estaciones": estaciones,
        "spawn": 8,
        "fondo": "assets/fondo_bob.png",
        "chefs": [(6, 6), (6, 12)],
    }

def crear_escenario_gusteau(recetas, berenjena, zucchini, tomate, res, zanahoria, cebolla, caldo, pato, papa_gratin):
    estaciones = [
        Estacion("Entrega", "entrega", 1, 7, COLOR_VERDE, etiqueta="E", ancho=3, alto=1, visible=False),
        Estacion("Cocina", "trabajo", 1, 1, COLOR_ROJO, etiqueta="C", ancho=2, alto=6, visible=False),
        Estacion("Tabla", "trabajo", 3, 14, COLOR_AZUL, etiqueta="T", ancho=1, alto=2, visible=False),
        Estacion("Freidora", "trabajo", 2, 11, COLOR_AMARILLO, etiqueta="F", ancho=3, alto=1, visible=False),
        Estacion(f"Despensa {berenjena.nombre}", "despensa", 8, 2, COLOR_MORADO, berenjena, etiqueta="Be", ancho=1, alto=1, visible=False),
        Estacion(f"Despensa {zucchini.nombre}", "despensa", 8, 3, COLOR_MORADO, zucchini, etiqueta="Z", ancho=1, alto=2-1, visible=False),
        Estacion(f"Despensa {tomate.nombre}", "despensa", 8, 4, COLOR_MORADO, tomate, etiqueta="To", ancho=2, alto=1, visible=False),
        Estacion(f"Despensa {res.nombre}", "despensa", 8, 6, COLOR_MORADO, res, etiqueta="R", ancho=1, alto=1, visible=False),
        Estacion(f"Despensa {zanahoria.nombre}", "despensa", 8, 7, COLOR_MORADO, zanahoria, etiqueta="Za", ancho=2, alto=1, visible=False),
        Estacion(f"Despensa {cebolla.nombre}", "despensa", 8, 9, COLOR_MORADO, cebolla, etiqueta="Ce", ancho=1, alto=1, visible=False),
        Estacion(f"Despensa {caldo.nombre}", "despensa", 8, 10, COLOR_MORADO, caldo, etiqueta="Ca", ancho=2, alto=1, visible=False),
        Estacion(f"Despensa {pato.nombre}", "despensa", 8, 12, COLOR_MORADO, pato, etiqueta="Pa", ancho=1, alto=1, visible=False),
        Estacion(f"Despensa {papa_gratin.nombre}", "despensa", 8, 13, COLOR_MORADO, papa_gratin, etiqueta="Pg", ancho=1, alto=1, visible=False),
    ]
    return {
        "nombre": "Nivel 3 - Gusteau's",
        "recetas": recetas,
        "estaciones": estaciones,
        "spawn": 7,
        "fondo": "assets/fondo3.png",
        "chefs": [(6, 6), (6, 12)],
    }




def niveles():
    masa = PanBase("masa de pizza", "base", "Tabla", 2, color=(214, 174, 101))
    queso = VegetalFruta("queso", "vegetal/fruta", "Tabla", 2, color=(248, 218, 82))
    jamon = Proteina("jamon", "proteina", "Cocina", 3, 8, color=(232, 128, 142))
    pizza_queso = Receta("Pizza de queso", [masa, queso])
    pizza_jamon = Receta("Pizza de jamon y queso", [masa, queso, jamon])

    pan = PanBase("pan", "base", "Tabla", 2, color=(218, 162, 86))
    carne = Proteina("carne", "proteina", "Cocina", 4, 9, color=(121, 71, 50))
    lechuga = VegetalFruta("lechuga", "vegetal/fruta", "Tabla", 2, color=(84, 188, 96))
    papa = VegetalFruta("papas coral", "vegetal/fruta", "Freidora", 3, color=(238, 190, 88))
    kelp = VegetalFruta("kelp", "vegetal/fruta", "Tabla", 2, color=(42, 150, 98))
    hielo = VegetalFruta("hielo", "vegetal/fruta", None, color=(166, 225, 245))
    cangreburger = Receta("Cangreburger", [pan, carne, lechuga])
    coral_bits = Receta("Coral Bits", [papa])
    kelp_shake = Receta("Kelp Shake", [kelp, hielo])

    berenjena = VegetalFruta("berenjena", "vegetal/fruta", "Tabla", 2, color=(111, 64, 150))
    zucchini = VegetalFruta("zucchini", "vegetal/fruta", "Tabla", 2, color=(70, 150, 78))
    tomate = VegetalFruta("tomate", "vegetal/fruta", "Tabla", 2, color=(215, 66, 62))
    res = Proteina("res", "proteina", "Cocina", 5, 11, color=(126, 65, 48))
    zanahoria = VegetalFruta("zanahoria", "vegetal/fruta", "Tabla", 2, color=(234, 125, 48))
    cebolla = VegetalFruta("cebolla", "vegetal/fruta", "Tabla", 2, color=(225, 215, 185))
    caldo = PanBase("caldo", "base", "Cocina", 3, 9, color=(185, 130, 64))
    pato = Proteina("pato", "proteina", "Cocina", 5, 12, color=(153, 85, 55))
    papa_gratin = VegetalFruta("papa gratinada", "vegetal/fruta", "Freidora", 4, color=(221, 184, 112))
    ratatouille = Receta("Ratatouille", [berenjena, zucchini, tomate])
    boeuf = Receta("Boeuf Bourguignon", [res, zanahoria, cebolla])
    soupe = Receta("Soupe a l'oignon", [cebolla, caldo])
    confit = Receta("Confit de Canard", [pato, papa_gratin])

    return [
        crear_escenario_tortugas([pizza_queso, pizza_jamon], masa, queso, jamon),
        crear_escenario_cangrejo([cangreburger, coral_bits, kelp_shake], pan, carne, lechuga, papa, kelp, hielo),
        crear_escenario_gusteau([ratatouille, boeuf, soupe, confit], berenjena, zucchini, tomate, res, zanahoria, cebolla, caldo, pato, papa_gratin,) ,]


if __name__ == "__main__":
    JuegoPygame().ejecutar()