import pygame
import random

# Inicializar Pygame
pygame.init()

# Configuración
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
        
        # Celdas inicio y final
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
        self.camino = []
    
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

def resolver_laberinto(laberinto, inicio, fin):
    import heapq
    
    # Cola de prioridad: (distancia, fila, col, camin o)
    cola = [(0, inicio[0], inicio[1], [(inicio[0], inicio[1])])]
    visitados = set()
    distancias = {inicio: 0}
    
    while cola:
        dist_actual, fila, col, camino = heapq.heappop(cola)
        
        #Continua si ya fue visitado
        if (fila, col) in visitados:
            continue
        
        visitados.add((fila, col))
        
        # Si llegamos al final
        if (fila, col) == fin:
            return camino
        
        # Verificar que la celda está dentro de los límites
        if fila < 0 or fila >= FILAS or col < 0 or col >= COLUMNAS:
            continue
        
        celda_actual = laberinto[fila][col]
        
        # Explorar vecinos (cada movimiento tiene costo 1)
        vecinos = []
        
        # Arriba
        if fila > 0 and not celda_actual.paredes['arriba']:
            vecinos.append((fila - 1, col))
        
        # Derecha
        if col < COLUMNAS - 1 and not celda_actual.paredes['derecha']:
            vecinos.append((fila, col + 1))
        
        # Abajo
        if fila < FILAS - 1 and not celda_actual.paredes['abajo']:
            vecinos.append((fila + 1, col))
        
        # Izquierda
        if col > 0 and not celda_actual.paredes['izquierda']:
            vecinos.append((fila, col - 1))
        
        for vecino_fila, vecino_col in vecinos:
            if (vecino_fila, vecino_col) not in visitados:
                nueva_distancia = dist_actual + 1
                vecino = (vecino_fila, vecino_col)
                
                # Si encontramos un camino más corto
                if vecino not in distancias or nueva_distancia < distancias[vecino]:
                    distancias[vecino] = nueva_distancia
                    nuevo_camino = camino + [vecino]
                    heapq.heappush(cola, (nueva_distancia, vecino_fila, vecino_col, nuevo_camino))
    
    return []

def dibujar_camino(ventana, camino):
    """Dibuja el camino de solución en el laberinto"""
    if len(camino) < 2:
        return
    
    for i in range(len(camino) - 1):
        fila1, col1 = camino[i]
        fila2, col2 = camino[i + 1]
        
        x1 = col1 * ANCHO_CELDA + ANCHO_CELDA // 2
        y1 = fila1 * ANCHO_CELDA + ANCHO_CELDA // 2
        x2 = col2 * ANCHO_CELDA + ANCHO_CELDA // 2
        y2 = fila2 * ANCHO_CELDA + ANCHO_CELDA // 2
        
        pygame.draw.line(ventana, CYAN, (x1, y1), (x2, y2), 4)

def crear_laberinto():
    # Creacion de celdas
    grid = [[Celda(fila, col) for col in range(COLUMNAS)] for fila in range(FILAS)]
    
    # Generacion
    pila = []
    celda_actual = grid[0][0]
    celda_actual.visitada = True
    
    while True:
        # Encontrar vecinos no visitados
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
            # Elegir vecino aleatorio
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

# Resolucion
camino_solucion = resolver_laberinto(laberinto, (0, 0), (FILAS - 1, COLUMNAS - 1))


fuente = pygame.font.Font(None, 36)
ejecutando = True
reloj = pygame.time.Clock()

while ejecutando:
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            ejecutando = False
    ventana.fill(NEGRO)
    for fila in laberinto:
        for celda in fila:
            celda.dibujar(ventana)
    

    dibujar_camino(ventana, camino_solucion)
    
    
    if camino_solucion:
        texto = fuente.render(f"Solucion: {len(camino_solucion)} pasos", True, BLANCO)
        ventana.blit(texto, (10, 10))
    
    pygame.display.flip()
    reloj.tick(60)

pygame.quit()