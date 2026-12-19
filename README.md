# Red Light ES — Repositorio de Kodi (Bilingüe EN/ES)

Repositorio automático de Kodi para **Red Light** (`plugin.video.redlight`) con soporte bilingüe **Inglés / Español** (inglés por defecto, selector arriba del todo en **Content → General → Addon Interface Language**) sobre las versiones oficiales de *The Red Wizard* (incluyendo soporte oficial de **Nebula** desde la v3.3.9).

## Instalar en Kodi

1. En Kodi ve a **Ajustes (⚙️) → Explorador de archivos → Añadir fuente**.
2. Introduce exactamente esta dirección:
   ```
   https://doncachopo.github.io/redlight-nebula_es/
   ```
   y ponle un nombre (por ejemplo `Red Light ES`).
3. Ve a **Add-ons → Instalar desde archivo ZIP → Red Light ES** e instala **`repository.redlight.es-1.0.0.zip`**.
4. Ve a **Instalar desde repositorio → Red Light ES Repo → Add-ons de vídeo → Red Light** e instala/actualiza.
5. Para cambiar al español dentro del addon: **Settings → Content → General → Addon Interface Language → Español** (se aplica al instante).

## Cómo funciona la actualización automática

El workflow [`.github/workflows/sync-redlight-es.yml`](.github/workflows/sync-redlight-es.yml) se ejecuta automáticamente cada 6 horas (y también se puede lanzar a mano desde la pestaña **Actions → Sync Red Light ES → Run workflow**):

1. Consulta `addons.xml` en el repositorio oficial de Red Light (`repo.redwizard.xyz`).
2. Si hay una versión nueva (`X.Y.Z`), descarga el ZIP oficial y aplica los parches de traducción al español.
3. Si el autor añadió opciones o textos nuevos y tienes configurada la clave gratuita `GEMINI_API_KEY`, los traduce automáticamente al español y los guarda en `scripts/translations/*.json`.
4. Valida todos los archivos `.py` y `.xml`. Si algún cambio grande rompiera un enganche, **aborta sin publicar nada roto** y abre un Issue en GitHub para avisarte.
5. Publica el nuevo ZIP (`X.Y.Z.1`) y regenera `repo/addons.xml` y `repo/addons.xml.md5` para que Kodi actualice solo.

## Activar traducción automática de futuras opciones nuevas (opcional, gratis)

1. Crea una clave API gratuita en [Google AI Studio](https://aistudio.google.com/apikey).
2. En este repositorio de GitHub ve a **Settings → Secrets and variables → Actions → New repository secret**.
3. Nombre: `GEMINI_API_KEY` — Valor: tu clave API → **Add secret**.
