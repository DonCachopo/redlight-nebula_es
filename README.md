# 🎬 Red Light - Nebula Com (ES) para Kodi — Guía paso a paso

Bienvenido al repositorio de **Red Light - Nebula Com (Edición Bilingüe Español / Inglés)** para **Kodi**, con el catálogo comunitario de **Nebula Community (`nebula.sarl`)** integrado de forma nativa para **encontrar y reproducir fácilmente películas y series dobladas al español (castellano / latino)** mediante **AllDebrid o TorBox**, con los menús en español y actualizado automáticamente.

Además, ofrece **integración total con Trakt** *(historial de visionado, progreso de series, listas, pendientes, favoritos y sincronización entre dispositivos — compatible también con Simkl, MDBList y TMDb)*.

> [!TIP]
> **¿Es tu primera vez con Kodi?** Sigue los pasos en orden, sin saltarte ninguno. Tardarás unos **3 minutos** y después el addon se actualizará solo.

---

## 📋 Qué necesitas antes de empezar
- **Kodi 20 (Nexus), 21 (Omega) o superior** instalado en tu TV, Android TV, Fire Stick, CoreELEC, PC, etc.
- Una cuenta de **AllDebrid** o **TorBox** *(cualquiera de los dos sirve para desbloquear y reproducir enlaces de Nebula Community; también admite Real-Debrid, Premiumize y Offcloud para torrents)*.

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

> [!TIP]
> **Truco para no teclear la URL con el mando de la TV:** si usas Kodi en una tele o TV Box, puedes conectar la app **Yatse** *(Android)* o **Kore** *(Android / iOS)* desde el móvil y **copiar y pegar directamente la dirección** en el teclado de Kodi, evitando errores con las minúsculas o el guion bajo.

---

## Paso 3 — Instalar el repositorio en Kodi

1. Vuelve a la pantalla principal de Kodi y entra en **Add-ons** (menú izquierdo).
2. Pulsa el icono de la **caja abierta 📦** arriba a la izquierda (*Navegador de add-ons*).
3. Selecciona **Instalar desde archivo ZIP** *(si aparece un aviso, pulsa **Sí**)*.
4. Selecciona la fuente **`Red Light ES`** que acabas de crear.
5. Pulsa sobre **`repository.redlight.es-1.2.0.zip`** *(el archivo `repository.redlight.es-*.zip` más reciente)*.
6. Espera unos segundos hasta ver arriba a la derecha la notificación: **«Red Light ES Repo — Add-on instalado»**.

---

## Paso 4 — Instalar Red Light - Nebula Com

1. En esa misma pantalla (*Navegador de add-ons*), selecciona **Instalar desde repositorio**.
2. Entra en **`Red Light ES Repo`**.
3. Entra en **Add-ons de vídeo** → **Red Light - Nebula Com** → pulsa **Instalar**.
4. Si Kodi muestra una lista de complementos adicionales necesarios, pulsa **OK** y espera a que aparezca **«Red Light - Nebula Com — Add-on instalado»**.

---

## Paso 5 — Idioma en Español 🇪🇸 (ya preconfigurado)

En instalaciones nuevas, esta edición de **Red Light - Nebula Com** ya viene configurada en **Español por defecto**: tanto los **menús, ajustes y consejos de uso** como el **idioma de metadatos de TMDb** (títulos y sinopsis en español).

Si actualizaste desde un Red Light anterior (o quieres cambiar cualquiera de los dos idiomas), entra desde Kodi en **Add-ons → Add-ons de vídeo → Red Light - Nebula Com → Herramientas → Ajustes: Red Light → Contenido → General**:
- **Cambiar el idioma de los menús y ajustes:** la **primera opción de arriba del todo** es **Idioma de la interfaz del addon** (*Español / English*). El cambio se aplica al instante.
- **Cambiar el idioma de títulos y sinopsis (metadatos):** dentro de esa misma sección **Contenido → General**, baja hasta **Idioma de metadatos de TMDb** y elige **Español** *(o el idioma que prefieras)*. Al guardarlo, Red Light limpia la caché de metadatos automáticamente para mostrar las fichas en el nuevo idioma.
- **Audio en castellano en películas y series:** las fuentes dobladas al español llegan a través de **Nebula Com** (Paso 6, destacadas arriba del todo en **color azul cian**) y, opcionalmente, de **PeLis** y **Nebula Community para Stremio / caché de Palantir 3** (Paso 7). Para que los vídeos con varias pistas de audio (*Dual Español / Inglés*) se reproduzcan siempre en español desde el primer segundo, asegúrate también de configurar en Kodi: **Ajustes ⚙️ → Reproductor → Idioma → Idioma de audio preferido → Español**.

---

## Paso 6 — Conectar AllDebrid o TorBox (Nebula Com ya viene preconfigurado)

1. Desde la pantalla principal de Kodi, ve a **Add-ons → Add-ons de vídeo**, entra en **Red Light - Nebula Com** y abre **Herramientas → Ajustes: Red Light**.
2. En el menú izquierdo entra en **Cuentas Debrid**.
3. Autoriza y activa **AllDebrid** y/o **TorBox**:
   - **AllDebrid:** activa **Activar** (*Enable*) y pulsa **Autorizar** (*Authorise*), escanea el código QR o introduce el código que sale en pantalla en la web de AllDebrid con tu cuenta.
   - **TorBox:** activa **Activar** (*Enable*) y pulsa **Autorizar** (*Authorise*) introduciendo tu API key de TorBox.
4. ¡Listo! **Nebula Com ya viene activado y preconfigurado por defecto** (*Comprobar antes de la búsqueda completa* activo, *Mostrar resultados arriba* activo y *Prioridad 1*):
   - En cuanto autorices AllDebrid o TorBox, el bloque **Nebula** aparecerá en **Cuentas Debrid** y el addon descargará automáticamente el catálogo de **Nebula Community (`nebula.sarl`)** en segundo plano, manteniéndolo actualizado cada 2 horas.
   - *(Opcional)* Si quieres descargar el catálogo al instante sin esperar (o forzar el cambio desde el catálogo anterior), pulsa **Sincronizar catálogo ahora** dentro del apartado **Nebula**.
   - **Al buscar fuentes de una película o serie:** los enlaces de **Nebula Com** —con **audio doblado al español**— aparecerán **los primeros arriba del todo** destacados en **color azul cian** *(si actualizaste desde una versión previa, conservarás tu color anterior y puedes cambiarlo a `FF7DD3FC` en Ajustes → Resultados → Color de Nebula)*. Si tienes tanto AllDebrid como TorBox activos, intentará primero AllDebrid (desbloqueo instantáneo) y usará TorBox como respaldo automático.

> [!NOTE]
> **No necesitas instalar ningún addon externo de Nebula.** Red Light - Nebula Com gestiona el catálogo cifrado de `nebula.sarl`, la clave diaria firmada y la reproducción por AllDebrid o TorBox de forma totalmente autónoma.

---

## 💡 Exprime el addon al máximo: Consejos de uso (en español)

Dentro de **Red Light - Nebula Com → Herramientas → Consejos de uso** tienes **30 guías breves completamente traducidas al español** para sacar todo el partido al addon sin complicarte. Entre otras cosas, te explican paso a paso cómo:

- **Personalizar menús y crear Carpetas de accesos directos** (incluso carpetas aleatorias y **widgets dinámicos** para la pantalla de inicio de Kodi).
- **Filtrar resultados tras una búsqueda** (por calidad, proveedor o palabra clave) y elegir el **estilo y colores de resaltado** de las fuentes.
- **Activar la reproducción automática del siguiente episodio**, **Seguir viendo**, **saltar créditos / escenas post-créditos** y **reproducir episodios aleatorios**.
- **Usar Descubrir**, buscar en listas de Trakt/MDBList/Simkl y configurar **ordenaciones personalizadas**.
- **Hacer copias de seguridad (Importar y exportar)** para llevar tu configuración a otro dispositivo y usar las herramientas de **Limpiar caché y mantenimiento**.

> [!NOTE]
> Si en algún momento cambias el idioma del addon a **English**, los Consejos de uso se mostrarán automáticamente en su versión original en inglés.

---

## Paso 7 *(Opcional)* — Añadir más enlaces en Castellano con PeLis y Nebula Stremio / Palantir 3 (vía AIOStreams)

Si además del catálogo **Nebula Community (`nebula.sarl`)** integrado quieres tener todavía más enlaces en **Castellano (Español de España)**, puedes conectar **PeLis**, **Nebula Community para Stremio (`stremio.nebula.sarl`)** *(que además permite consultar la caché del antiguo **Palantir 3**)* o **ambos a la vez** usando **AIOStreams** (que ya viene integrado en Red Light - Nebula Com). Solo necesitas hacerlo **una vez** desde el móvil o el ordenador:

### Parte A — Conseguir los enlaces `manifest.json` que quieras añadir

#### 1. PeLis
1. Abre en el navegador: **https://pelis-addon.com/configure**
2. En **Tus servicios debrid**, elige tu servicio (por ejemplo **AllDebrid** o **TorBox**):
   - En AllDebrid, pulsa **Obtener la API key con un PIN** y aprueba el PIN en tu cuenta *(si te llega un correo de confirmación de AllDebrid, acéptalo)*.
3. *(Opcional)* Marca las resoluciones que quieras ver (4K, 1080p, 720p...) y deja el resto como está.
4. Baja y pulsa el botón **Generar addon**.
5. **Copia la dirección del manifest** que te genera (empieza por `https://pelis-addon.com/.../manifest.json`) y guárdala.

#### 2. Nebula Community para Stremio *(añade consulta a la caché de Palantir 3)*
1. Abre en el navegador: **https://stremio.nebula.sarl/**
2. En **Proveedor Debrid**, elige **AllDebrid**, **TorBox** o **Ambos**, e introduce tu clave API *(o pulsa **Vincular con PIN** en AllDebrid / **Vincular con código** en TorBox)*.
3. Pulsa **Continuar** *(y completa la verificación rápida si aparece)*.
4. En la pantalla de resultado, despliega **Instalar en otra cuenta o editar claves** y pulsa **Copiar manifest** para copiar tu dirección `manifest.json` personal (empieza por `https://stremio.nebula.sarl/...`) y guárdala.

### Parte B — Meter tus addons dentro de AIOStreams
1. Abre en el navegador una instancia pública de AIOStreams compatible con Red Light, por ejemplo **Kuu**:  
   **https://aiostreams.stremio.ru**  
   *(Alternativas si Kuu estuviera caída: **Viren** `https://aiostreams.viren070.me`, **Yeb** `https://aiostreams.fortheweak.cloud` o **Midnight** `https://aiostreamsfortheweebsstable.midnightignite.me`).*
2. Pulsa el botón morado **Configure** *(si ya tenías un perfil creado en AIOStreams, pulsa **Sign in** arriba a la derecha con tu UUID y contraseña para añadir el nuevo addon sin crear otro perfil)*.
3. En el menú izquierdo entra en **Addons**.
4. A la derecha, en la fila *«Using an addon that isn't in the Marketplace?»*, pulsa el botón **`🔗 Add by URL`**.
5. Pega la dirección `manifest.json` de **PeLis** y/o repite el paso **`🔗 Add by URL`** con la dirección `manifest.json` de **Nebula (`stremio.nebula.sarl`)** para añadirlos a *My Addons*.
6. Cuando ya aparezcan en tu lista, pulsa **Create** *(o **Save** si estabas editando un perfil existente)* arriba a la derecha.
7. Si es un perfil nuevo, inventa una **contraseña** fácil de recordar y confirma: AIOStreams creará tu perfil y te mostrará un código **UUID** largo (con guiones, tipo `a1b2c3d4-...`). **Apunta o copia ese UUID y tu contraseña.**

### Parte C — Conectar AIOStreams en Red Light - Nebula Com (en Kodi)
1. En Kodi, entra en **Red Light - Nebula Com** → **Herramientas → Ajustes: Red Light**.
2. En el menú izquierdo entra en **Fuentes directas** y baja hasta el bloque **AIOStreams**.
3. Rellena solo estos 4 campos:
   - **Activar:** encendido ✅
   - **Instancia:** elige la misma que usaste en la Parte B (por ejemplo **`Kuu`**).
   - **Usuario:** escribe o pega el **UUID** de AIOStreams.
   - **Contraseña:** escribe la contraseña que creaste en la Parte B.
4. *(Truco para no teclear el UUID largo en la TV)*: puedes usar la app **Kore** o **Yatse** en el móvil (o la interfaz web de Kodi) para copiar y pegar el UUID directamente.

> [!TIP]
> A partir de ese momento, cuando busques cualquier película o serie en **Red Light - Nebula Com**, primero saldrán los enlaces de **Nebula Community (`nebula.sarl`)** integrados y justo debajo los enlaces adicionales de **PeLis** y/o **Nebula Stremio (incluyendo caché de Palantir 3)** vía **AIOStreams**. Además, si en el futuro añades o quitas addons en tu perfil web de AIOStreams, el cambio se aplica al instante en todos los dispositivos donde tengas conectado ese UUID.

---

## 🎨 Repositorios adicionales opcionales (Subtítulos y Skins)

Además de **Red Light - Nebula Com**, dentro del mismo **`Red Light ES Repo`** tienes acceso directo a los **repositorios oficiales** de los complementos más recomendados *(van aparte y no son necesarios para usar Red Light)*:

1. Entra en **Add-ons → 📦 → Instalar desde repositorio → Red Light ES Repo → Repositorios de add-ons** *(también puedes instalar sus ZIP directamente desde la fuente `Red Light ES`)*.
2. Instala el repositorio oficial que quieras:
   - **Nimbus Plus (skin):** instala **`adamsbuilds`** → luego entra en *Instalar desde repositorio → adamsbuilds → Apariencia → Skin → Nimbus Plus*.
   - **Arctic Fuse 3 (skin):** instala **`jurialmunkey Alpha Repository`** → luego entra en *Instalar desde repositorio → jurialmunkey Alpha Repository → Apariencia → Skin → Arctic Fuse 3*.
   - **Subtítulos (`a4kSubtitles`):** instala **`a4kSubtitles Repository`** → luego entra en *Instalar desde repositorio → a4kSubtitles Repository → Subtítulos → a4kSubtitles*.

Así cada skin y addon de subtítulos se instala y se actualiza siempre directamente desde el repositorio oficial de su autor.

---

## ❓ Preguntas frecuentes

<details>
<summary><b>¿Cómo se actualiza el addon cuando el autor saca una versión nueva?</b></summary>

No tienes que hacer nada. Este repositorio revisa automáticamente las versiones oficiales de **Red Light**, aplica nuestra traducción al español, configura el catálogo de **Nebula Community (`nebula.sarl`)** con soporte **AllDebrid y TorBox**, verifica que todo funcione sin errores y publica la actualización para que **Kodi la instale sola**. Los repositorios de **Nimbus Plus**, **Arctic Fuse 3** y **a4kSubtitles** se actualizan además directamente desde sus autores oficiales.
</details>

<details>
<summary><b>Ya tenía Red Light o Red Light + Nebula instalado, ¿perderé mis cuentas o widgets?</b></summary>

No. Este mod mantiene el mismo identificador (`plugin.video.redlight`), por lo que conserva intactas todas tus cuentas Debrid, Trakt/Simkl, AIOStreams, widgets y configuraciones previas, y cambia automáticamente el catálogo local de Nebula al de `nebula.sarl`.
</details>

<details>
<summary><b>¿Puedo volver al idioma inglés en cualquier momento?</b></summary>

Sí: entra en **Ajustes → Contenido → General → Idioma de la interfaz del addon** y selecciona **English**. El cambio es inmediato.
</details>

<details>
<summary><b>No me aparecen fuentes de Nebula Com al buscar una película o serie</b></summary>

Comprueba estos 3 puntos en **Ajustes → Cuentas Debrid**:
1. Que **AllDebrid** o **TorBox** esté **Activado** y **Autorizado**.
2. Que dentro de **Nebula**, **Activar Nebula** esté encendido.
3. Pulsa **Sincronizar catálogo ahora** para asegurarte de que la base de datos local de `nebula.sarl` ya se ha descargado.
</details>

---

## 🙏 Agradecimientos / Acknowledgments

🇪🇸 **Español:**  
Todo el mérito y reconocimiento por el desarrollo y mantenimiento de **Red Light** corresponde íntegramente a su autor original, **The Red Wizard**, y el mantenimiento del catálogo **Nebula Community (`nebula.sarl`)** corresponde a la comunidad de **Nebula Community**. Este repositorio se limita a añadir una capa de traducción al español y la integración con el catálogo comunitario sobre las versiones oficiales de Red Light. ¡Muchísimas gracias por vuestro increíble trabajo!

🇬🇧 **English:**  
All credit and gratitude for creating, maintaining, and developing **Red Light** belong entirely to its original author, **The Red Wizard**, and credit for the **Nebula Community (`nebula.sarl`)** catalog belongs to the **Nebula Community** team. This repository simply provides an automated Spanish translation layer and community catalog integration on top of official Red Light releases. Huge thanks for your amazing work and dedication!

- **Red Light — Repositorio oficial / Official Kodi Repository:** https://repo.redwizard.xyz/
- **Red Light — GitHub oficial / Official GitHub:** https://github.com/The-Red-Wizard/TheRedWizard
- **Nebula Community:** https://stremio.nebula.sarl/ · https://docs.nebula.sarl/

---

<details>
<summary><b>🔧 Información técnica para el administrador del repositorio</b></summary>

- **Workflow automático:** [`.github/workflows/sync-redlight-es.yml`](.github/workflows/sync-redlight-es.yml) (se ejecuta una vez al día o manualmente desde **Actions → Sync Red Light ES → Run workflow**).
- **Traducción automática de futuras opciones nuevas:** gestionada mediante el secreto `GEMINI_API_KEY` en *Settings → Secrets and variables → Actions*. Las traducciones generadas se guardan automáticamente en `scripts/translations/*.json`.
- **Seguridad ante cambios grandes:** antes de publicar se compilan todos los `.py` y se validan todos los `.xml` junto con el bootstrap de `nebula.sarl`. Si un refactor del autor rompe un enganche, el workflow se detiene sin publicar nada roto y abre un Issue automáticamente.
</details>
