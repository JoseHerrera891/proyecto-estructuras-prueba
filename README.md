# La derrota del dictador General P. Tardo

Simulación de defensa de un corredor estratégico sobre dos grafos propios:
el grafo elevado G_E (caminos, puentes y posiciones de los soldados) y el
laberinto G_M (por donde avanza el convoy enemigo).

## Requisitos

- Python 3.10 o superior
- Pygame 2.6 o superior

## Instalación

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Ejecución

```bash
python main.py
```

Presione `L` para elegir un escenario JSON. En `scenarios/` hay tres de ejemplo:

| Escenario | Dificultad |
|---|---|
| `basico.json` | fácil: casi cualquier defensa gana |
| `avanzado.json` | media: más máquinas y más posiciones |
| `dificil.json` | difícil: presupuesto de 600, convoy rápido, puentes que caen con una sola moto y torres lejos de la base; el convoy esquiva la torre central y hay que defender el cuello de botella correcto |

Los tres usan las tablas de soldados y máquinas del enunciado; solo cambian el mapa,
el presupuesto, la cantidad de máquinas y los parámetros.

### Controles

| Acción | Cómo |
|---|---|
| Cargar escenario | `L` |
| Planificación paso a paso | `←` / `→`, `Espacio` (auto), `Fin` (saltar), `Enter` (continuar) |
| Comprar soldados | clic en la base del mapa, o botones de la pestaña *Orders* |
| Elegir soldados | clic en la ventana de la posición, o en la lista de *Orders* |
| Enviar soldados | clic en el destino y elegir a pie, moto o helicóptero en su ventana |
| Ver detalles | clic en un camino, puente, corredor o en el convoy; `Esc` cierra |
| Iniciar batalla / pausar | `Espacio` o botón *START BATTLE* |
| Velocidad del reloj | `+` / `-` |
| Mostrar MST, radios, peligro, alcances, nombres | `M`, `R`, `D`, `G`, `N` |

## Pruebas

Los algoritmos y la lógica se prueban sin abrir Pygame:

```bash
python -m unittest discover -s tests -t .
```

## Estructura

```
corredor/
  structures/   grafo con listas de adyacencia, min-heap, union-find
  domain/       posiciones, conexiones, torres, unidades, presupuesto
  scenario/     esquema JSON, carga y validación
  algorithms/   BFS, Kruskal, selección de torres, Dijkstra, peligro, navegación
  logistics/    compras, traslados terrestres, puentes, helicópteros
  sim/          reloj lógico, combate y condiciones de fin
  ui/           interfaz Pygame (único paquete que importa pygame)
scenarios/      escenarios de ejemplo
tests/          pruebas unitarias
```
