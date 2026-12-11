# algoritmos.py
# Los 3 algoritmos del proyecto + la variante UCB1.
# En todos, el costo se mide en CONSULTAS al modelo (problema["consultas"]).

import math
import random

from instancias import armar_prompt, consultar, todas_las_configuraciones


# ---------------------------------------------------------------
# ALGORITMO 1: Backtracking con poda por cota superior (exacto)
# ---------------------------------------------------------------
# Arbol de 5 niveles, un nivel por categoria. Una hoja es una configuracion
# completa y evaluarla cuesta n consultas.
# Peor caso (no se poda nada): T(|C|, n) = |C| * n

def cota_superior(problema, cubiertas, nivel):
    # CS optimista: supongo que de las categorias que faltan (de "nivel" en
    # adelante) puedo usar TODAS las opciones al mismo tiempo. Ninguna
    # configuracion real de esta rama puede cubrir mas reglas que eso.
    # No gasta consultas, solo mira la tabla de reglas.
    posibles = set(cubiertas)
    for cat in range(nivel, len(problema["opciones"])):
        for reglas_opcion in problema["reglas"][cat]:
            posibles = posibles | reglas_opcion
    CS = 0
    for exige in problema["instancias"]:
        if exige <= posibles:
            CS += 1
    return CS


def explorar(problema, nivel, config, cubiertas, estado, podar):
    estado["nodos"] += 1
    num_categorias = len(problema["opciones"])

    if nivel == num_categorias:
        # HOJA: configuracion completa, se evalua con las n instancias
        aciertos = 0
        for i in range(problema["n"]):
            aciertos += consultar(problema, cubiertas, i)
        estado["hojas"] += 1
        if aciertos > estado["C"]:              # hallamos una solucion mejor
            estado["C"] = aciertos
            estado["mejor"] = tuple(config)
        return

    for op in range(problema["opciones"][nivel]):
        nuevas = cubiertas | problema["reglas"][nivel][op]
        if podar and nivel + 1 < num_categorias:
            CS = cota_superior(problema, nuevas, nivel + 1)
            if CS <= estado["C"]:               # PODA: esta rama ya no mejora C
                estado["podas"] += 1
                continue
        explorar(problema, nivel + 1, config + [op], nuevas, estado, podar)


def backtracking(problema, podar=True):
    # C es la variable de poda: los aciertos de la mejor solucion hallada.
    # Con podar=False recorre todo el arbol (peor caso, fuerza bruta).
    estado = {"C": -1, "mejor": None, "nodos": 0, "hojas": 0, "podas": 0}
    explorar(problema, 0, [], set(), estado, podar)
    return estado


# ---------------------------------------------------------------
# ALGORITMO 2: Divide y venceras por rondas (Successive Halving)
# ---------------------------------------------------------------
# Ronda r: quedan |C|/2^r configuraciones y a cada una se le hacen n0*2^r
# preguntas. Cada ronda cuesta (|C|/2^r)*(n0*2^r) = |C|*n0 y hay log2|C|
# rondas, entonces  T(|C|, n0) = |C| * n0 * log2|C|   (no depende de n)

def successive_halving(problema, n0=2):
    n = problema["n"]
    configs = todas_las_configuraciones(problema["opciones"])
    prompts = []
    for c in configs:
        prompts.append(armar_prompt(problema, c))

    vivos = list(range(len(configs)))       # indices de las que siguen vivas
    ronda = 0
    while len(vivos) > 1:
        preguntas = n0 * 2 ** ronda
        # las mismas instancias para todas, asi la comparacion es justa
        muestra = []
        for p in range(preguntas):
            muestra.append(random.randrange(n))

        puntajes = []
        for j in vivos:
            aciertos = 0
            for i in muestra:
                aciertos += consultar(problema, prompts[j], i)
            # el random es solo para desempatar al azar
            puntajes.append((aciertos, random.random(), j))

        puntajes.sort(reverse=True)                 # mejores primero
        mitad = math.ceil(len(vivos) / 2)           # se descarta la mitad peor
        vivos = []
        for k in range(mitad):
            vivos.append(puntajes[k][2])
        ronda += 1

    return configs[vivos[0]], ronda


def consultas_teoricas_sh(total, n0):
    # formula del enunciado: |C| * n0 * log2|C|
    return total * n0 * math.log2(total)


# ---------------------------------------------------------------
# ALGORITMO 3: Busqueda local por descenso de coordenadas
# ---------------------------------------------------------------
# Se dejan fijas 4 categorias y se prueban todas las opciones de la otra.
# Una pasada = k1+k2+...+k5 evaluaciones de n0 consultas cada una.
# T(n0) = I * (suma de k_i) * n0 = O(I * kmax * n0)

def coordinate_search(problema, n0=30, max_pasadas=20, inicio=None):
    opciones = problema["opciones"]
    if inicio is None:
        config = []
        for k in opciones:
            config.append(random.randrange(k))      # arranque al azar
    else:
        config = list(inicio)

    # muestra fija de n0 instancias para toda la busqueda
    muestra = random.sample(range(problema["n"]), n0)

    pasadas = 0
    hubo_cambio = True
    while hubo_cambio and pasadas < max_pasadas:
        hubo_cambio = False
        pasadas += 1
        for cat in range(len(opciones)):
            # pruebo todas las opciones de esta categoria
            aciertos_por_opcion = []
            for op in range(opciones[cat]):
                prueba = list(config)
                prueba[cat] = op
                cubiertas = armar_prompt(problema, prueba)
                aciertos = 0
                for i in muestra:
                    aciertos += consultar(problema, cubiertas, i)
                aciertos_por_opcion.append(aciertos)

            mejor = max(aciertos_por_opcion)
            if mejor > aciertos_por_opcion[config[cat]]:    # solo si mejora de verdad
                config[cat] = aciertos_por_opcion.index(mejor)
                hubo_cambio = True

    return tuple(config), pasadas


# ---------------------------------------------------------------
# VARIANTE: asignacion adaptativa con bandidos multi-brazo (UCB1)
# ---------------------------------------------------------------
# Cada configuracion es un brazo y cada consulta es una tirada (premio 0 o 1).
# Siempre se tira el brazo con mayor indice:
#     promedio_j + raiz(2 * ln(t) / tiradas_j)        (Auer et al., 2002)
# Gasta exactamente B consultas. En operaciones es O(B * |C|) porque en
# cada tirada hay que revisar todos los brazos.

def ucb1(problema, B):
    n = problema["n"]
    configs = todas_las_configuraciones(problema["opciones"])
    total = len(configs)
    prompts = []
    for c in configs:
        prompts.append(armar_prompt(problema, c))

    tiradas = [0] * total
    aciertos = [0] * total

    # primero una tirada a cada brazo
    for j in range(total):
        i = random.randrange(n)
        aciertos[j] += consultar(problema, prompts[j], i)
        tiradas[j] = 1

    t = total
    while t < B:
        t += 1
        dos_ln_t = 2 * math.log(t)
        elegido = 0
        mayor_indice = -1
        for j in range(total):
            indice = aciertos[j] / tiradas[j] + math.sqrt(dos_ln_t / tiradas[j])
            if indice > mayor_indice:
                mayor_indice = indice
                elegido = j
        i = random.randrange(n)
        aciertos[elegido] += consultar(problema, prompts[elegido], i)
        tiradas[elegido] += 1

    # se recomienda el brazo mas jugado (si empatan, el de mejor promedio)
    ganador = 0
    for j in range(total):
        if (tiradas[j], aciertos[j] / tiradas[j]) > (tiradas[ganador], aciertos[ganador] / tiradas[ganador]):
            ganador = j
    return configs[ganador], tiradas
