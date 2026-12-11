# Proyecto ADA 2026-2: configuración de prompts con presupuesto limitado

Juan David Henao Jiménez

Variante elegida: asignación adaptativa con bandidos multi-brazo (UCB1).

## Qué hay

- `src/instancias.py`: genera el problema sintético (5 categorías de 8 opciones = 32768 configuraciones, 150 instancias) y simula la consulta al modelo.
- `src/algoritmos.py`: backtracking con poda, successive halving, coordinate search y UCB1.
- `src/reparto_presupuesto.py`: reparto uniforme contra reparto adaptativo con el mismo presupuesto B.
- `src/experimentos.py`: mide tiempos con varios tamaños y hace las gráficas.
- `src/main.py`: corre cada algoritmo una vez sobre el caso base.
- `resultados/`: los .csv y las gráficas que deja `experimentos.py`.

## Cómo correrlo

Solo se necesita matplotlib:

    pip install matplotlib

    cd src
    python main.py
    python reparto_presupuesto.py
    python experimentos.py

`experimentos.py` se demora unos 2 o 3 minutos (lo más lento es UCB1).
