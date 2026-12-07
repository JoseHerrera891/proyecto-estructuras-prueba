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

Presione `L` para elegir un escenario JSON (en `scenarios/` hay dos de ejemplo:
`basico.json` y `avanzado.json`).

### Controles

| Acción | Cómo |
|---|---|
| Cargar escenario | `L` |
| Iniciar batalla / pausar | `Espacio` o botón *START BATTLE* |
| Velocidad del reloj | `+` / `-` |
| Elegir destino | clic sobre una posición del mapa |
| Elegir soldados | clic en la lista de la pestaña *Orders* |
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
