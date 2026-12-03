
<div align="center">

# Snake en ensamblador MARIE

**Proyecto final de Organización de Computadores**

Universidad San Francisco de Quito  
CMP 3004 

![MARIE](https://img.shields.io/badge/Assembly-MARIE-228B22)
![Python](https://img.shields.io/badge/Python-3-3776AB)
![USFQ](https://img.shields.io/badge/USFQ-2026-B91C1C)

</div>

---

## Integrantes

- Nicolás Aguirre
- Diego Parra
- Jeanneth Cabascango
- Daniela Urbina

## Descripción del proyecto

Para nuestro proyecto final decidimos implementar el juego Snake utilizando el lenguaje ensamblador MARIE y su simulador MARIE.js.

El juego consiste en mover una serpiente dentro de un tablero de 16 × 16 casillas. Cada vez que la serpiente alcanza el alimento, aumenta su longitud y se suma un punto. La partida termina cuando la serpiente choca contra una pared, contra su propio cuerpo o cuando logra completar todo el tablero.

Uno de los principales retos del proyecto fue representar el cuerpo de la serpiente y actualizar su posición utilizando únicamente las instrucciones y los recursos disponibles en MARIE.

Para esto utilizamos una cola circular, direccionamiento indirecto y subrutinas, además del manejo de las posiciones de memoria correspondientes al display.

## Funcionamiento del juego

| Característica | Descripción |
| :--- | :--- |
| Tablero | 16 × 16 casillas |
| Longitud inicial | 3 segmentos |
| Puntaje inicial | 0 |
| Puntaje máximo | 253 |
| Modalidad | Por turnos |
| Lenguaje | Ensamblador MARIE |
| Simulador | MARIE.js |

### Controles

En cada turno se ingresa un valor numérico que indica la dirección en la que se moverá la serpiente.

| Entrada | Dirección |
| :---: | :--- |
| `1` | Arriba |
| `2` | Abajo |
| `3` | Izquierda |
| `4` | Derecha |

Si se ingresa un valor incorrecto o se intenta realizar un giro de 180°, el programa rechaza la entrada y solicita otra sin mover la serpiente.

### Códigos de salida

| OUTPUT | Significado |
| :---: | :--- |
| `-1` | Entrada inválida o giro no permitido |
| `-2` | Game Over |
| `-3` | Victoria |
| `0` a `253` | Puntaje |

Al finalizar la partida se muestra el código correspondiente, seguido del puntaje final, y se ejecuta la instrucción `HALT`.

## Ejecución del programa

El juego puede ejecutarse de dos maneras.

### MARIE.js en línea

1. Descargar el archivo [Snakev1_corregido.mas](./Snakev1_corregido.mas).
2. Ingresar a [MARIE.js](https://marie.js.org/).
3. Cargar el archivo o copiar el código en el editor.
4. Ensamblar el programa con `Assemble`.
5. Ejecutarlo con `Run`.
6. Ingresar los valores del 1 al 4 para comenzar a jugar.

### MARIE sin conexión

También incluimos una versión del simulador para utilizar de manera local.

1. Descargar [MARIE-Offline.html](./MARIE-Offline.html).
2. Abrir el archivo en un navegador.
3. Cargar el código del juego.
4. Ensamblar y ejecutar el programa.

Para el juego principal se utiliza el modo de entrada clásico, ya que su funcionamiento es por turnos.

## Implementación en MARIE

### Organización de la memoria

Para representar el cuerpo de la serpiente y los elementos del tablero utilizamos las siguientes direcciones de memoria:

| Direcciones | Uso |
| :--- | :--- |
| `0300 – 03FF` | Cola circular |
| `0F00 – 0FFF` | Display |

Cada posición del display corresponde a una casilla del tablero y se calcula mediante:

`Dirección = 0F00h + 16Y + X`

Los colores utilizados son:

| Elemento | Color | Valor hexadecimal |
| :--- | :--- | :---: |
| Fondo | Negro | `0000` |
| Serpiente | Verde | `03E0` |
| Alimento | Rojo | `7C00` |

### Cola circular

Para almacenar el cuerpo de la serpiente utilizamos una cola circular. De esta manera no es necesario desplazar todos los segmentos cada vez que se realiza un movimiento, sino únicamente actualizar la cabeza y la cola.

Cuando la serpiente alcanza el alimento, se conserva la posición de la cola y se agrega una nueva cabeza, aumentando así su longitud.

Esto nos permitió realizar la actualización del cuerpo con una complejidad O(1), independientemente de su longitud.

### Generación del alimento

La posición del alimento se calcula dentro del programa utilizando la siguiente expresión:

`P(nuevo) = (P(anterior) + 17) mod 256`

En caso de que la posición esté ocupada por la serpiente, se continúa buscando hasta encontrar una casilla libre.

Cuando se completan las 256 casillas, el programa termina con una victoria y un puntaje de 253.

## Scripts de apoyo

Durante el desarrollo también utilizamos scripts en Python para verificar el funcionamiento del código en MARIE y visualizar partidas automáticas.

| Script | Descripción |
| :--- | :--- |
| [verificar_snake_visual.py](./Script/verificar_snake_visual.py) | Permite comprobar el funcionamiento del programa y visualizar una partida automática utilizando un ciclo hamiltoniano. |
| [verificar_snake_optimizado.py](./Script/verificar_snake_optimizado.py) | Utiliza un ciclo hamiltoniano y un algoritmo de búsqueda BFS para encontrar recorridos más cortos y seguros durante las pruebas. |

Los scripts utilizan Python 3 y su biblioteca estándar. Para la visualización gráfica se requiere Tkinter.

### Ejecución de los scripts

Desde la carpeta principal del proyecto se pueden ejecutar los siguientes comandos:

```bash
python3 Script/verificar_snake_visual.py
python3 Script/verificar_snake_optimizado.py
```

Para realizar las pruebas sin abrir la interfaz gráfica:

```bash
python3 Script/verificar_snake_optimizado.py --sin-gui
```

Estos scripts se utilizaron únicamente como herramientas de apoyo y verificación. La lógica del juego, incluyendo el movimiento, las colisiones y la generación del alimento, se encuentra implementada en MARIE.

## Resultados

En el informe se documentaron las pruebas realizadas para comprobar el funcionamiento del juego.

| Prueba | Resultado reportado |
| :--- | :---: |
| Validación de entradas | Correcto |
| Movimiento en las cuatro direcciones | Correcto |
| Movimiento sin crecimiento | Correcto |
| Consumo de alimento y crecimiento | Correcto |
| Colisión con paredes | Correcto |
| Colisión con el propio cuerpo | Correcto |
| Rechazo de giros de 180° | Correcto |
| Movimiento hacia la casilla liberada por la cola | Correcto |

Además, la condición de victoria corresponde a una longitud de 256 segmentos y un puntaje de 253, con la salida final `-3, 253`.

Los ejemplos de ejecución y las capturas del juego se encuentran en el informe y en el póster del proyecto.

## Estructura del repositorio

```text
ProyectoFinalSnake/
│
├── DocumentacionExtraMarie/
│   ├── Arquitectura_MARIE_JS_Corregida.pdf
│   └── MARIE_JS_Asincrono_Comparacion.pdf
│
├── Extras/
│   ├── Ponk.mas
│   ├── SNAKE .pdf
│   ├── Snakev1.mas
│   ├── Snakev2.mas
│   ├── victori_2.591.txt
│   └── victori25.515 INPUTS.txt
│
├── IEEE/
│   └── Snake_en_Marie.pdf
│
├── Poster/
│   └── Poster_Snake_USFQ.pdf
│
├── Script/
│   ├── verificar_snake_optimizado.py
│   └── verificar_snake_visual.py
│
├── MARIE-Offline.html
├── Snakev1_corregido.mas
└── README.md
```

El archivo `Snakev1_corregido.mas` corresponde a la versión principal del juego. En la carpeta `Extras` se encuentran otras versiones y archivos complementarios.

## Entregables

| Entregable | Archivo |
| :--- | :--- |
| Programa en MARIE | [Snakev1_corregido.mas](./Snakev1_corregido.mas) |
| Scripts de apoyo | [Scripts en Python](./Script/) |
| Documento escrito | [Short Paper - IEEE](./IEEE/Snake_en_Marie.pdf) |
| Documento en Overleaf | [Proyecto en Overleaf](https://www.overleaf.com/project/6b107a8d00e2f950316eca39) |
| Póster | [Poster Snake USFQ](./Poster/Poster_Snake_USFQ.pdf) |
| Simulador local | [MARIE Offline](./MARIE-Offline.html) |
| Archivos complementarios | [Extras](./Extras/) |

## Documentación adicional de MARIE.js

Como parte de la documentación complementaria, incluimos un análisis de la arquitectura original de MARIE.js y una comparación con una versión extendida del simulador.

En estos documentos se explica el funcionamiento de la CPU, la memoria, los registros, la ALU y el ciclo de instrucción, además de las extensiones relacionadas con la entrada asíncrona, el teclado, el temporizador y el acceso a periféricos mediante MMIO.

- [Arquitectura original de MARIE.js](./DocumentacionExtraMarie/Arquitectura_MARIE_JS_Corregida.pdf)
- [Comparación de MARIE.js original y extendido](./DocumentacionExtraMarie/MARIE_JS_Asincrono_Comparacion.pdf)

Esta documentación es complementaria al juego principal, el cual funciona por turnos.

## Referencias

- MARIE.js Team. JavaScript simulator for the MARIE architecture. [https://marie.js.org/](https://marie.js.org/)
- Null, L. y Lobur, J. The Essentials of Computer Organization and Architecture, 5.ª edición.
- Aguirre, N., Parra, D., Cabascango, J. y Urbina, D. [Snake en ensamblador MARIE](./IEEE/Snake_en_Marie.pdf).

---

<div align="center">

</div>
