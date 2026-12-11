# Tarjeta de Spotify

## Autorizar desde tu equipo

1. En **Spotify Developer Dashboard → Kayu69 Music Activity → Settings**,
   confirma que la URL de redirección sea exactamente
   `http://127.0.0.1:8888/callback`. Ten a mano el **Client ID** y el **Client
   Secret** de la aplicación.
2. Instala Python y [GitHub CLI](https://cli.github.com/). En una terminal
   interactiva, inicia sesión en GitHub con la cuenta que administra
   `Kayu69/Kayu69`.

   ```powershell
   gh auth login --hostname github.com --web
   ```

3. Desde la raíz del repositorio, ejecuta el asistente.

   ```powershell
   python -B authorize_spotify.py
   ```

4. Si quieres publicar tu actividad musical en el perfil, escribe `SI` en
   la confirmación. Introduce el Client ID y el Client Secret solo en los
   campos ocultos del script. Inicia sesión en Spotify únicamente en la
   página oficial que se abre en tu navegador y revisa los dos permisos
   solicitados. El servidor temporal escucha únicamente en `127.0.0.1:8888`.
5. El script intercambia el código por un refresh token y envía los tres
   valores a GitHub CLI por entrada estándar. Comprueba que estén los nombres
   `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` y `SPOTIFY_REFRESH_TOKEN` en
   **Settings → Secrets and variables → Actions**. El script evita mostrar
   sus valores y escribirlos en disco.

Los dos permisos son `user-read-currently-playing` y
`user-read-recently-played`. Consulta la [autorización por código de Spotify](https://developer.spotify.com/personal/documentation/web-api/concepts/authorization-code-flow)
y las [reglas de redirección](https://developer.spotify.com/personal/documentation/web-api/concepts/redirect_uri).

## Actualización

La fuente de publicación de **Settings → Pages** debe ser **GitHub Actions**.
Cuando el workflow esté publicado en `main`, abre **Actions → Update Spotify
Card → Run workflow**, selecciona `main` y revisa el resultado. El cron está
programado para los minutos 7, 22, 37 y 52 de cada hora UTC. GitHub puede
demorar los eventos programados.

El generador consulta primero la reproducción actual. Cuando no hay una
canción de catálogo sonando, usa la canción compartible más reciente del
historial. La tarjeta muestra el estado registrado al momento de la consulta.
Mantiene la portada en su proporción original e incluye atribución y enlace
a la canción en Spotify. El enlace también aparece en la página de actividad
para que sea accesible desde la imagen del README. Consulta las
[directrices de marca](https://developer.spotify.com/personal/documentation/design)
y los [términos de almacenamiento](https://developer.spotify.com/terms).

El README muestra la imagen al terminar la primera actualización. El workflow
publica únicamente la tarjeta y su página de actividad en GitHub Pages.
El artefacto temporal caduca tras un día y los datos musicales quedan fuera
del historial Git. La descarga de la portada y la
validación del SVG deben terminar antes de publicar. Un fallo de Spotify deja
disponible la última tarjeta publicada.

La tarjeta y la página de actividad son públicas. Exponen canción, artista, portada y
estado de reproducción. Para desconectar la integración, desactiva el workflow,
revoca el acceso desde las [aplicaciones de tu cuenta de Spotify](https://www.spotify.com/account/apps/),
borra los tres secretos de Actions y retira el sitio de GitHub Pages.

## Pruebas sin credenciales

```powershell
python -B -m unittest discover -s tests -v
```
