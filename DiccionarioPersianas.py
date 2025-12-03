DICCIONARIO = {
    "acciones": ["abrir", "abre", "cerrar", "cierra", "subir", "sube", "bajar", "baja"],
    "objetos": ["persiana", "persianas", "cortina", "cortinas"],
    "ubicaciones": ["salon", "salón", "habitacion", "habitación"],
    "porcentajes": [str(i) for i in range(0, 101, 25)]
}

NUMEROS_TEXTO = {
    "cero": 0,
    "veinticinco": 25,
    "cincuenta": 50,
    "setenta y cinco": 75,
    "setentaicinco": 75,
    "cien": 100,
    "ciento": 100,
}

def parse_command(frase: str) -> dict:
    frase_original = frase.lower().replace("%", "").replace("porciento", "").replace("por ciento", "")
    
    porcentaje = None
    for numero_texto, valor in NUMEROS_TEXTO.items():
        if numero_texto in frase_original:
            porcentaje = valor
            print(f"Detectado '{numero_texto}' = {valor}%")
            break
    
    tokens = frase_original.split()

    accion = next((t for t in tokens if t in DICCIONARIO["acciones"]), None)
    objeto = next((t for t in tokens if t in DICCIONARIO["objetos"]), None)
    ubicacion = next((t for t in tokens if t in DICCIONARIO["ubicaciones"]), None)

    # Si no se encontró porcentaje en texto, buscar en tokens numéricos
    if porcentaje is None:
        for t in tokens:
            if t in DICCIONARIO["porcentajes"]:
                porcentaje = int(t)
                break
            elif t.isdigit():
                porcentaje = int(t)
                print(f"Detectado dígito: {porcentaje}%")
                break

    return {
        "accion": accion,
        "objeto": objeto,
        "ubicacion": ubicacion,
        "porcentaje": porcentaje
    }