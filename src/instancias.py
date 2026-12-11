# instancias.py
# Proyecto ADA 2026-2: configuracion de prompts con presupuesto limitado
#
# Aqui se generan los datos del problema. Como no tenemos GPU ni el modelo real,
# todo es sintetico (el enunciado lo permite).
#
# La idea es la misma de la reduccion a Cobertura Maxima:
#   - hay un universo de reglas (formato, contenido, etc.)
#   - cada opcion de cada categoria ayuda a cumplir algunas reglas
#   - cada instancia de prueba exige algunas reglas
#   - una configuracion pasa la instancia si entre sus 5 opciones cubren
#     TODAS las reglas que la instancia exige (todo o nada)

import random

CATEGORIAS = ["rol", "estrategia", "formato", "estilo", "cierre"]

# caso base: 5 categorias con 8 opciones cada una -> 8^5 = 32768 configuraciones
OPCIONES_BASE = [8, 8, 8, 8, 8]
N_BASE = 150                      # instancias de prueba

# tamaños mas pequeños para ver como crecen los tiempos (experimentos)
# 1024, 3125, 3840 (el del enunciado), 7776, 16807 y 32768
TAMANOS = [
    [4, 4, 4, 4, 4],
    [5, 5, 5, 5, 5],
    [8, 6, 5, 4, 4],
    [6, 6, 6, 6, 6],
    [7, 7, 7, 7, 7],
    [8, 8, 8, 8, 8],
]

NUM_REGLAS = 20                   # tamaño del universo de reglas
PROB_CUBRIR = 0.15                # prob. de que una opcion cubra una regla
MAX_REGLAS_INSTANCIA = 4          # cada instancia exige de 1 a 4 reglas


def total_configuraciones(opciones):
    # |C| = k1 * k2 * ... * k5
    total = 1
    for k in opciones:
        total = total * k
    return total


def generar_problema(opciones=OPCIONES_BASE, n=N_BASE, semilla=1,
                     max_reglas=MAX_REGLAS_INSTANCIA):
    # Devuelve un diccionario con todo el problema.
    # Con la misma semilla siempre sale el mismo problema.
    azar = random.Random(semilla)

    # reglas[cat][op] = conjunto de reglas que cubre la opcion op de la categoria cat
    reglas = []
    for k in opciones:
        de_la_categoria = []
        for op in range(k):
            cubre = set()
            for r in range(NUM_REGLAS):
                if azar.random() < PROB_CUBRIR:
                    cubre.add(r)
            de_la_categoria.append(cubre)
        reglas.append(de_la_categoria)

    # instancias[i] = conjunto de reglas que exige la instancia i
    instancias = []
    for i in range(n):
        cuantas = azar.randint(1, max_reglas)
        exige = set(azar.sample(range(NUM_REGLAS), cuantas))
        instancias.append(exige)

    problema = {
        "opciones": list(opciones),
        "reglas": reglas,
        "instancias": instancias,
        "n": n,
        "consultas": 0,     # contador de consultas al modelo (lo que cuesta GPU)
    }
    return problema


def armar_prompt(problema, config):
    # Une las reglas que cubren las opciones elegidas (una por categoria).
    # config es una lista o tupla, por ejemplo (3, 0, 7, 2, 5)
    cubiertas = set()
    for cat in range(len(config)):
        cubiertas = cubiertas | problema["reglas"][cat][config[cat]]
    return cubiertas


def consultar(problema, cubiertas, i):
    # Esto simula UNA consulta al modelo: se le manda el prompt con la
    # instancia i y responde 1 (cumplio todas las reglas) o 0.
    # Cada llamada suma 1 al contador, que es la unidad de costo del proyecto.
    problema["consultas"] += 1
    if problema["instancias"][i] <= cubiertas:      # <= en conjuntos es "subconjunto de"
        return 1
    return 0


def todas_las_configuraciones(opciones):
    # Lista con las |C| configuraciones (producto cartesiano de las categorias)
    configs = [[]]
    for k in opciones:
        nuevas = []
        for c in configs:
            for op in range(k):
                nuevas.append(c + [op])
        configs = nuevas
    return [tuple(c) for c in configs]


def precision_real(problema, config):
    # Precision exacta sobre las n instancias. NO suma consultas porque solo
    # se usa para revisar que tan buena fue la respuesta de cada algoritmo.
    cubiertas = armar_prompt(problema, config)
    aciertos = 0
    for exige in problema["instancias"]:
        if exige <= cubiertas:
            aciertos += 1
    return aciertos / problema["n"]


def texto_config(config):
    # para imprimir bonito: rol=3, estrategia=0, ...
    partes = []
    for cat in range(len(config)):
        partes.append(CATEGORIAS[cat] + "=" + str(config[cat]))
    return ", ".join(partes)
