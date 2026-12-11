# reparto_presupuesto.py
# ALGORITMO 4: dos formas de repartir el MISMO presupuesto B de consultas
#   - reparto uniforme:   a todas las configuraciones les tocan m = B/|C| consultas
#   - reparto adaptativo: UCB1 (la variante), le da mas consultas a las que van mejor
#
# Se puede correr solo:   python reparto_presupuesto.py

import random

from instancias import (generar_problema, armar_prompt, consultar,
                        todas_las_configuraciones, total_configuraciones,
                        precision_real)
from algoritmos import ucb1


def reparto_uniforme(problema, B):
    # T(|C|, m) = |C| * m  con  m = B // |C|
    n = problema["n"]
    configs = todas_las_configuraciones(problema["opciones"])
    m = B // len(configs)
    if m > n:
        m = n
    muestra = random.sample(range(n), m)        # las mismas m instancias para todas

    ganadora = None
    mejor = -1
    for c in configs:
        cubiertas = armar_prompt(problema, c)
        aciertos = 0
        for i in muestra:
            aciertos += consultar(problema, cubiertas, i)
        # si empatan se queda con una al azar (por eso el random)
        if aciertos > mejor or (aciertos == mejor and random.random() < 0.5):
            mejor = aciertos
            ganadora = c
    return ganadora, m


def comparar_repartos(problema, presupuestos, repeticiones=5):
    # Para cada B corre los dos repartos varias veces y promedia la precision
    # REAL de la configuracion que eligio cada uno.
    filas = []
    for B in presupuestos:
        suma_uniforme = 0
        suma_ucb = 0
        for rep in range(repeticiones):
            random.seed(100 + rep)

            problema["consultas"] = 0
            elegida, m = reparto_uniforme(problema, B)
            gasto_uniforme = problema["consultas"]
            suma_uniforme += precision_real(problema, elegida)

            problema["consultas"] = 0
            elegida, tiradas = ucb1(problema, B)
            gasto_ucb = problema["consultas"]
            suma_ucb += precision_real(problema, elegida)

        fila = {
            "B": B,
            "m": m,
            "consultas_uniforme": gasto_uniforme,
            "consultas_ucb1": gasto_ucb,
            "precision_uniforme": round(suma_uniforme / repeticiones, 4),
            "precision_ucb1": round(suma_ucb / repeticiones, 4),
        }
        filas.append(fila)
        print("B =", B, " uniforme:", fila["precision_uniforme"],
              " adaptativo (UCB1):", fila["precision_ucb1"])
    return filas


if __name__ == "__main__":
    # se usa un espacio mas pequeño (4^5 = 1024) porque UCB1 revisa todos los
    # brazos en cada tirada y con 32768 se demora demasiado
    opciones = [4, 4, 4, 4, 4]
    problema = generar_problema(opciones, semilla=7)
    total = total_configuraciones(opciones)
    presupuestos = [2 * total, 4 * total, 8 * total, 16 * total, 32 * total]
    comparar_repartos(problema, presupuestos)
