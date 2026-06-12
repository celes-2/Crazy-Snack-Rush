import pygame
import os

pygame.init()
pantalla = pygame.display.set_mode((1000, 600))
pygame.display.set_caption("Mapa de Niveles")

BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
AZUL = (0, 100, 255)
VERDE = (0, 180, 0)
GRIS = (120, 120, 120)
AMARILLO = (255, 255, 0)
CAFE = (139, 69, 19)
CELESTE=(135, 206, 250)

fuente = pygame.font.SysFont("Times New Roman", 35)
fuente_pequena = pygame.font.SysFont("Times New Roman", 30)

fotos = os.path.dirname(__file__)
carpeta = os.path.join(fotos, "imagenes")

fondo = pygame.image.load( os.path.join(carpeta, "overcooked.png")).convert()
fondo = pygame.transform.scale(fondo, (1000, 600))
mapa = pygame.image.load( os.path.join(carpeta, "mapa2.png")).convert()
mapa = pygame.transform.scale(mapa, (1000, 600))



niveles = [
    {"nombre": "Nivel 1", "x": 150, "y": 250, "bloqueado": False},
    {"nombre": "Nivel 2", "x": 500, "y": 250, "bloqueado": False},
    {"nombre": "Nivel 3", "x": 850, "y": 250, "bloqueado": False},
]

pantalla_actual = "inicio"
nivel_actual = ""

corriendo = True

while corriendo:

    for evento in pygame.event.get():

        if evento.type == pygame.QUIT:
            corriendo = False

        if evento.type == pygame.MOUSEBUTTONDOWN:

            mouse_x, mouse_y = pygame.mouse.get_pos()

            if pantalla_actual == "mapa":

                for nivel in niveles:

                    rect = pygame.Rect(nivel["x"] - 40, nivel["y"] - 40, 80, 80)

                    if rect.collidepoint(mouse_x, mouse_y):

                        if not nivel["bloqueado"]:
                            pantalla_actual = "nivel"
                            nivel_actual = nivel["nombre"]

            elif pantalla_actual == "nivel":

                boton = pygame.Rect(20, 20, 120, 50)

                if boton.collidepoint(mouse_x, mouse_y):
                    pantalla_actual = "mapa"

            elif pantalla_actual== "inicio":
                boton= pygame.Rect(420,500,100,50)
                if boton.collidepoint(mouse_x, mouse_y):
                    pantalla_actual="mapa"

    pantalla.fill(NEGRO)

    if pantalla_actual == "mapa":
        pantalla.blit(mapa,(0,0))
        titulo = fuente.render("Selecciona un nivel", True, BLANCO)
        pantalla.blit(titulo, (300, 50))

        for i in range(len(niveles) - 1):

            pygame.draw.line(pantalla, BLANCO, (niveles[i]["x"], niveles[i]["y"]), (niveles[i + 1]["x"], niveles[i + 1]["y"]),5)

        for i, nivel in enumerate(niveles):

            color = VERDE

            if nivel["bloqueado"]:
                color = GRIS

            pygame.draw.circle(pantalla, color,(nivel["x"], nivel["y"]), 40  )

            numero = fuente.render(str(i + 1), True, BLANCO)
            pantalla.blit(numero,
                           (nivel["x"] - 10, nivel["y"] - 15))

            nombre = fuente_pequena.render(
                nivel["nombre"],
                True,
                BLANCO
            )

            pantalla.blit(nombre, (nivel["x"] - 40, nivel["y"] + 50))

    elif pantalla_actual == "nivel":
        if nivel_actual=="Nivel 1":
            pantalla.fill(AZUL)

            texto = fuente.render(
                "Estas en " + nivel_actual,
                True,
                BLANCO
            )

            pantalla.blit(texto, (250, 200))

            mensaje = fuente_pequena.render(
                "Aqui iria el juego",
                True,
                BLANCO
            )

            pantalla.blit(mensaje, (300, 250))

            # Botón volver
            pygame.draw.rect(
                pantalla,
                AMARILLO,
                (20, 20, 120, 50)
            )

            volver = fuente_pequena.render(
                "Volver",
                True,
                NEGRO
            )

            pantalla.blit(volver, (45, 35))

    elif pantalla_actual== "inicio":
        pantalla.blit(fondo,(0,0))
        pygame.draw.rect(pantalla, BLANCO, (420,500,100,50))
        inicio=fuente.render("Inicio", True, GRIS)
        pantalla.blit(inicio, (430,510))
    pygame.display.update()

pygame.quit()