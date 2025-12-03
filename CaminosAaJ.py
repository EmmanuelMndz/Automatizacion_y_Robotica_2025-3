import random

# ===============================
# Definición de las capas (de la imagen)
# ===============================
layers = {
    "B": [10, 7, 12, 5],
    "C": [12, 9, 6],
    "D": [15, 10, 5, 8],
    "E": [6, 10, 15, 9, 12],
    "F": [4, 11, 7],
    "G": [8, 12, 16, 10, 7],
    "H": [14, 10, 6, 8],
    "I": [14, 8, 6]
}

layer_names = list(layers.keys())

# ===============================
# Función para generar un camino aleatorio
# ===============================
def random_path(layers):
    path = {}
    total = 0
    for layer in layers:
        choice = random.choice(layers[layer])
        path[layer] = choice
        total += choice
    return path, total


# Backtracking para encontrar un nuevo camino
def backtrack_better_path(layers, max_weight):
    layer_list = list(layers.keys())
    n = len(layer_list)
    path = {}
    total = 0
    index = 0
    used_indices = {layer: [] for layer in layer_list}

    while index < n:
        layer = layer_list[index]
        options = layers[layer]
        available = [v for v in options if v not in used_indices[layer]]

        if not available:
            # No quedan opciones, retroceder
            used_indices[layer] = []  # reset opciones
            if index == 0:
                print("No hay camino posible con menor peso.")
                return None, None
            # Retrocede una capa
            prev_layer = layer_list[index - 1]
            total -= path[prev_layer]
            used_indices[prev_layer].append(path[prev_layer])
            index -= 1
            continue

        # Escoge una opción aleatoria entre las disponibles
        choice = random.choice(available)
        path[layer] = choice
        total = sum(path.values())

        # Verifica si el peso actual excede el máximo permitido
        if total >= max_weight:
            # Descartar esta opción y seguir intentando en la misma capa
            used_indices[layer].append(choice)
            total -= choice
        else:
            # Avanzar a la siguiente capa
            index += 1

    return path, total


if __name__ == "__main__":
    random.seed()  

    # Paso 1: Camino aleatorio inicial
    initial_path, initial_weight = random_path(layers)
    print("Camino aleatorio inicial:")
    print(initial_path)
    print(f"Peso total: {initial_weight}\n")

    # Paso 2: Camino con backtracking que pese menos
    better_path, better_weight = backtrack_better_path(layers, initial_weight)

    if better_path:
        print("Nuevo camino encontrado con peso menor:")
        print(better_path)
        print(f"Peso total: {better_weight}")
    else:
        print("No se encontró un camino con peso menor.")
