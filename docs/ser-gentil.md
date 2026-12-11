# The Grid × Ser Gentil (rama `claude/ser-gentil`)

Versión de The Grid para el show de Ser Gentil: los 9 botones muestran personajes de la canción que
está sonando y mueven el **motor de visuales de Ser Gentil** (repo `ser-gentil-visuals`, motor v0.5).
Qué hace cada botón y la prueba de ensayo: `ser-gentil-visuals/docs/the_grid.md`.

Diferencias con The Grid normal:

| | The Grid (bob rebel music) | Esta rama |
|---|---|---|
| Quién recibe los toques | Mac mini: `grid-router` + patches de `max/bobGrid/` | MacBook Pro: `ser_gentil_motor.maxpat` (escucha el 9000 directo) |
| Quién manda el compás | Ableton (GridOSC) o el reloj del router | El motor, con el **tap tempo** del operador |
| Arte de los botones | `art.js` (5 estilos) | estilo **Ser Gentil**: personajes por canción (`/show/song`) |
| OBS / `/pantalla` | Encima de Vizzie | Opcional (el motor proyecta directo) |

## Montaje (Linux Mint)

```
git fetch origin claude/ser-gentil && git checkout claude/ser-gentil
cp server/.env.example server/.env
```

En `server/.env`:

```
OSC_TARGETS=<ip-macbook-pro>:9000
THEME=sergentil
OPERATOR_KEY=<una clave que no sea changeme>
```

```
docker compose up --build -d
docker compose logs -f grid-server
```

**No** levantes el perfil `clock`: serían dos relojes. Cuando el motor esté abierto y tapeado, el log dice
`Primer compás recibido de Max` y `canción 1`.

- Público: `http://<ip-linux-mint>:8080` (QR grande en `/operador`). Celulares en la misma Wi-Fi.
- Probar el arte sin el motor: `http://<ip-linux-mint>:8080/?tema=sergentil&cancion=4`.

## Arte de los botones

Las imágenes salen de las capas de escena (PNG 2048², en el bucket de `ser-gentil-visuals`) y se
convierten a webp de 360 px (~30 KB por canción, 9 por canción):

```
pip install pillow numpy
python3 tools/sergentil_botones.py <carpeta con las capas> --hoja /tmp/hoja.jpg
```

Qué capa va en cada botón: `web/public/sergentil/botones.json`. Si se cambia una capa, cambiarla también
en la tabla `GRID` de `ser-gentil-visuals/patches/motor.js` (ahí vive lo que hace cada botón).
Mientras no existan las imágenes, cada botón muestra el nombre del personaje sobre el papel de la canción.
