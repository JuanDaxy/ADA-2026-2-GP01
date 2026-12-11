# experimentos.py
# Validacion experimental: se mide el tiempo real de cada algoritmo con varios
# tamaños y se compara con su funcion de eficiencia T teorica.
#
#   python experimentos.py        (se demora unos 3 minutos)
#
# Deja los .csv y las graficas en la carpeta resultados/
#
# Nota: T esta en consultas y el tiempo en segundos, entonces para dibujarlas
# juntas se multiplica T por una constante c (segundos por consulta) que se
# saca de los mismos datos: c = suma de tiempos / suma de T.

import csv
import math
import os
import random
import time

import matplotlib.pyplot as plt

from instancias import (TAMANOS, OPCIONES_BASE, generar_problema,
                        total_configuraciones, precision_real)
from algoritmos import (backtracking, successive_halving, coordinate_search,
                        consultas_teoricas_sh)
from reparto_presupuesto import comparar_repartos

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados")
SEMILLA = 7
REPETICIONES = 5


def medir(funcion, problema, *otros):
    # corre el algoritmo varias veces y devuelve el tiempo del medio (mediana)
    tiempos = []
    for rep in range(REPETICIONES):
        problema["consultas"] = 0
        inicio = time.perf_counter()
        resultado = funcion(problema, *otros)
        tiempos.append(time.perf_counter() - inicio)
    tiempos.sort()
    return tiempos[len(tiempos) // 2], resultado


def curva_teorica(tiempos, teoricos):
    c = sum(tiempos) / sum(teoricos)
    curva = []
    for T in teoricos:
        curva.append(c * T)
    return curva


def guardar_csv(nombre, encabezado, filas):
    archivo = open(os.path.join(CARPETA, nombre), "w", newline="")
    escritor = csv.writer(archivo)
    escritor.writerow(encabezado)
    for fila in filas:
        escritor.writerow(fila)
    archivo.close()


# ------------------------------------------------------------------
# Experimento 1: backtracking.  T(|C|, n) = |C| * n en el peor caso
# ------------------------------------------------------------------
def experimento_backtracking():
    print("\n--- Experimento 1: backtracking ---")
    filas = []
    optimos = {}
    tamanos, t_peor, t_poda, teoricos = [], [], [], []

    # (a) crece |C| y n se queda en 150
    for opciones in TAMANOS:
        total = total_configuraciones(opciones)
        problema = generar_problema(opciones, 150, SEMILLA)

        tiempo1, r1 = medir(backtracking, problema, False)      # sin poda = peor caso
        consultas1 = problema["consultas"]
        tiempo2, r2 = medir(backtracking, problema, True)       # con poda
        consultas2 = problema["consultas"]

        T = total * 150
        optimos[total] = r2["C"] / 150
        filas.append([total, 150, T, consultas1, round(tiempo1, 4),
                      consultas2, r2["hojas"], r2["podas"], round(tiempo2, 4), r2["C"]])
        print("|C| =", total, " T =", T, " consultas sin poda =", consultas1,
              " con poda =", consultas2, " hojas evaluadas =", r2["hojas"])
        tamanos.append(total)
        t_peor.append(tiempo1)
        t_poda.append(tiempo2)
        teoricos.append(T)

    guardar_csv("exp1_backtracking_C.csv",
                ["C", "n", "T_teorico", "consultas_sin_poda", "tiempo_sin_poda",
                 "consultas_con_poda", "hojas_con_poda", "podas", "tiempo_con_poda", "C_optimo"],
                filas)

    # (b) crece n y |C| se queda en el caso base (32768)
    total_base = total_configuraciones(OPCIONES_BASE)
    filas_n = []
    enes, t_n, teoricos_n = [], [], []
    for n in [30, 60, 90, 120, 150]:
        problema = generar_problema(OPCIONES_BASE, n, SEMILLA)
        tiempo, r = medir(backtracking, problema, False)
        T = total_base * n
        filas_n.append([total_base, n, T, problema["consultas"], round(tiempo, 4)])
        enes.append(n)
        t_n.append(tiempo)
        teoricos_n.append(T)
    guardar_csv("exp1_backtracking_n.csv",
                ["C", "n", "T_teorico", "consultas_sin_poda", "tiempo_sin_poda"], filas_n)

    plt.figure(figsize=(11, 4.5))
    plt.subplot(1, 2, 1)
    plt.plot(tamanos, t_peor, "o", label="medido sin poda (peor caso)")
    plt.plot(tamanos, curva_teorica(t_peor, teoricos), "-", label="teorica  c * |C| * n")
    plt.plot(tamanos, t_poda, "s--", label="medido con poda")
    plt.xlabel("|C| (configuraciones)")
    plt.ylabel("tiempo (s)")
    plt.title("Backtracking: tiempo vs |C|  (n = 150)")
    plt.legend()
    plt.grid(True)
    plt.subplot(1, 2, 2)
    plt.plot(enes, t_n, "o", label="medido sin poda (peor caso)")
    plt.plot(enes, curva_teorica(t_n, teoricos_n), "-", label="teorica  c * |C| * n")
    plt.xlabel("n (instancias)")
    plt.ylabel("tiempo (s)")
    plt.title("Backtracking: tiempo vs n  (|C| = " + str(total_base) + ")")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(os.path.join(CARPETA, "grafica1_backtracking.png"), dpi=150)
    plt.close()
    return optimos


# ------------------------------------------------------------------
# Experimento 2: Successive Halving.  T(|C|, n0) = |C| * n0 * log2|C|
# ------------------------------------------------------------------
def experimento_successive_halving(optimos):
    print("\n--- Experimento 2: successive halving ---")
    n0 = 2
    filas = []
    tamanos, tiempos, teoricos, medidas = [], [], [], []
    for opciones in TAMANOS:
        total = total_configuraciones(opciones)
        problema = generar_problema(opciones, 150, SEMILLA)
        random.seed(SEMILLA)
        tiempo, r = medir(successive_halving, problema, n0)
        ganadora, rondas = r
        T = consultas_teoricas_sh(total, n0)
        precision = precision_real(problema, ganadora)
        filas.append([total, n0, rondas, round(T, 1), problema["consultas"],
                      round(tiempo, 4), round(precision, 4), round(optimos[total], 4)])
        print("|C| =", total, " formula =", round(T, 1), " consultas medidas =",
              problema["consultas"], " precision =", round(precision, 3),
              " optimo =", round(optimos[total], 3))
        tamanos.append(total)
        tiempos.append(tiempo)
        teoricos.append(T)
        medidas.append(problema["consultas"])

    guardar_csv("exp2_successive_halving.csv",
                ["C", "n0", "rondas", "T_teorico", "consultas_medidas", "tiempo",
                 "precision_ganadora", "precision_optima"], filas)

    plt.figure(figsize=(11, 4.5))
    plt.subplot(1, 2, 1)
    plt.plot(tamanos, tiempos, "o", label="tiempo medido")
    plt.plot(tamanos, curva_teorica(tiempos, teoricos), "-", label="teorica  c * |C| * n0 * log2|C|")
    plt.xlabel("|C| (configuraciones)")
    plt.ylabel("tiempo (s)")
    plt.title("Successive Halving: tiempo vs |C|  (n0 = 2)")
    plt.legend()
    plt.grid(True)
    plt.subplot(1, 2, 2)
    plt.plot(tamanos, medidas, "o", label="consultas medidas")
    plt.plot(tamanos, teoricos, "-", label="formula  |C| * n0 * log2|C|")
    plt.xlabel("|C| (configuraciones)")
    plt.ylabel("consultas")
    plt.title("Successive Halving: consultas vs |C|")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(os.path.join(CARPETA, "grafica2_successive_halving.png"), dpi=150)
    plt.close()


# ------------------------------------------------------------------
# Experimento 3: Coordinate Search.  T(n0) = I * (suma k_i) * n0
# ------------------------------------------------------------------
def experimento_coordinate_search(optimos):
    print("\n--- Experimento 3: coordinate search ---")
    problema = generar_problema(OPCIONES_BASE, 150, SEMILLA)
    suma_k = sum(OPCIONES_BASE)             # 8+8+8+8+8 = 40
    optimo = optimos[total_configuraciones(OPCIONES_BASE)]
    arranques = 30
    filas = []
    muestras, tiempos, teoricos, llegan, medias = [], [], [], [], []

    for n0 in [10, 20, 40, 60, 100, 150]:
        random.seed(SEMILLA)
        problema["consultas"] = 0
        pasadas_total = 0
        suma_precision = 0
        cuantos_optimo = 0
        inicio = time.perf_counter()
        finales = []
        for a in range(arranques):
            config, pasadas = coordinate_search(problema, n0)
            pasadas_total += pasadas
            finales.append(config)
        tiempo = time.perf_counter() - inicio

        for config in finales:
            p = precision_real(problema, config)
            suma_precision += p
            if p == optimo:
                cuantos_optimo += 1

        T = pasadas_total * suma_k * n0     # I * suma(k_i) * n0 sumando los 30 arranques
        filas.append([n0, arranques, pasadas_total, T, problema["consultas"], round(tiempo, 4),
                      round(suma_precision / arranques, 4), round(100 * cuantos_optimo / arranques, 1)])
        print("n0 =", n0, " pasadas =", pasadas_total, " T =", T, " consultas medidas =",
              problema["consultas"], " precision media =", round(suma_precision / arranques, 3),
              " llegan al optimo =", cuantos_optimo, "de", arranques)
        muestras.append(n0)
        tiempos.append(tiempo)
        teoricos.append(T)
        llegan.append(100 * cuantos_optimo / arranques)
        medias.append(suma_precision / arranques)

    guardar_csv("exp3_coordinate_search.csv",
                ["n0", "arranques", "pasadas_total", "T_teorico", "consultas_medidas",
                 "tiempo", "precision_media", "porcentaje_optimo"], filas)

    plt.figure(figsize=(11, 4.5))
    plt.subplot(1, 2, 1)
    plt.plot(muestras, tiempos, "o", label="tiempo medido (30 arranques)")
    plt.plot(muestras, curva_teorica(tiempos, teoricos), "-", label="teorica  c * I * suma(k) * n0")
    plt.xlabel("n0 (tamaño de la muestra)")
    plt.ylabel("tiempo (s)")
    plt.title("Coordinate Search: tiempo vs n0")
    plt.legend()
    plt.grid(True)
    plt.subplot(1, 2, 2)
    plt.plot(muestras, medias, "o-", label="precision real media")
    plt.plot(muestras, [optimo] * len(muestras), "--", label="optimo (backtracking)")
    plt.xlabel("n0 (tamaño de la muestra)")
    plt.ylabel("precision")
    plt.title("Coordinate Search: calidad vs n0")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(os.path.join(CARPETA, "grafica3_coordinate_search.png"), dpi=150)
    plt.close()


# ------------------------------------------------------------------
# Experimento 4: reparto uniforme vs adaptativo (UCB1) con el mismo B
# ------------------------------------------------------------------
def experimento_reparto():
    print("\n--- Experimento 4: reparto del presupuesto ---")
    opciones = [4, 4, 4, 4, 4]              # 1024, UCB1 con 32768 es demasiado lento
    total = total_configuraciones(opciones)
    problema = generar_problema(opciones, 150, SEMILLA)
    optimo = backtracking(problema)["C"] / 150

    presupuestos = [2 * total, 4 * total, 8 * total, 16 * total, 32 * total, 64 * total]
    resultados = comparar_repartos(problema, presupuestos, 10)

    filas = []
    for r in resultados:
        filas.append([r["B"], r["m"], r["consultas_uniforme"], r["consultas_ucb1"],
                      r["precision_uniforme"], r["precision_ucb1"], round(optimo, 4)])
    guardar_csv("exp4_reparto.csv",
                ["B", "m", "consultas_uniforme", "consultas_ucb1",
                 "precision_uniforme", "precision_ucb1", "precision_optima"], filas)

    veces = [r["B"] // total for r in resultados]
    plt.figure(figsize=(7, 4.5))
    plt.plot(veces, [r["precision_uniforme"] for r in resultados], "o-", label="reparto uniforme")
    plt.plot(veces, [r["precision_ucb1"] for r in resultados], "s-", label="reparto adaptativo (UCB1)")
    plt.plot(veces, [optimo] * len(veces), "--", label="optimo")
    plt.xscale("log", base=2)
    plt.xticks(veces, [str(v) for v in veces])
    plt.xlabel("presupuesto B (en multiplos de |C| = 1024)")
    plt.ylabel("precision real de la configuracion elegida")
    plt.title("Mismo presupuesto B: uniforme vs adaptativo")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(os.path.join(CARPETA, "grafica4_reparto.png"), dpi=150)
    plt.close()


# ------------------------------------------------------------------
# Experimento 5: que tanto poda el backtracking en problemas distintos
# ------------------------------------------------------------------
def experimento_poda():
    print("\n--- Experimento 5: cuando sirve y cuando falla la poda ---")
    opciones = [6, 6, 6, 6, 6]
    total = total_configuraciones(opciones)
    filas = []
    porcentajes = []
    for semilla in range(1, 21):
        problema = generar_problema(opciones, 150, semilla)
        r = backtracking(problema)
        porcentaje = 100 * r["hojas"] / total
        filas.append([semilla, total, r["hojas"], round(porcentaje, 1), r["podas"], problema["consultas"]])
        porcentajes.append(porcentaje)
    guardar_csv("exp5_poda.csv",
                ["semilla", "C", "hojas_evaluadas", "porcentaje_hojas", "podas", "consultas"], filas)

    porcentajes.sort()
    print("hojas evaluadas: minimo", round(porcentajes[0], 1), "%  maximo", round(porcentajes[-1], 1), "%")
    plt.figure(figsize=(7, 4.5))
    plt.bar(range(1, 21), porcentajes)
    plt.xticks(range(1, 21))
    plt.plot([0.5, 20.5], [100, 100], "r--", label="peor caso (no se poda nada)")
    plt.xlabel("20 problemas distintos (ordenados de mejor a peor)")
    plt.ylabel("% de hojas evaluadas")
    plt.title("Backtracking con poda, |C| = 7776")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(os.path.join(CARPETA, "grafica5_poda.png"), dpi=150)
    plt.close()


if __name__ == "__main__":
    if not os.path.exists(CARPETA):
        os.makedirs(CARPETA)
    optimos = experimento_backtracking()
    experimento_successive_halving(optimos)
    experimento_coordinate_search(optimos)
    experimento_poda()
    experimento_reparto()
    print("\nListo, resultados en la carpeta resultados/")
