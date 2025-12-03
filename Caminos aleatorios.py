import random

# Grafo no dirigido con pesos
grafo = {
    'A': {'B':15, 'C':20, 'E':10},
    'B': {'A':15, 'D':15},
    'C': {'A':20, 'F':10},
    'D': {'B':15, 'E':15, 'G':10},
    'E': {'A':10, 'D':15, 'G':5},
    'F': {'C':10, 'H':10},
    'G': {'D':10, 'E':5, 'H':5, 'I':15, 'J':20},
    'H': {'F':10, 'G':5},
    'I': {'G':15, 'K':10},
    'J': {'G':20, 'K':10},
    'K': {'I':10, 'J':10}
}

def ruta_aleatoria(grafo, inicio, destino, max_intentos=100):
    mejor_camino = None
    mejor_costo = float('inf')

    print(f"Buscando rutas aleatorias desde {inicio} hasta {destino}\n")

    for intento in range(1, max_intentos + 1):
        actual = inicio
        visitados = {inicio}
        camino = [inicio]
        costo_total = 0
        valido = True

        while actual != destino:
            vecinos = [v for v in grafo[actual] if v not in visitados]
            if not vecinos:
                valido = False
                break

            # Selección aleatoria inversamente proporcional al peso
            pesos = [1 / grafo[actual][v] for v in vecinos]
            siguiente = random.choices(vecinos, weights=pesos, k=1)[0]

            costo_total += grafo[actual][siguiente]
            visitados.add(siguiente)
            camino.append(siguiente)
            actual = siguiente

        if valido:
            print(f"Intento {intento:02}: {' -> '.join(camino)} | Costo: {costo_total}")
            if costo_total < mejor_costo:
                mejor_costo = costo_total
                mejor_camino = camino
        else:
            print(f"Intento {intento:02}: Sin ruta válida (atascado)")

    print("\n Mejor resultado encontrado:")
    if mejor_camino:
        print(f"Ruta óptima: {' -> '.join(mejor_camino)}")
        print(f"Costo total: {mejor_costo}")
    else:
        print("No se encontró una ruta válida en los intentos dados.")

# Ejemplo: de A a K con 20 intentos
ruta_aleatoria(grafo, 'A', 'K', max_intentos=50)
