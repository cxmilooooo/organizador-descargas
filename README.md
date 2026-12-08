# Organizador de descargas

Script en Python que ordena tu carpeta de Descargas por tipo de archivo. Sin dependencias externas: solo biblioteca estándar.

## Qué hace

- Clasifica cada archivo en una carpeta según su extensión: Imágenes, Documentos, Hojas de cálculo, Presentaciones, Comprimidos, Instaladores, Audio, Video, Código y Otros.
- Detecta duplicados exactos comparando el contenido (SHA-256) y los mueve a `Duplicados/`.
- Si dos archivos tienen el mismo nombre, no sobrescribe: añade `(2)`, `(3)`…
- Ignora archivos ocultos y descargas incompletas (`.crdownload`, `.part`, `.download`, `.tmp`).
- Guarda un registro de cada lote, así puedes deshacerlo con un solo comando.

## Uso

Por defecto solo **simula** y muestra lo que haría:

```bash
python3 organizador.py
```

Para mover los archivos:

```bash
python3 organizador.py --aplicar
```

Para revisar la carpeta cada 60 segundos y organizar lo nuevo que llegue:

```bash
python3 organizador.py --vigilar 60
```

Para revertir el último lote:

```bash
python3 organizador.py --deshacer
```

Para usar otra carpeta, añade `--carpeta RUTA`.

## Pruebas

```bash
python3 -m unittest -v test_organizador
```

## Notas

- Al detectar duplicados se conserva el archivo que aparece primero en orden alfabético y el otro va a `Duplicados/`.
- El registro es un archivo `.organizador_registro.json` dentro de la carpeta organizada.
- Antes de usarlo en tu carpeta real, prueba con `--carpeta` apuntando a una carpeta de prueba.
