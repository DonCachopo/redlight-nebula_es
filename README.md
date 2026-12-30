# 🎬 Red Light + Nebula (ES) para Kodi — Guía paso a paso

Bienvenido al repositorio de **Red Light + Nebula (Edición Bilingüe Español / Inglés)** para **Kodi**, pensado para **encontrar y reproducir fácilmente películas y series dobladas al español (castellano)** gracias al catálogo integrado de **Nebula**, con los menús en español y actualizado automáticamente.

Además, ofrece **integración total con Trakt** *(historial de visionado, progreso de series, listas, pendientes, favoritos y sincronización entre dispositivos — compatible también con Simkl, MDBList y TMDb)*.

> [!TIP]
> **¿Es tu primera vez con Kodi?** Sigue los pasos en orden, sin saltarte ninguno. Tardarás unos **3 minutos** y después el addon se actualizará solo.

---

## 📋 Qué necesitas antes de empezar
- **Kodi 20 (Nexus), 21 (Omega) o superior** instalado en tu TV, Android TV, Fire Stick, PC, etc.
- Una cuenta de **AllDebrid** *(necesaria para reproducir enlaces de Nebula y torrents cacheados)* u otro servicio Debrid compatible (Real-Debrid, TorBox, Premiumize, Offcloud).

---

## Paso 1 — Activar «Orígenes desconocidos» en Kodi

Kodi bloquea por defecto la instalación de complementos externos. Para permitirlo:

1. Abre **Kodi** y pulsa el icono del **engranaje ⚙️ (Ajustes)** arriba a la izquierda.
2. Entra en **Sistema** → **Add-ons** (en el menú izquierdo).
3. Activa la opción **Orígenes desconocidos**.
4. Cuando aparezca el aviso, pulsa **Sí**.
5. *(Recomendado)* Justo debajo, en **Actualizar add-ons oficiales desde**, elige **Cualquier repositorio** para que Kodi pueda instalar dependencias automáticamente.

---

## Paso 2 — Añadir la fuente del repositorio

1. Vuelve a **Ajustes ⚙️** y entra en **Explorador de archivos**.
2. Pulsa en **Añadir fuente** (dos veces si es necesario) y luego en **`Introduzca ruta...`** *(en versiones anteriores de Kodi aparece como **`<Ninguno>`**)*.
3. Escribe exactamente esta dirección *(respeta las minúsculas y el guion bajo)*:
   ```text
   https://doncachopo.github.io/redlight-nebula_es/
   ```
4. Pulsa **OK** *(o **Aceptar**)*.
5. En el recuadro inferior (**Introduzca un nombre para esta fuente de contenidos**), escribe un nombre fácil de recordar, por ejemplo:
   ```text
   Red Light ES
   ```
6. Pulsa **Aceptar** *(o **OK**)* para guardar.

---

## Paso 3 — Instalar el repositorio en Kodi

1. Vuelve a la pantalla principal de Kodi y entra en **Add-ons** (menú izquierdo).
2. Pulsa el icono de la **caja abierta 📦** arriba a la izquierda (*Navegador de add-ons*).
3. Selecciona **Instalar desde archivo ZIP** *(si aparece un aviso, pulsa **Sí**)*.
4. Selecciona la fuente **`Red Light ES`** que acabas de crear.
5. Pulsa sobre **`repository.redlight.es-1.1.0.zip`** *(el archivo `repository.redlight.es-*.zip` más reciente)*.
6. Espera unos segundos hasta ver arriba a la derecha la notificación: **«Red Light ES Repo — Add-on instalado»**.

---

## Paso 4 — Instalar Red Light + Nebula

1. En esa misma pantalla (*Navegador de add-ons*), selecciona **Instalar desde repositorio**.
2. Entra en **`Red Light ES Repo`**.
3. Entra en **Add-ons de vídeo** → **Red Light + Nebula** → pulsa **Instalar**.
4. Si Kodi muestra una lista de complementos adicionales necesarios, pulsa **OK** y espera a que aparezca **«Red Light + Nebula — Add-on instalado»**.

---

## Paso 5 — Idioma en Español 🇪🇸 (ya preconfigurado)

En instalaciones nuevas, esta edición de **Red Light + Nebula** ya viene configurada en **Español por defecto**: tanto los **menús y ajustes** como el **idioma de metadatos de TMDb** (títulos y sinopsis en español).

Si actualizaste desde un Red Light anterior (o quieres cambiar cualquiera de los dos idiomas), entra desde Kodi en **Add-ons → Add-ons de vídeo → Red Light + Nebula → Herramientas → Ajustes: Red Light → Contenido → General**:
- **Cambiar el idioma de los menús y ajustes:** la **primera opción de arriba del todo** es **Idioma de la interfaz del addon** (*Español / English*). El cambio se aplica al instante.
- **Cambiar el idioma de títulos y sinopsis (metadatos):** dentro de esa misma sección **Contenido → General**, baja hasta **Idioma de metadatos de TMDb** y elige **Español** *(o el idioma que prefieras)*. Al guardarlo, Red Light limpia la caché de metadatos automáticamente para mostrar las fichas en el nuevo idioma.
- **Audio en castellano en películas y series:** las fuentes dobladas al español llegan a través de **Nebula** (Paso 6, destacadas en **color morado arriba del todo**) y, opcionalmente, de **PeLis** (Paso 7). Para que los vídeos con varias pistas de audio (*Dual Español / Inglés*) se reproduzcan siempre en español desde el primer segundo, asegúrate también de configurar en Kodi: **Ajustes ⚙️ → Reproductor → Idioma → Idioma de audio preferido → Español**.

---

## Paso 6 — Conectar AllDebrid (Nebula ya viene preconfigurado)

1. Desde la pantalla principal de Kodi, ve a **Add-ons → Add-ons de vídeo**, entra en **Red Light + Nebula** y abre **Herramientas → Ajustes: Red Light**.
2. En el menú izquierdo entra en **Cuentas Debrid**.
3. Busca el apartado **AllDebrid**:
   - Activa **Activar** (*Enable*) para habilitar AllDebrid.
   - Pulsa en **Autorizar** (*Authorise*), escanea el código QR o introduce el código que sale en pantalla en la web de AllDebrid con tu cuenta.
4. ¡Listo! En instalaciones nuevas, **Nebula ya viene activado y preconfigurado por defecto** (*Comprobar antes de la búsqueda completa* activo, *Mostrar resultados arriba* activo y *Prioridad 1*):
   - En cuanto autorices AllDebrid, Red Light descargará automáticamente el catálogo de Nebula en segundo plano y lo mantendrá actualizado según el **Intervalo de sincronización automática** (cada 2 horas).
   - *(Opcional)* Si quieres descargar el catálogo al instante sin esperar, pulsa **Sincronizar catálogo ahora** justo debajo de **Nebula**.
   - **Al buscar fuentes de una película o serie:** los enlaces de **Nebula** —con **audio doblado al español (castellano)**— aparecerán **los primeros arriba del todo** y destacados en **color morado**. Solo tienes que elegir uno de esos enlaces morados para verla en español *(los resultados que aparecen más abajo en otros colores suelen ser torrents internacionales en inglés/VOSE)*.

> [!NOTE]
> **No necesitas instalar el addon original de Nebula.** Red Light gestiona el catálogo cifrado, la clave diaria automática y la reproducción por AllDebrid de forma totalmente autónoma.

---

## 💡 Exprime el addon al máximo: Consejos de uso (en español)

Dentro de **Red Light + Nebula → Herramientas → Consejos de uso** tienes **30 guías breves completamente traducidas al español** para sacar todo el partido al addon sin complicarte. Entre otras cosas, te explican paso a paso cómo:

- **Personalizar menús y crear Carpetas de accesos directos** (incluso carpetas aleatorias y **widgets dinámicos** para la pantalla de inicio de Kodi).
- **Filtrar resultados tras una búsqueda** (por calidad, proveedor o palabra clave) y elegir el **estilo y colores de resaltado** de las fuentes.
- **Activar la reproducción automática del siguiente episodio**, **Seguir viendo**, **saltar créditos / escenas post-créditos** y **reproducir episodios aleatorios**.
- **Usar Descubrir**, buscar en listas de Trakt/MDBList/Simkl y configurar **ordenaciones personalizadas**.
- **Hacer copias de seguridad (Importar y exportar)** para llevar tu configuración a otro dispositivo y usar las herramientas de **Limpiar caché y mantenimiento**.

> [!NOTE]
> Si en algún momento cambias el idioma del addon a **English**, los Consejos de uso se mostrarán automáticamente en su versión original en inglés.

---

## Paso 7 *(Opcional)* — Añadir más enlaces en Castellano con PeLis y Nebula Hub / Palantir 3 (vía AIOStreams)

Si además del Nebula integrado quieres tener todavía más enlaces en **Castellano (Español de España)**, puedes conectar **PeLis**, **Nebula Hub para Stremio** *(que además del catálogo de Nebula permite consultar la caché del antiguo **Palantir 3** en AllDebrid)* o **ambos a la vez** usando **AIOStreams** (que ya viene integrado en Red Light). Solo necesitas hacerlo **una vez** desde el móvil o el ordenador:

### Parte A — Conseguir los enlaces `manifest.json` que quieras añadir

#### 1. PeLis
1. Abre en el navegador: **https://pelis-addon.com/configure**
2. En **Tus servicios debrid**, elige tu servicio (por ejemplo **AllDebrid**):
   - Pulsa **Obtener la API key con un PIN** y aprueba el PIN en tu cuenta de AllDebrid *(si te llega un correo de confirmación de AllDebrid, acéptalo)*.
3. *(Opcional)* Marca las resoluciones que quieras ver (4K, 1080p, 720p...) y deja el resto como está.
4. Baja y pulsa el botón **Generar addon**.
5. **Copia la dirección del manifest** que te genera (empieza por `https://pelis-addon.com/.../manifest.json`) y guárdala.

#### 2. Nebula Hub para Stremio *(añade consulta a la caché de Palantir 3 en AllDebrid)*
1. Abre en el navegador: **https://stremio.nebula.dns.army/**
2. Selecciona **AllDebrid** *(también admite TorBox)* y pulsa **Obtener mi clave automáticamente** *(o pega tu clave API de AllDebrid)* para autorizar con un PIN.
3. Pulsa el botón **Crear mi addon**.
4. **Copia la dirección del manifest** personal que genera (termina en `/manifest.json`, empezando por `https://stremio.nebula.dns.army/...`) y guárdala.

### Parte B — Meter tus addons dentro de AIOStreams
1. Abre en el navegador una instancia pública de AIOStreams compatible con Red Light, por ejemplo **Kuu**:  
   **https://aiostreams.stremio.ru**  
   *(Alternativas si Kuu estuviera caída: **Viren** `https://aiostreams.viren070.me`, **Yeb** `https://aiostreams.fortheweak.cloud` o **Midnight** `https://aiostreamsfortheweebsstable.midnightignite.me`).*
2. Pulsa el botón morado **Configure** *(si ya tenías un perfil creado en AIOStreams, pulsa **Sign in** arriba a la derecha con tu UUID y contraseña para añadir el nuevo addon sin crear otro perfil)*.
3. En el menú izquierdo entra en **Addons**.
4. A la derecha, en la fila *«Using an addon that isn't in the Marketplace?»*, pulsa el botón **`🔗 Add by URL`**.
5. Pega la dirección `manifest.json` de **PeLis** y/o repite el paso **`🔗 Add by URL`** con la dirección `manifest.json` de **Nebula Hub** para añadirlos a *My Addons*.
6. Cuando ya aparezcan en tu lista, pulsa **Create** *(o **Save** si estabas editando un perfil existente)* arriba a la derecha.
7. Si es un perfil nuevo, inventa una **contraseña** fácil de recordar y confirma: AIOStreams creará tu perfil y te mostrará un código **UUID** largo (con guiones, tipo `a1b2c3d4-...`). **Apunta o copia ese UUID y tu contraseña.**

### Parte C — Conectar AIOStreams en Red Light + Nebula (en Kodi)
1. En Kodi, entra en **Red Light + Nebula** → **Herramientas → Ajustes: Red Light**.
2. En el menú izquierdo entra en **Fuentes directas** y baja hasta el bloque **AIOStreams**.
3. Rellena solo estos 4 campos:
   - **Activar:** encendido ✅
   - **Instancia:** elige la misma que usaste en la Parte B (por ejemplo **`Kuu`**).
   - **Usuario:** escribe o pega el **UUID** de AIOStreams.
   - **Contraseña:** escribe la contraseña que creaste en la Parte B.
4. *(Truco para no teclear el UUID largo en la TV)*: puedes usar la app **Kore** o **Yatse** en el móvil (o la interfaz web de Kodi) para copiar y pegar el UUID directamente.

> [!TIP]
> A partir de ese momento, cuando busques cualquier película o serie en **Red Light + Nebula**, primero saldrán los enlaces del **Nebula integrado** (en morado) y justo debajo los enlaces adicionales de **PeLis** y/o **Nebula Hub (incluyendo caché de Palantir 3)** vía **AIOStreams**. Además, si en el futuro añades o quitas addons en tu perfil web de AIOStreams, el cambio se aplica al instante en todos los dispositivos donde tengas conectado ese UUID.

---

## 🎨 Complementos adicionales opcionales en el repositorio (Subtítulos y Skins)

Estos complementos van **aparte** y **no son necesarios** para usar Red Light + Nebula, pero los tienes disponibles actualizados dentro del mismo **`Red Light ES Repo`** (*Add-ons → 📦 → Instalar desde repositorio → Red Light ES Repo*) por si quieres instalarlos:

- **Subtítulos (`a4kSubtitles`):** entra en **Subtítulos → a4kSubtitles → Instalar**. Es un addon independiente de subtítulos para Kodi, muy útil si ves contenido en VOSE.
- **Skins (`Nimbus Plus` y `Arctic Fuse 3`):** entra en **Apariencia → Skin → Nimbus Plus** o **Arctic Fuse 3 → Instalar** *(incluyen todas sus dependencias necesarias)*.

---

## ❓ Preguntas frecuentes

<details>
<summary><b>¿Cómo se actualiza el addon cuando el autor saca una versión nueva?</b></summary>

No tienes que hacer nada. Este repositorio revisa automáticamente las versiones oficiales de **Red Light**, **a4kSubtitles**, **Nimbus Plus** y **Arctic Fuse 3** una vez al día. Cuando sale una versión nueva de Red Light, aplica nuestra traducción al español, verifica que todo funcione sin errores y publica la actualización automáticamente para que **Kodi la instale sola**.
</details>

<details>
<summary><b>Ya tenía el Red Light original instalado, ¿perderé mis cuentas o widgets?</b></summary>

No. Este mod utiliza el mismo identificador (`plugin.video.redlight`), por lo que conserva intactas todas tus cuentas Debrid, Trakt/Simkl, widgets y configuraciones previas.
</details>

<details>
<summary><b>¿Puedo volver al idioma inglés en cualquier momento?</b></summary>

Sí: entra en **Ajustes → Contenido → General → Idioma de la interfaz del addon** y selecciona **English**. El cambio es inmediato.
</details>

<details>
<summary><b>No me aparecen fuentes de Nebula al buscar una película o serie</b></summary>

Comprueba estos 3 puntos en **Ajustes → Cuentas Debrid → AllDebrid**:
1. Que **AllDebrid** esté **Activado** y **Autorizado**.
2. Que **Activar Nebula** esté encendido.
3. Pulsa **Sincronizar catálogo ahora** para asegurarte de que la base de datos local de Nebula ya se ha descargado.
</details>

---

## 🙏 Agradecimientos / Acknowledgments

🇪🇸 **Español:**  
Todo el mérito y reconocimiento por el desarrollo, mantenimiento y soporte oficial de **Red Light** (incluida la integración nativa de **Nebula**) corresponde íntegramente a su autor original, **The Red Wizard**. Este repositorio se limita a añadir una capa de traducción al español sobre sus versiones oficiales. ¡Muchísimas gracias por tu increíble trabajo y por compartirlo con la comunidad!

🇬🇧 **English:**  
All credit and gratitude for creating, maintaining, and developing **Red Light** (including its native **Nebula** integration) belong entirely to its original author, **The Red Wizard**. This repository simply provides an automated Spanish translation layer on top of the official releases. Huge thanks for your amazing work and dedication to the community!

- **Repositorio oficial de Kodi / Official Kodi Repository:** https://repo.redwizard.xyz/
- **GitHub oficial / Official GitHub:** https://github.com/The-Red-Wizard/TheRedWizard
- **Web oficial / Official Website:** https://redwizard.xyz/

---

<details>
<summary><b>🔧 Información técnica para el administrador del repositorio</b></summary>

- **Workflow automático:** [`.github/workflows/sync-redlight-es.yml`](.github/workflows/sync-redlight-es.yml) (se ejecuta una vez al día o manualmente desde **Actions → Sync Red Light ES → Run workflow**).
- **Traducción automática de futuras opciones nuevas:** gestionada mediante el secreto `GEMINI_API_KEY` en *Settings → Secrets and variables → Actions*. Las traducciones generadas se guardan automáticamente en `scripts/translations/*.json`.
- **Seguridad ante cambios grandes:** antes de publicar se compilan todos los `.py` y se validan todos los `.xml`. Si un refactor del autor rompe un enganche, el workflow se detiene sin publicar nada roto y abre un Issue automáticamente.
</details>
