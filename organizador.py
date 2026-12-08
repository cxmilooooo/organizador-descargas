"""Organizador de descargas: clasifica archivos por tipo y deja un registro para deshacer.

Sin dependencias externas (solo biblioteca estándar).

Uso:
    python organizador.py                 # simulación: muestra qué haría
    python organizador.py --aplicar       # mueve los archivos
    python organizador.py --vigilar 60    # revisa cada 60 s y aplica
    python organizador.py --deshacer      # revierte el último lote registrado
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path

CATEGORIAS: dict[str, frozenset[str]] = {
    "Imagenes": frozenset({".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".svg", ".bmp"}),
    "Documentos": frozenset({".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt"}),
    "Hojas de calculo": frozenset({".xls", ".xlsx", ".csv", ".ods"}),
    "Presentaciones": frozenset({".ppt", ".pptx", ".key", ".odp"}),
    "Comprimidos": frozenset({".zip", ".rar", ".7z", ".tar", ".gz"}),
    "Instaladores": frozenset({".dmg", ".pkg", ".exe", ".msi", ".app"}),
    "Audio": frozenset({".mp3", ".wav", ".m4a", ".flac", ".ogg"}),
    "Video": frozenset({".mp4", ".mov", ".mkv", ".avi", ".webm"}),
    "Codigo": frozenset({".py", ".js", ".ts", ".html", ".css", ".json", ".sql", ".ipynb"}),
}
OTROS = "Otros"
DUPLICADOS = "Duplicados"
PARCIALES = frozenset({".crdownload", ".part", ".download", ".tmp"})
REGISTRO = ".organizador_registro.json"


@dataclass(frozen=True)
class Movimiento:
    origen: str
    destino: str


def categoria_de(archivo: Path) -> str:
    ext = archivo.suffix.lower()
    for nombre, extensiones in CATEGORIAS.items():
        if ext in extensiones:
            return nombre
    return OTROS


def es_candidato(archivo: Path) -> bool:
    """Descarta carpetas, ocultos, descargas incompletas y el propio registro."""
    if not archivo.is_file() or archivo.name.startswith("."):
        return False
    if archivo.suffix.lower() in PARCIALES:
        return False
    return True


def hash_archivo(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as handle:
        for bloque in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def destino_libre(carpeta: Path, nombre: str, reservados: set[Path]) -> Path:
    """Ruta que no existe en disco ni está reservada por otro movimiento planeado."""

    def libre(ruta: Path) -> bool:
        return not ruta.exists() and ruta not in reservados

    candidato = carpeta / nombre
    if libre(candidato):
        reservados.add(candidato)
        return candidato
    base = Path(nombre).stem
    ext = Path(nombre).suffix
    n = 2
    while True:
        candidato = carpeta / f"{base} ({n}){ext}"
        if libre(candidato):
            reservados.add(candidato)
            return candidato
        n += 1


def planificar(carpeta: Path) -> list[Movimiento]:
    """Calcula los movimientos sin tocar nada."""
    if not carpeta.is_dir():
        raise FileNotFoundError(f"no existe la carpeta: {carpeta}")
    movimientos: list[Movimiento] = []
    hashes_vistos: set[str] = set()
    reservados: set[Path] = set()
    archivos = sorted(p for p in carpeta.iterdir() if es_candidato(p))
    for archivo in archivos:
        # Los duplicados exactos (mismo contenido) van a su propia carpeta.
        digest = hash_archivo(archivo)
        if digest in hashes_vistos:
            carpeta_destino = carpeta / DUPLICADOS
        else:
            hashes_vistos.add(digest)
            carpeta_destino = carpeta / categoria_de(archivo)
        destino = destino_libre(carpeta_destino, archivo.name, reservados)
        movimientos.append(Movimiento(origen=str(archivo), destino=str(destino)))
    return movimientos


def aplicar(carpeta: Path, movimientos: list[Movimiento]) -> int:
    """Mueve los archivos y guarda el registro para poder deshacer."""
    hechos: list[Movimiento] = []
    for mov in movimientos:
        destino = Path(mov.destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(mov.origen, destino)
        hechos.append(mov)
    if hechos:
        _guardar_registro(carpeta, hechos)
    return len(hechos)


def _guardar_registro(carpeta: Path, hechos: list[Movimiento]) -> None:
    ruta = carpeta / REGISTRO
    historial: list[list[dict[str, str]]] = []
    if ruta.exists():
        historial = json.loads(ruta.read_text(encoding="utf-8"))
    historial.append([{"origen": m.origen, "destino": m.destino} for m in hechos])
    ruta.write_text(json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8")


def deshacer(carpeta: Path) -> int:
    """Revierte el último lote registrado y lo quita del registro."""
    ruta = carpeta / REGISTRO
    if not ruta.exists():
        return 0
    historial: list[list[dict[str, str]]] = json.loads(ruta.read_text(encoding="utf-8"))
    if not historial:
        return 0
    ultimo = historial.pop()
    revertidos = 0
    for mov in reversed(ultimo):
        destino = Path(mov["destino"])
        if destino.exists() and not Path(mov["origen"]).exists():
            shutil.move(destino, mov["origen"])
            revertidos += 1
    ruta.write_text(json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8")
    return revertidos


def mostrar(movimientos: list[Movimiento], carpeta: Path) -> None:
    if not movimientos:
        print("No hay archivos que organizar.")
        return
    for mov in movimientos:
        relativo = Path(mov.destino).relative_to(carpeta)
        print(f"{Path(mov.origen).name}  ->  {relativo}")
    print(f"\n{len(movimientos)} archivo(s). Usa --aplicar para moverlos.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Organiza la carpeta de descargas por tipo.")
    parser.add_argument("--carpeta", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--aplicar", action="store_true", help="mueve los archivos")
    parser.add_argument("--vigilar", type=int, metavar="SEGUNDOS", help="revisa en bucle")
    parser.add_argument("--deshacer", action="store_true", help="revierte el último lote")
    args = parser.parse_args(argv)
    carpeta: Path = args.carpeta.expanduser().resolve()

    if args.deshacer:
        print(f"Revertidos: {deshacer(carpeta)}")
        return 0

    if args.vigilar:
        print(f"Vigilando {carpeta} cada {args.vigilar} s. Ctrl+C para salir.")
        try:
            while True:
                movimientos = planificar(carpeta)
                if movimientos:
                    print(f"Movidos: {aplicar(carpeta, movimientos)}")
                time.sleep(args.vigilar)
        except KeyboardInterrupt:
            return 0

    movimientos = planificar(carpeta)
    if args.aplicar:
        print(f"Movidos: {aplicar(carpeta, movimientos)}")
    else:
        mostrar(movimientos, carpeta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
