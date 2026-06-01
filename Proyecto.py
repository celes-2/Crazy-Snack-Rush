import pygame

pygame.init()

ventana = pygame.display.set_mode((1200, 700))
pygame.display.set_caption("Mi ventana")

ejecutando = True

while ejecutando:

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            ejecutando = False

    pygame.display.update()

pygame.quit()