# main.py
# Corre una vez cada algoritmo sobre el caso base (|C| = 32768, n = 150)
# y muestra cuantas consultas gasto y que tan buena es la configuracion que eligio.
#
#   python main.py

import random

from instancias import (OPCIONES_BASE, N_BASE, generar_problema,
                        total_configuraciones, precision_real, texto_config)
from algoritmos import (backtracking, successive_halving, coordinate_search,
                        consultas_teoricas_sh)
from reparto_presupuesto import reparto_uniforme

problema = generar_problema(OPCIONES_BASE, N_BASE, semilla=7)
total = total_configuraciones(OPCIONES_BASE)
n = N_BASE
random.seed(7)

print("Configuraciones |C| =", total, "  instancias n =", n)
print("Evaluar todo costaria |C| * n =", total * n, "consultas")
print()

# 1. backtracking (exacto)
problema["consultas"] = 0
r = backtracking(problema)
optimo = r["C"] / n
print("1. Backtracking con poda")
print("   mejor configuracion:", texto_config(r["mejor"]))
print("   precision:", round(optimo, 3), "  consultas:", problema["consultas"],
      "  hojas evaluadas:", r["hojas"], "de", total, "  podas:", r["podas"])

# 2. successive halving
problema["consultas"] = 0
ganadora, rondas = successive_halving(problema, 2)
print("2. Successive Halving (n0 = 2)")
print("   configuracion:", texto_config(ganadora))
print("   precision:", round(precision_real(problema, ganadora), 3),
      "  consultas:", problema["consultas"], "  rondas:", rondas,
      "  formula:", round(consultas_teoricas_sh(total, 2)))

# 3. coordinate search
problema["consultas"] = 0
config, pasadas = coordinate_search(problema, 30)
print("3. Coordinate Search (n0 = 30)")
print("   configuracion:", texto_config(config))
print("   precision:", round(precision_real(problema, config), 3),
      "  consultas:", problema["consultas"], "  pasadas:", pasadas)

# 4. reparto uniforme con el mismo presupuesto que gasto successive halving
B = round(consultas_teoricas_sh(total, 2))      # 32768 * 2 * 15 = 983040
problema["consultas"] = 0
elegida, m = reparto_uniforme(problema, B)
print("4. Reparto uniforme con B =", B, " (m =", m, "consultas por configuracion)")
print("   configuracion:", texto_config(elegida))
print("   precision:", round(precision_real(problema, elegida), 3),
      "  consultas:", problema["consultas"])
print()
print("La comparacion uniforme vs adaptativo (UCB1) esta en reparto_presupuesto.py")
print("y las graficas se generan con experimentos.py")
