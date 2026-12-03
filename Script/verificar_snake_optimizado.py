#!/usr/bin/env python3
"""Script de apoyo para Snake en MARIE.js.

Uso: python verificar_snake_optimizado.py [Snakev1_corregido.mas] [--sin-gui] [--guardar-inputs archivo.txt]
Solo usa la biblioteca estandar de Python 3; la ventana requiere tkinter.
No modifica el .mas. La ruta de prueba no forma parte del juego.
Interpreta un subconjunto de MARIE para comprobar el programa real,
no implementa el juego ni sustituye la ejecucion en MARIE.js.
"""
import argparse
from collections import deque
from pathlib import Path

# Codigos de operacion de las instrucciones utilizadas por Snake.
OP = {'JNS': 0, 'LOAD': 1, 'STORE': 2, 'ADD': 3, 'SUBT': 4,
      'INPUT': 5, 'OUTPUT': 6, 'HALT': 7, 'SKIPCOND': 8,
      'JUMP': 9, 'CLEAR': 10, 'ADDI': 11, 'JUMPI': 12,
      'LOADI': 13, 'STOREI': 14}
CON_OPERANDO = set(OP) - {'INPUT', 'OUTPUT', 'HALT', 'CLEAR'}


def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)


def ensamblar(ruta):
    """Dos pasadas: ubicar etiquetas y convertir instrucciones a palabras."""
    etiquetas, filas = {}, []
    direccion = 0
    inicio = None
    ocupadas = set()
    for num, linea in enumerate(ruta.read_text(encoding='utf-8-sig').splitlines(), 1):
        linea = linea.split('/', 1)[0].strip()
        if not linea:
            continue
        if ',' in linea:
            etiqueta, linea = linea.split(',', 1)
            etiqueta = etiqueta.strip().upper()
            comprobar(etiqueta not in etiquetas, f'Etiqueta duplicada: {etiqueta}')
            etiquetas[etiqueta] = direccion
        partes = linea.split()
        instruccion = partes[0].upper()
        if instruccion == 'ORG':
            direccion = int(partes[1], 16)
            continue
        comprobar(0 <= direccion < 4096 and direccion not in ocupadas,
                  f'Direccion invalida o repetida, linea {num}')
        if inicio is None:
            inicio = direccion
        filas.append((direccion, instruccion, partes[1:], num))
        ocupadas.add(direccion)
        direccion += 1
    memoria = [0] * 4096
    for direccion, instruccion, args, num in filas:
        if instruccion in ('DEC', 'HEX'):
            comprobar(len(args) == 1, f'Dato invalido, linea {num}')
            valor = int(args[0], 10 if instruccion == 'DEC' else 16)
            comprobar(-32768 <= valor <= 65535, f'Dato fuera de rango, linea {num}')
        else:
            comprobar(instruccion in OP, f'Instruccion desconocida, linea {num}')
            valor = OP[instruccion] << 12
            comprobar(len(args) == int(instruccion in CON_OPERANDO),
                      f'Numero de operandos incorrecto, linea {num}')
            if args:
                arg = args[0].upper()
                operando = etiquetas[arg] if arg in etiquetas else int(arg, 16)
                comprobar(0 <= operando < 4096, f'Operando invalido, linea {num}')
                if instruccion == 'SKIPCOND':
                    comprobar(operando in (0, 0x400, 0x800), 'Skipcond no soportado')
                valor |= operando
        memoria[direccion] = valor & 0xFFFF
    comprobar(inicio is not None, 'Archivo vacio')
    return memoria, etiquetas, inicio, ocupadas


class Marie:
    """Memoria de 4K palabras, AC de 16 bits y ejecucion hasta INPUT/HALT."""
    def __init__(self, programa):
        memoria, self.etiquetas, self.pc, _ = programa
        self.mem = memoria.copy()
        self.ac = 0
        self.salidas = []
        self.halt = False
        self.ejecutar()

    @staticmethod
    def signo(n):
        return n if n < 32768 else n - 65536

    def dato(self, nombre):
        return self.signo(self.mem[self.etiquetas[nombre.upper()]])

    def ejecutar(self, entrada=None):
        # Un limite evita que un error del ensamblador cuelgue las pruebas.
        comprobar(not self.halt, 'El programa ya termino')
        for _ in range(100000):
            palabra = self.mem[self.pc]
            op, dir = palabra >> 12, palabra & 0xFFF
            if op == 5 and entrada is None:
                return  # INPUT espera al siguiente turno.
            self.pc = (self.pc + 1) & 0xFFF
            if op == 0:  # JnS: guardar retorno y saltar a subrutina.
                self.mem[dir] = self.pc
                self.pc = (dir + 1) & 0xFFF
            elif op == 1: self.ac = self.mem[dir]
            elif op == 2: self.mem[dir] = self.ac
            elif op == 3: self.ac = (self.ac + self.mem[dir]) & 0xFFFF
            elif op == 4: self.ac = (self.ac - self.mem[dir]) & 0xFFFF
            elif op == 5:
                self.ac = entrada & 0xFFFF
                entrada = None
            elif op == 6: self.salidas.append(self.signo(self.ac))
            elif op == 7:
                self.halt = True
                return
            elif op == 8:
                a = self.signo(self.ac)
                if (dir == 0 and a < 0) or (dir == 0x400 and a == 0) or (dir == 0x800 and a > 0):
                    self.pc = (self.pc + 1) & 0xFFF
            elif op == 9: self.pc = dir
            elif op == 10: self.ac = 0
            elif op == 11: self.ac = (self.ac + self.mem[self.mem[dir] & 0xFFF]) & 0xFFFF
            elif op == 12: self.pc = self.mem[dir] & 0xFFF
            elif op == 13: self.ac = self.mem[self.mem[dir] & 0xFFF]
            elif op == 14: self.mem[self.mem[dir] & 0xFFF] = self.ac
            else: raise ValueError(f'Opcode no soportado: {op}')
        raise RuntimeError('Limite de instrucciones: posible bucle infinito')

    def tablero(self):
        return self.mem[0xF00:0x1000]

    def cabeza(self):
        return self.dato('CabezaX'), self.dato('CabezaY')

    def verificar_tablero(self):
        """Comprobar que display, longitud, puntaje y cola son coherentes."""
        longitud = self.dato('Longitud')
        verdes = {0xF00 + i for i, c in enumerate(self.tablero()) if c == 0x03E0}
        rojos = {0xF00 + i for i, c in enumerate(self.tablero()) if c == 0x7C00}
        comprobar(len(verdes) == longitud == self.dato('Puntaje') + 3, 'Longitud/puntaje incoherentes')
        cola = self.dato('PtrCola')
        segmentos = [self.mem[0x300 + (cola - 0x300 + i) % 256] for i in range(longitud)]
        comprobar(set(segmentos) == verdes and len(set(segmentos)) == longitud, 'Cola circular incoherente')
        comprobar(self.mem[self.dato('PtrCabeza')] == segmentos[-1] == self.dato('Cabeza'), 'Cabeza incoherente')
        x, y = self.cabeza()
        comprobar(self.dato('Cabeza') == 0xF00 + 16*y + x, 'Coordenadas incorrectas')
        comprobar(rojos == ({self.dato('Comida')} if longitud < 256 else set()), 'Alimento incorrecto')
        comprobar(all(c in (0, 0x03E0, 0x7C00) for c in self.tablero()), 'Color desconocido')


def pruebas(programa):
    def nuevo():
        return Marie(programa)

    def ok(nombre):
        print('[OK]', nombre)

    m = nuevo()
    comprobar(m.salidas == [0] and m.cabeza() == (7, 7) and m.dato('Direccion') == 4, 'Inicio incorrecto')
    comprobar(m.tablero()[117:121] == [0x03E0]*3 + [0x7C00], 'Display inicial incorrecto')
    m.verificar_tablero()
    ok('Inicializacion, colores y puntaje cero')

    for entrada, destino in [(1, (7, 6)), (2, (7, 8)), (4, (8, 7))]:
        m = nuevo(); m.ejecutar(entrada)
        comprobar(m.cabeza() == destino, f'Direccion {entrada} incorrecta')
        m.verificar_tablero()
    m = nuevo(); m.ejecutar(1); m.ejecutar(3)
    comprobar(m.cabeza() == (6, 6) and m.dato('Longitud') == 3, 'Izquierda o longitud incorrecta')
    ok('Cuatro direcciones y movimiento sin crecimiento')

    m = nuevo()
    original = m.tablero(), m.cabeza(), m.dato('Puntaje'), m.dato('Direccion'), m.dato('PtrCola'), m.dato('PtrCabeza')
    for entrada in (0, -1, 5, 32767, -32768, 3):
        m.ejecutar(entrada)
        comprobar(m.salidas[-1] == -1 and not m.halt, 'Entrada invalida no rechazada')
        comprobar(original == (m.tablero(), m.cabeza(), m.dato('Puntaje'), m.dato('Direccion'), m.dato('PtrCola'), m.dato('PtrCabeza')), 'Entrada invalida movio serpiente')
    for secuencia, opuesta in [([1], 2), ([2], 1), ([1, 3], 4)]:
        m = nuevo()
        for entrada in secuencia: m.ejecutar(entrada)
        anterior = m.cabeza(), m.tablero()
        m.ejecutar(opuesta)
        comprobar(m.salidas[-1] == -1 and (m.cabeza(), m.tablero()) == anterior, 'Giro prohibido aceptado')
    ok('Entradas invalidas y giros de 180 grados en las cuatro direcciones')

    m = nuevo(); cola = m.dato('PtrCola'); m.ejecutar(4)
    comprobar(m.salidas == [0, 1] and m.dato('Longitud') == 4 and m.dato('PtrCola') == cola, 'Crecimiento incorrecto')
    m.verificar_tablero()
    ok('Comer, crecer, aumentar puntaje y colocar alimento libre')

    for entradas in ([1]*8, [2]*9, [1]+[3]*8, [4]*9):
        m = nuevo()
        for entrada in entradas: m.ejecutar(entrada)
        comprobar(m.halt and m.salidas[-2:] == [-2, m.dato('Puntaje')], 'Colision de pared incorrecta')
    ok('Game over por las cuatro paredes')

    m = nuevo()
    for entrada in (4, 2, 4, 1, 3): m.ejecutar(entrada)
    comprobar(m.halt and m.salidas[-2:] == [-2, 2], 'Colision con cuerpo incorrecta')
    ok('Game over por colision con el cuerpo')

    m = nuevo()
    for entrada in (4, 2, 3): m.ejecutar(entrada)
    cola = m.mem[m.dato('PtrCola')]
    m.ejecutar(1)
    comprobar(not m.halt and m.dato('Cabeza') == cola and m.dato('Puntaje') == 1, 'Entrada a cola liberada incorrecta')
    m.verificar_tablero()
    ok('Entrada permitida en celda liberada por la cola')

    # La prueba y la ventana comparten exactamente el mismo recorrido.
    partida = PartidaVictoria(programa)
    while not partida.m.halt:
        partida.paso()
    ok(f'Victoria: 256 casillas, 253 puntos, {partida.pasos} movimientos; {partida.atajos} atajos')
    return partida


class PartidaVictoria:
    """Bot de pruebas: lee memoria y elige INPUTS, sin escribir en el juego.

    BFS busca la ruta mas corta dentro de un intervalo seguro de un ciclo
    hamiltoniano. El ciclo es una red de seguridad, no una ruta obligatoria.
    El orden circular de los segmentos se conserva incluso con atajos:
    nunca se rebasa la cola ni se salta hacia el interior del cuerpo.
    """
    def __init__(self, programa):
        self.m = Marie(programa)
        self.m.verificar_tablero()
        # Ciclo orientado para aprovechar la secuencia de alimentos (+17).
        # Reflejar horizontalmente el recorrido mantiene la cabeza inicial
        # orientada hacia la derecha, y reduce las vueltas innecesarias.
        ciclo = [(0, 0)]
        for y in range(16):
            ciclo.extend((x, y) for x in (range(1, 16) if y % 2 == 0 else range(15, 0, -1)))
        ciclo.extend((0, y) for y in range(15, 0, -1))
        self.ciclo = [16*y + 15-x for x, y in ciclo]
        self.indice = {celda: i for i, celda in enumerate(self.ciclo)}
        # Tabla de vecinos validos y su INPUT: evita cruzar los bordes.
        self.vecinos = [[(a+d, k) for d,k,ok in
            [(-16,1,a>=16),(16,2,a<240),(-1,3,a%16>0),(1,4,a%16<15)] if ok]
            for a in range(256)]
        comprobar(len(self.indice) == 256 and all(
            any(b == self.ciclo[(i+1)%256] for b, _ in self.vecinos[a])
            for i,a in enumerate(self.ciclo)), 'Ciclo de seguridad invalido')
        self.pasos = 0
        self.ultima_entrada = None
        self.entradas = []
        self.estrategia = 'Preparado'
        self.atajos = 0
        self.verificar_orden()

    def verificar_orden(self):
        # Leer el orden de los segmentos desde la cola circular de MARIE.
        n = self.m.dato('Longitud')
        ptr = self.m.dato('PtrCola')
        cuerpo = [self.m.mem[0x300+(ptr-0x300+i)%256]-0xF00 for i in range(n)]
        indices = [self.indice[a] for a in cuerpo]
        # En el orden cola -> cabeza, la suma de avances debe ser < 256.
        comprobar(sum((b-a)%256 for a,b in zip(indices,indices[1:])) < 256,
                  'Se perdio el orden circular seguro')

    def elegir(self):
        m = self.m
        # Direcciones reales del display, leidas en cada turno.
        h = m.dato('Cabeza') - 0xF00
        f = m.dato('Comida') - 0xF00
        t = m.mem[m.dato('PtrCola')] - 0xF00
        n = m.dato('Longitud')
        hi = self.indice[h]
        def avance(a):
            return (self.indice[a]-hi)%256
        td, fd = avance(t), avance(f)
        # Por defecto, avanzar una celda en el ciclo siempre mantiene el orden.
        destino = self.ciclo[(hi+1)%256]
        entrada = next(k for a,k in self.vecinos[h] if a == destino)
        self.estrategia = 'Ruta de seguridad'
        # BFS: ruta de menos movimientos hacia la comida, sin rebasar
        # la cola ni retroceder en el orden del ciclo. El limite de longitud
        # es un ajuste empirico para esta secuencia de comida concreta.
        if n <= 153 and fd < td:
            cola = deque([(h, None)])
            vistos = {h}
            while cola:
                a, primero = cola.popleft()
                if a == f:
                    destino, entrada = primero
                    self.estrategia = 'Ruta directa segura (BFS)'
                    break
                for b,k in self.vecinos[a]:
                    if b not in vistos and avance(a) < avance(b) <= fd:
                        vistos.add(b)
                        cola.append((b, (b,k) if primero is None else primero))
        elif n <= 215 and fd >= td:
            # La comida esta entre segmentos del cuerpo en el orden del ciclo.
            # Adelantarse por el espacio libre ayuda a liberar ese tramo.
            destino, entrada = max(((a,k) for a,k in self.vecinos[h]
                if 0 < avance(a) <= td), key=lambda par: avance(par[0]))
            self.estrategia = 'Atajo para liberar espacio'
        # Al entrar en la cola, esta se libera porque no contiene comida.
        # Las otras celdas permitidas deben estar vacias o contener alimento.
        comprobar(0 < avance(destino) <= td, 'Atajo fuera del intervalo seguro')
        comprobar(m.mem[0xF00+destino] != 0x03E0 or destino == t,
                  'Atajo hacia cuerpo ocupado')
        comprobar(entrada != {1:2,2:1,3:4,4:3}[m.dato('Direccion')], 'Giro prohibido')
        if avance(destino) > 1:
            self.atajos += 1
        return destino, entrada

    def paso(self):
        """Cada movimiento se ejecuta en MARIE, no en una copia de Snake."""
        comprobar(not self.m.halt, 'La partida ya termino')
        comprobar(self.pasos < 256*253, 'No se alcanzo victoria dentro del limite')
        destino, entrada = self.elegir()
        salidas = len(self.m.salidas)
        self.m.ejecutar(entrada)
        self.pasos += 1
        self.ultima_entrada = entrada
        self.entradas.append(entrada)
        comprobar(self.m.dato('Cabeza') == 0xF00+destino, 'Movimiento incorrecto')
        comprobar(-1 not in self.m.salidas[salidas:], 'Entrada rechazada')
        self.m.verificar_tablero()
        self.verificar_orden()
        if self.m.halt:
            comprobar(self.m.salidas[-2:] == [-3, 253] and self.m.dato('Estado') == -3,
                      'No se alcanzo victoria')
            comprobar(self.m.tablero() == [0x03E0]*256, 'Tablero no completo')


def ruta_predeterminada():
    """Permite guardar el script junto al .mas o dentro de Script/ o scripts/."""
    carpeta = Path(__file__).resolve().parent
    candidatos = [carpeta / 'Snakev1_corregido.mas',
                  carpeta.parent / 'Snakev1_corregido.mas',
                  Path.cwd() / 'Snakev1_corregido.mas']
    return next((p for p in candidatos if p.is_file()), candidatos[0])


class VentanaVictoria:
    """Visualizador de la memoria F00-FFF, no una segunda implementacion de Snake."""
    def __init__(self, root, programa, nombre):
        import tkinter as tk
        from tkinter import ttk
        from time import perf_counter
        self.root, self.programa = root, programa
        self.reloj = perf_counter
        self.partida = PartidaVictoria(programa)
        self.activa = False
        self.error = None
        self.pendiente = None
        self.credito = 0.0
        self.ultimo_tiempo = self.reloj()
        root.title('Snake MARIE | Victoria optimizada')
        root.configure(bg='#12161c')
        root.resizable(False, False)
        estilo = ttk.Style(root)
        estilo.theme_use('clam')
        estilo.configure('Snake.Horizontal.TProgressbar', background='#36b96d', troughcolor='#303843', bordercolor='#303843', lightcolor='#36b96d', darkcolor='#36b96d')
        marco = tk.Frame(root, bg='#12161c', padx=22, pady=18)
        marco.pack(fill='both', expand=True)
        def texto(parent, valor, tam=11, color='#d8e0e8', bold=False):
            return tk.Label(parent, text=valor, bg='#12161c', fg=color,
                            font=('Segoe UI', tam, 'bold' if bold else 'normal'), anchor='w')
        texto(marco, 'SNAKE / MARIE', 22, '#f0f5fa', True).pack(anchor='w')
        texto(marco, 'BFS + ciclo seguro  |  ' + nombre, 10, '#a9b6c3').pack(anchor='w', pady=(0, 14))
        centro = tk.Frame(marco, bg='#12161c')
        centro.pack(fill='x')
        self.lado = 28
        self.canvas = tk.Canvas(centro, width=16*self.lado, height=16*self.lado,
                                bg='#0b0e12', highlightthickness=0)
        self.canvas.pack(side='left')
        # Crear las 256 celdas una sola vez. Sus colores se leen del display real.
        self.celdas = []
        for i in range(256):
            x, y = i % 16 * self.lado, i // 16 * self.lado
            self.celdas.append(self.canvas.create_rectangle(x+1, y+1, x+self.lado-1, y+self.lado-1,
                                fill='#000000', outline='#29303a', width=1))
        self.anterior = [None]*256
        self.cabeza_anterior = None
        panel = tk.Frame(centro, bg='#12161c', padx=20, width=240)
        panel.pack(side='left', fill='y')
        self.estado = texto(panel, 'LISTO', 17, '#a9b6c3', True)
        self.estado.pack(anchor='w', pady=(0, 14))
        self.valores = {}
        for clave, etiqueta in [('puntaje','PUNTAJE'), ('longitud','LONGITUD'),
                               ('pasos','INPUTS EJECUTADOS'), ('entrada','ULTIMO INPUT'),
                               ('output','ULTIMO OUTPUT')]:
            texto(panel, etiqueta, 9, '#a9b6c3').pack(anchor='w')
            self.valores[clave] = texto(panel, '-', 17, '#f0f5fa', True)
            self.valores[clave].pack(anchor='w', pady=(0, 10))
        self.progreso = ttk.Progressbar(panel, maximum=256, length=188,
                                        style='Snake.Horizontal.TProgressbar')
        self.progreso.pack(anchor='w', pady=(3, 2))
        self.ocupacion = texto(panel, '', 10, '#a9b6c3')
        self.ocupacion.pack(anchor='w')
        texto(panel, 'Verde: serpiente  |  Rojo: alimento', 9).pack(anchor='w', pady=(12, 0))
        texto(panel, 'Borde claro: cabeza (guia visual)', 9).pack(anchor='w')
        controles = tk.Frame(marco, bg='#12161c')
        controles.pack(fill='x', pady=(16, 8))
        self.boton = ttk.Button(controles, text='Pausar', command=self.alternar)
        self.boton.pack(side='left', padx=(0, 8))
        self.boton_paso = ttk.Button(controles, text='Un paso', command=self.un_paso)
        self.boton_paso.pack(side='left', padx=(0, 8))
        ttk.Button(controles, text='Reiniciar', command=self.reiniciar).pack(side='left', padx=(0, 16))
        texto(controles, 'INPUT/s:', 10).pack(side='left', padx=(0, 6))
        self.velocidad = tk.StringVar(value='60')
        ttk.Combobox(controles, textvariable=self.velocidad, values=('1','5','10','30','60','120','250','500','1000','2500','5000'),
                     state='readonly', width=7).pack(side='left')
        self.detalle = texto(marco, 'Espacio: pausa/continuar  |  La velocidad alta omite cuadros, no INPUTS.', 9, '#a9b6c3')
        self.detalle.pack(anchor='w')
        root.bind('<space>', self.tecla_espacio)
        root.protocol('WM_DELETE_WINDOW', self.cerrar)
        self.dibujar()
        self.alternar()  # Comienza automaticamente al abrir la ventana.

    def tecla_espacio(self, event):
        self.alternar()
        return 'break'

    def cancelar(self):
        if self.pendiente is not None:
            self.root.after_cancel(self.pendiente)
            self.pendiente = None

    def cerrar(self):
        self.activa = False
        self.cancelar()
        self.root.destroy()

    def alternar(self):
        if self.partida.m.halt or self.error:
            return
        self.activa = not self.activa
        self.cancelar()
        self.credito = 0.0
        self.ultimo_tiempo = self.reloj()
        if self.activa:
            self.pendiente = self.root.after(20, self.tick)
        self.dibujar()

    def reiniciar(self):
        self.cancelar()
        self.activa = False
        self.error = None
        self.partida = PartidaVictoria(self.programa)
        self.detalle.config(text='Espacio: pausa/continuar  |  La velocidad alta omite cuadros, no INPUTS.')
        self.alternar()

    def un_paso(self):
        if self.partida.m.halt or self.error:
            return
        self.activa = False
        self.cancelar()
        self.avanzar(1)
        self.dibujar()

    def avanzar(self, cantidad):
        # Cada paso ejecuta el ensamblador real. Nunca se pintan celdas inventadas.
        try:
            for _ in range(cantidad):
                if self.partida.m.halt:
                    break
                self.partida.paso()
        except (AssertionError, ValueError, RuntimeError, KeyError) as exc:
            self.error = str(exc)
        if self.partida.m.halt or self.error:
            self.activa = False

    def tick(self):
        self.pendiente = None
        if not self.activa:
            return
        ahora = self.reloj()
        self.credito += min(0.25, ahora-self.ultimo_tiempo)*int(self.velocidad.get())
        self.ultimo_tiempo = ahora
        cantidad = min(250, int(self.credito))
        self.credito -= cantidad
        self.avanzar(cantidad)
        self.dibujar()
        if self.activa:
            self.pendiente = self.root.after(20, self.tick)

    def dibujar(self):
        m = self.partida.m
        # Colores RGB555 almacenados en las palabras del display de MARIE.
        colores = {0: '#000000', 0x03E0: '#00d900', 0x7C00: '#ff3030'}
        for i, pixel in enumerate(m.tablero()):
            if self.anterior[i] != pixel:
                self.canvas.itemconfigure(self.celdas[i], fill=colores.get(pixel, '#b060ff'))
                self.anterior[i] = pixel
        # El borde de cabeza es solo una ayuda visual del visor.
        cabeza = m.dato('Cabeza') - 0xF00
        if self.cabeza_anterior != cabeza:
            if self.cabeza_anterior is not None:
                self.canvas.itemconfigure(self.celdas[self.cabeza_anterior], outline='#29303a', width=1)
            if 0 <= cabeza < 256:
                self.canvas.itemconfigure(self.celdas[cabeza], outline='#f5fff5', width=2)
            self.cabeza_anterior = cabeza if 0 <= cabeza < 256 else None
        entrada = self.partida.ultima_entrada
        direccion = {1:'Arriba', 2:'Abajo', 3:'Izquierda', 4:'Derecha'}
        longitud = m.dato('Longitud')
        valores = {'puntaje': str(m.dato('Puntaje')), 'longitud': f'{longitud} / 256',
                   'pasos': f'{self.partida.pasos:,}'.replace(',', '.'),
                   'entrada': '-' if entrada is None else f'{entrada}  {direccion[entrada]}',
                   'output': str(m.salidas[-1]) if m.salidas else '-'}
        for clave, valor in valores.items():
            self.valores[clave].config(text=valor)
        self.progreso['value'] = longitud
        self.ocupacion.config(text=f'{100*longitud/256:.1f}% del tablero ocupado')
        if self.error:
            estado, color = 'ERROR', '#ff7777'
            self.detalle.config(text=self.error)
        elif m.halt:
            estado, color = 'VICTORIA', '#55e18a'
            self.valores['output'].config(text='-3, 253')
            self.detalle.config(text='Tablero completo. OUTPUT -3, 253. HALT ejecutado.')
        elif self.activa:
            estado, color = 'EN PARTIDA', '#d8e0e8'
        else:
            estado, color = 'PAUSA', '#efc16c'
        if not self.error and not m.halt:
            self.detalle.config(text=f'{self.partida.estrategia} | Atajos: {self.partida.atajos} | Espacio: pausa/continuar')
        self.estado.config(text=estado, fg=color)
        terminado = m.halt or self.error is not None
        self.boton.config(text='Pausar' if self.activa else 'Continuar', state='disabled' if terminado else 'normal')
        self.boton_paso.config(state='disabled' if terminado else 'normal')


def mostrar_victoria(programa, nombre):
    # Tkinter se importa solo si el usuario quiere ver la ventana.
    try:
        import tkinter as tk
    except ImportError as exc:
        raise RuntimeError('Esta instalacion de Python no incluye tkinter. Usa --sin-gui o instala Python con Tcl/Tk.') from exc
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError('No se pudo abrir una ventana grafica. Usa --sin-gui en un entorno sin pantalla.') from exc
    VentanaVictoria(root, programa, nombre)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archivo', nargs='?', type=Path,
                        default=ruta_predeterminada())
    parser.add_argument('--sin-gui', action='store_true', help='Solo ejecutar pruebas en la terminal')
    parser.add_argument('--guardar-inputs', type=Path, help='Guardar la secuencia ganadora, un INPUT por linea')
    args = parser.parse_args()
    try:
        programa = ensamblar(args.archivo)
        comprobar(not any(0x300 <= d < 0x400 or 0xF00 <= d < 0x1000 for d in programa[3]),
                  'El programa invade la cola circular o el display')
        print(f'Archivo: {args.archivo.name} | {len(programa[3])} palabras ensambladas')
        partida = pruebas(programa)
        if args.guardar_inputs:
            args.guardar_inputs.write_text(''.join(f'{k}\n' for k in partida.entradas), encoding='utf-8')
            print(f'Secuencia guardada: {args.guardar_inputs}')
    except (AssertionError, ValueError, OSError, KeyError, RuntimeError) as error:
        print('[ERROR]', error)
        return 1
    print('Todas las pruebas de apoyo aprobadas.')
    if not args.sin_gui:
        try:
            mostrar_victoria(programa, args.archivo.name)
        except RuntimeError as error:
            print('[ERROR VISUAL]', error)
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
