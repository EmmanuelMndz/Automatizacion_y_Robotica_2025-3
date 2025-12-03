import pygame
import random

pygame.init()


ANCHO_CELDA = 40
FILAS = 15
COLUMNAS = 15
ANCHO_VENTANA = COLUMNAS * ANCHO_CELDA
ALTO_VENTANA = FILAS * ANCHO_CELDA

# Colores
NEGRO = (0, 0, 0)
BLANCO = (255, 255, 255)
AZUL = (100, 149, 237)
VERDE = (0, 255, 0)
ROJO = (255, 0, 0)
CYAN = (0, 255, 255)

# Crear ventana
ventana = pygame.display.set_mode((ANCHO_VENTANA, ALTO_VENTANA))
pygame.display.set_caption("Laberinto Procedural 15x15")

class Celda:
    def __init__(self, fila, col):
        self.fila = fila
        self.col = col
        self.visitada = False
        self.paredes = {'arriba': True, 'derecha': True, 'abajo': True, 'izquierda': True}
        self.es_entrada = False
        self.es_salida = False
        self.es_salida_falsa = False
    
    def dibujar(self, ventana):
        x = self.col * ANCHO_CELDA
        y = self.fila * ANCHO_CELDA
        
        # Dibujar celda especial
        if self.es_entrada:
            pygame.draw.rect(ventana, VERDE, (x + 2, y + 2, ANCHO_CELDA - 4, ANCHO_CELDA - 4))
        elif self.es_salida:
            pygame.draw.rect(ventana, ROJO, (x + 2, y + 2, ANCHO_CELDA - 4, ANCHO_CELDA - 4))

        
        # Dibujar paredes
        if self.paredes['arriba']:
            pygame.draw.line(ventana, BLANCO, (x, y), (x + ANCHO_CELDA, y), 2)
        if self.paredes['derecha']:
            pygame.draw.line(ventana, BLANCO, (x + ANCHO_CELDA, y), (x + ANCHO_CELDA, y + ANCHO_CELDA), 2)
        if self.paredes['abajo']:
            pygame.draw.line(ventana, BLANCO, (x, y + ANCHO_CELDA), (x + ANCHO_CELDA, y + ANCHO_CELDA), 2)
        if self.paredes['izquierda']:
            pygame.draw.line(ventana, BLANCO, (x, y), (x, y + ANCHO_CELDA), 2)

class Jugador:
    def __init__(self, fila, col):
        self.fila = fila
        self.col = col
    
    def dibujar(self, ventana):
        x = self.col * ANCHO_CELDA + ANCHO_CELDA // 2
        y = self.fila * ANCHO_CELDA + ANCHO_CELDA // 2
        pygame.draw.circle(ventana, CYAN, (x, y), ANCHO_CELDA // 3)
    
    def mover(self, direccion, laberinto):
        celda_actual = laberinto[self.fila][self.col]
        
        if direccion == 'w' and not celda_actual.paredes['arriba']:
            self.fila -= 1
        elif direccion == 's' and not celda_actual.paredes['abajo']:
            self.fila += 1
        elif direccion == 'a' and not celda_actual.paredes['izquierda']:
            self.col -= 1
        elif direccion == 'd' and not celda_actual.paredes['derecha']:
            self.col += 1

def crear_laberinto():
    # Crear grid de celdas
    grid = [[Celda(fila, col) for col in range(COLUMNAS)] for fila in range(FILAS)]
    
    # Algoritmo de generación 
    pila = []
    celda_actual = grid[0][0]
    celda_actual.visitada = True
    
    while True:
        vecinos = []
        fila, col = celda_actual.fila, celda_actual.col
        
        # Arriba
        if fila > 0 and not grid[fila - 1][col].visitada:
            vecinos.append(('arriba', grid[fila - 1][col]))
        # Derecha
        if col < COLUMNAS - 1 and not grid[fila][col + 1].visitada:
            vecinos.append(('derecha', grid[fila][col + 1]))
        # Abajo
        if fila < FILAS - 1 and not grid[fila + 1][col].visitada:
            vecinos.append(('abajo', grid[fila + 1][col]))
        # Izquierda
        if col > 0 and not grid[fila][col - 1].visitada:
            vecinos.append(('izquierda', grid[fila][col - 1]))
        
        if vecinos:
            direccion, siguiente = random.choice(vecinos)
            
            # Remover paredes entre celdas
            if direccion == 'arriba':
                celda_actual.paredes['arriba'] = False
                siguiente.paredes['abajo'] = False
            elif direccion == 'derecha':
                celda_actual.paredes['derecha'] = False
                siguiente.paredes['izquierda'] = False
            elif direccion == 'abajo':
                celda_actual.paredes['abajo'] = False
                siguiente.paredes['arriba'] = False
            elif direccion == 'izquierda':
                celda_actual.paredes['izquierda'] = False
                siguiente.paredes['derecha'] = False
            
            pila.append(celda_actual)
            siguiente.visitada = True
            celda_actual = siguiente
        elif pila:
            celda_actual = pila.pop()
        else:
            break
    
    return grid

def crear_salidas_falsas_conectadas(laberinto):
    celdas_borde_disponibles = []
    
    # Recopilar celdas de borde que tienen al menos una pared hacia afuera
    # Borde superior
    for col in range(1, COLUMNAS - 1):
        celda = laberinto[0][col]
        if not celda.paredes['arriba']:
            continue
        if not celda.paredes['abajo'] or not celda.paredes['izquierda'] or not celda.paredes['derecha']:
            celdas_borde_disponibles.append(('arriba', celda))
    
    # Borde inferior
    for col in range(1, COLUMNAS - 1):
        celda = laberinto[FILAS - 1][col]
        if not celda.paredes['abajo']:
            continue
        if not celda.paredes['arriba'] or not celda.paredes['izquierda'] or not celda.paredes['derecha']:
            celdas_borde_disponibles.append(('abajo', celda))
    
    # Borde izquierdo
    for fila in range(1, FILAS - 1):
        celda = laberinto[fila][0]
        if not celda.paredes['izquierda']:
            continue
        if not celda.paredes['derecha'] or not celda.paredes['arriba'] or not celda.paredes['abajo']:
            celdas_borde_disponibles.append(('izquierda', celda))
    
    # Borde derecho
    for fila in range(1, FILAS - 1):
        celda = laberinto[fila][COLUMNAS - 1]
        if not celda.paredes['derecha']:
            continue
        if not celda.paredes['izquierda'] or not celda.paredes['arriba'] or not celda.paredes['abajo']:
            celdas_borde_disponibles.append(('derecha', celda))
    
    # Salidas falsas aleatorias
    if celdas_borde_disponibles:
        num_salidas_falsas = min(random.randint(3, 5), len(celdas_borde_disponibles))
        salidas_falsas_seleccionadas = random.sample(celdas_borde_disponibles, num_salidas_falsas)
        
        for direccion, celda in salidas_falsas_seleccionadas:
            celda.es_salida_falsa = True
            celda.paredes[direccion] = False

# Generar laberinto
laberinto = crear_laberinto()
laberinto[0][0].es_entrada = True
laberinto[FILAS - 1][COLUMNAS - 1].es_salida = True
crear_salidas_falsas_conectadas(laberinto)

# Crear jugador en la entrada
jugador = Jugador(0, 0)

# Variable para controlar el juego
juego_ganado = False
fuente = pygame.font.Font(None, 50)

# Loop principal
ejecutando = True
reloj = pygame.time.Clock()

while ejecutando:
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            ejecutando = False
        
        # Controles del jugador
        if evento.type == pygame.KEYDOWN and not juego_ganado:
            if evento.key == pygame.K_w:
                jugador.mover('w', laberinto)
            elif evento.key == pygame.K_s:
                jugador.mover('s', laberinto)
            elif evento.key == pygame.K_a:
                jugador.mover('a', laberinto)
            elif evento.key == pygame.K_d:
                jugador.mover('d', laberinto)
            
            # Verificar si llegó a la salida
            if jugador.fila == FILAS - 1 and jugador.col == COLUMNAS - 1:
                juego_ganado = True
    
    
    ventana.fill(NEGRO)
    
    for fila in laberinto:
        for celda in fila:
            celda.dibujar(ventana)
    
    # Dibujar jugador
    jugador.dibujar(ventana)
    
    # Mostrar mensaje de victoria
    if juego_ganado:
        texto = fuente.render("listo", True, BLANCO)
        rect_texto = texto.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA // 2))
        # Fondo semi-transparente
        s = pygame.Surface((ANCHO_VENTANA, 80))
        s.set_alpha(200)
        s.fill(NEGRO)
        ventana.blit(s, (0, ALTO_VENTANA // 2 - 40))
        ventana.blit(texto, rect_texto)
    
    pygame.display.flip()
    reloj.tick(60)

pygame.quit()