"""
Salida del pipeline: monitor en vivo (rich) o texto simple, y copia de todo al log.

- Modo monitor (consola interactiva con rich instalado): los pasos comunes se imprimen con formato y, durante las
  rutas en paralelo, dos paneles lado a lado muestran el avance de cada ruta en tiempo real.
- Modo simple (salida redirigida a un archivo, o --simple): líneas de texto con el prefijo "RUTA 1 │" / "RUTA 2 │".
En los dos modos, cada línea se escribe en el log sin colores.

Los estados se escriben con palabras (listo, en curso, pendiente, en espera, error) y colores, sin símbolos:
se leen igual en cualquier fuente de la consola de Windows y los paneles no se desalinean.
"""
import re
import threading
import time
from collections import deque

ANSI = re.compile(r"\033\[[0-9;]*m")
CANDADO = threading.RLock()
RUTAS = {"RUTA 1": ("ETL, DW, vistas, seguridad y OLAP", "orange1"),
         "RUTA 2": ("Spark: CSV, DataFrame, SparkSQL e indicadores", "medium_purple1")}
SCRIPTS_ETL = [("e03_transformar_precios", "e03 · transformar precios"),
               ("e04_transformar_registro", "e04 · transformar registro"),
               ("e05_cargar_dw", "e05 · cargar el DW"),
               ("e06_validar_carga", "e06 · validar la carga")]
SIMPLE = {"titulo": "\033[1;97m", "RUTA 1": "\033[38;5;214m", "RUTA 2": "\033[38;5;141m", "ok": "\033[92m",
          "error": "\033[91m", "tenue": "\033[90m", "fin": "\033[0m"}
ESTILO = {"titulo": "bold white", "ok": "green", "error": "bold red", "tenue": "grey50"}
HITOS = ("RESULTADO:", "Precios válidos", "Atípicos marcados por Spark", "coinciden en los 5 indicadores",
         "Filas válidas para FactPrecioDiario", "Filas para FactOfertaRegistrada")


class Estado:
    """Todo lo que el monitor dibuja. Lo actualizan los hilos de las dos rutas."""

    def __init__(self, nombres):
        self.pasos = {n: {"nombre": nombre, "ruta": ruta, "estado": "pendiente", "inicio": None, "fin": None,
                          "espera": None} for n, (nombre, ruta) in nombres.items()}
        self.colas = {r: deque(maxlen=400) for r in RUTAS}
        self.hitos = {r: [] for r in RUTAS}
        self.script_etl = None
        self.scripts_hechos = set()
        self.celdas = (0, 0)
        self.celda_actual = ""
        self.inicio = time.time()


class Consola:
    def __init__(self, log, nombres, modo_monitor):
        self.log = log
        self.estado = Estado(nombres)
        self.live = None
        self.console = None
        if modo_monitor:
            from rich.console import Console
            self.console = Console(highlight=False)
        else:
            import os
            if os.name == "nt":
                os.system("")                      # activa los colores ANSI en la consola de Windows

    @property
    def monitor(self):
        return self.console is not None

    # ---------------------------------------------------------------- escritura
    def linea(self, texto="", ruta=None, estilo=None):
        """Una o varias líneas de salida. ruta=None es la salida común."""
        with CANDADO:
            for l in (str(texto).split("\n") if texto != "" else [""]):
                limpio = ANSI.sub("", l)
                self.log.write((f"{ruta} │ " if ruta else "") + limpio + "\n")
                if ruta:
                    self._registrar_ruta(ruta, limpio)
                if self.monitor:
                    if ruta is None or self.live is None:
                        self.console.print(limpio, style=ESTILO.get(estilo, estilo), markup=False,
                                           overflow="fold")
                else:
                    pref = f"{SIMPLE[ruta]}{ruta} │ {SIMPLE['fin']}" if ruta else ""
                    tinte = SIMPLE.get(estilo, "")
                    print(f"{pref}{tinte}{l}{SIMPLE['fin'] if tinte else ''}", flush=True)
            self.log.flush()

    def _registrar_ruta(self, ruta, texto):
        e = self.estado
        e.colas[ruta].append(texto)
        if any(h in texto for h in HITOS):
            e.hitos[ruta].append(texto.strip())
        m = re.search(r"(e0[3-6]_\w+)\.py\s*$", texto)
        if ruta == "RUTA 1" and m and m.group(1) in dict(SCRIPTS_ETL):
            if e.script_etl:
                e.scripts_hechos.add(e.script_etl)
            e.script_etl = m.group(1)

    # ---------------------------------------------------------------- estado de los pasos
    def paso(self, n, estado):
        with CANDADO:
            p = self.estado.pasos[n]
            p["estado"] = estado
            if estado == "ejecutando" and p["inicio"] is None:
                p["inicio"] = time.time()
            if estado in ("ok", "error"):
                p["fin"] = time.time()
                if n == 3 and estado == "ok" and self.estado.script_etl:
                    self.estado.scripts_hechos.add(self.estado.script_etl)

    def espera(self, n, inicio=None, fin=None):
        with CANDADO:
            p = self.estado.pasos[n]
            if inicio:
                p["espera"] = [inicio, None]
                p["estado"] = "espera"
            if fin and p["espera"]:
                p["espera"][1] = fin
                p["estado"] = "ejecutando"

    def celdas(self, hechas, total, actual=""):
        with CANDADO:
            self.estado.celdas = (hechas, total)
            self.estado.celda_actual = actual

    # ---------------------------------------------------------------- títulos
    def titulo(self, numero, nombre, explicacion, ruta=None):
        if self.monitor and ruta is None:
            from rich.panel import Panel
            from rich.text import Text
            cuerpo = Text("\n".join("· " + l for l in explicacion), style="grey70")
            hechos = sum(1 for p in self.estado.pasos.values() if p["estado"] == "ok")
            self.console.print()
            self.console.print(Panel(cuerpo, title=f"[bold]PASO {numero} · {nombre.upper()}[/]",
                                     subtitle=f"[grey50]{self._barra_texto(hechos)}[/]", title_align="left",
                                     border_style="steel_blue1", padding=(0, 1)))
            return
        ancho = 86 - (len(ruta) + 3 if ruta else 0)
        self.linea("=" * ancho, ruta, "titulo")
        self.linea(f" PASO {numero}. {nombre.upper()}", ruta, "titulo")
        self.linea("=" * ancho, ruta, "titulo")
        for l in explicacion:
            self.linea("  · " + l, ruta)
        self.linea("-" * ancho, ruta)

    def _barra_texto(self, hechos):
        total = len(self.estado.pasos)
        return "■" * hechos + "□" * (total - hechos) + f"  {hechos}/{total} pasos"

    def pausa(self, texto):
        if self.monitor:
            self.console.input(f"\n[bold yellow]>>> {texto}[/] ")
        else:
            input(f"\n>>> {texto} ")

    # ---------------------------------------------------------------- monitor de las rutas en paralelo
    def iniciar_monitor(self):
        if not self.monitor:
            return
        from rich.live import Live
        self.live = Live(get_renderable=self._dibujar, console=self.console, refresh_per_second=6,
                         transient=False, redirect_stdout=False, redirect_stderr=False)
        self.live.start()

    def detener_monitor(self):
        if self.live:
            self.live.refresh()
            self.live.stop()
            self.live = None
            self._imprimir_hitos()

    def _icono(self, estado):
        from rich.text import Text
        return {"ok": Text("listo", style="bold green"), "error": Text("error", style="bold red"),
                "pendiente": Text("pendiente", style="grey42"), "espera": Text("en espera", style="bold yellow")
                }.get(estado) or Text("en curso", style="bold cyan")

    def _tiempo(self, p):
        if p["inicio"] is None:
            return ""
        fin = p["fin"] or time.time()
        return f"{fin - p['inicio']:.0f} s"

    def _panel_ruta(self, ruta, alto_cola):
        from rich.console import Group
        from rich.panel import Panel
        from rich.progress_bar import ProgressBar
        from rich.table import Table
        from rich.text import Text
        e = self.estado
        descripcion, color = RUTAS[ruta]
        filas = Table.grid(padding=(0, 1), expand=True)
        filas.add_column(width=9)
        filas.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
        filas.add_column(justify="right", width=7)
        for n, p in e.pasos.items():
            if p["ruta"] != ruta:
                continue
            filas.add_row(self._icono(p["estado"]), Text(f"Paso {n} · {p['nombre']}",
                          style="bold" if p["estado"] in ("ejecutando", "espera") else ""), self._tiempo(p))
            if ruta == "RUTA 1" and n == 3 and p["estado"] != "pendiente":
                for clave, texto in SCRIPTS_ETL:
                    if clave in e.scripts_hechos:
                        estado = "ok"
                    elif clave == e.script_etl and p["estado"] == "ejecutando":
                        estado = "ejecutando"
                    else:
                        estado = "error" if p["estado"] == "error" and clave == e.script_etl else "pendiente"
                    filas.add_row(self._icono(estado), Text("   " + texto, style="grey70"), "")
            if ruta == "RUTA 2" and n == 7 and p["estado"] != "pendiente":
                hechas, total = e.celdas
                barra = Table.grid(padding=(0, 1))
                barra.add_column(width=28)
                barra.add_column()
                barra.add_row(ProgressBar(total=max(total, 1), completed=hechas, width=28,
                                          complete_style=color, finished_style="green"),
                              Text(f"celda {hechas}/{total}", style="grey70"))
                filas.add_row("", barra, "")
                if p["estado"] == "espera":
                    filas.add_row("", Text("Indicadores listos · espera a que termine la ruta 1 para comparar",
                                           style="yellow"), "")
                elif e.celda_actual and p["estado"] == "ejecutando":
                    filas.add_row("", Text(e.celda_actual, style="grey70"), "")
        cola = list(e.colas[ruta])[-alto_cola:]
        cola += [""] * (alto_cola - len(cola))
        texto_cola = Text("\n".join(c[:200] for c in cola), style="grey62", no_wrap=True, overflow="ellipsis")
        cuerpo = Group(filas, Text("─" * 200, style="grey23", no_wrap=True, overflow="crop"), texto_cola)
        return Panel(cuerpo, title=f"[bold {color}]{ruta}[/] [grey70]{descripcion}[/]", title_align="left",
                     border_style=color, padding=(0, 1))

    def _dibujar(self):
        from rich.console import Group
        from rich.progress_bar import ProgressBar
        from rich.table import Table
        from rich.text import Text
        with CANDADO:
            e = self.estado
            hechos = sum(1 for p in e.pasos.values() if p["estado"] == "ok")
            total = len(e.pasos)
            cabecera = Table.grid(padding=(0, 2), expand=True)
            cabecera.add_column(no_wrap=True)
            cabecera.add_column(ratio=1)
            cabecera.add_column(justify="right", no_wrap=True)
            cabecera.add_row(Text("DOS RUTAS EN PARALELO desde el mismo CSV", style="bold white"),
                             ProgressBar(total=total, completed=hechos, complete_style="steel_blue1"),
                             Text(f"{hechos}/{total} pasos · {time.time() - e.inicio:.0f} s", style="grey70"))
            alto = self.console.size.height
            alto_cola = max(4, alto - 19)
            columnas = Table.grid(expand=True, padding=(0, 1))
            columnas.add_column(ratio=1)
            columnas.add_column(ratio=1)
            columnas.add_row(self._panel_ruta("RUTA 1", alto_cola), self._panel_ruta("RUTA 2", alto_cola))
            return Group(cabecera, columnas)

    def _imprimir_hitos(self):
        from rich.panel import Panel
        from rich.table import Table
        from rich.text import Text
        tabla = Table.grid(padding=(0, 1))
        tabla.add_column(no_wrap=True)
        tabla.add_column()
        for ruta, (_, color) in RUTAS.items():
            for h in self.estado.hitos[ruta]:
                tabla.add_row(Text(ruta, style=f"bold {color}"), Text(h))
        self.console.print(Panel(tabla, title="[bold]Hitos de las dos rutas[/]", title_align="left",
                                 border_style="grey50", padding=(0, 1), expand=False))
