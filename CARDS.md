# Tarjetas de personajes

Desde la raíz del repositorio, instala Pillow y ejecuta el generador con Python.

```powershell
python -m pip install "Pillow>=10.1"
python generate_cards.py
```

Las tarjetas PNG se guardan en `assets/cards/`. Cada ilustración ocupa un área
de 300 × 400 píxeles dentro de su tarjeta. Abre `assets/cards/preview.png`
para ver la fila completa.

Para cambiar los personajes, coloca sus imágenes en `assets/characters/` y
edita la lista `CHARACTERS` en `generate_cards.py`. Cada entrada contiene el
nombre visible, el nombre del archivo y la posición horizontal del rostro en
la imagen original, de 0 (izquierda) a 1 (derecha). El orden de las entradas
determina el orden de la vista previa. El ajuste horizontal se limita al margen
disponible al recortar.

Vuelve a ejecutar el generador para actualizar la vista previa y las tarjetas
de la lista. Si retiras algún personaje, puedes borrar su PNG anterior de
`assets/cards/`.

## Estadísticas de AniList

Ejecuta `python generate_anilist.py` desde la raíz del repositorio para
consultar la [API pública GraphQL de AniList](https://docs.anilist.co/reference/query)
y actualizar `assets/anilist.svg`. El generador usa la biblioteca estándar
de Python y consulta el perfil público de Kayu69 sin credenciales de AniList.

La tarjeta cuenta los animes y mangas marcados como completados y muestra los
totales de episodios y capítulos y las puntuaciones medias en escala de 100.
Si hay animes en curso, muestra hasta tres, ordenados por la actualización
más reciente de cada entrada, con su progreso.

El workflow **Update AniList Stats** se ejecuta a las 00:17 y 12:17 UTC en
la rama predeterminada. También se puede lanzar desde **Actions → Update
AniList Stats → Run workflow** cuando el workflow esté disponible en GitHub.
El workflow publica el SVG solo si cambia, con el permiso de escritura que
GitHub Actions concede a esa ejecución.

El generador reemplaza el SVG únicamente después de consultar la API y
validar la tarjeta. Ante un error, termina con un código distinto de cero,
GitHub Actions marca el fallo y el SVG anterior sigue disponible. Hasta la
primera consulta válida, el README muestra un aviso de actualización pendiente.
