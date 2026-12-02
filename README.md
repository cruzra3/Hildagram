# Hildagram

**Aplicación de galería multimedia inspirada visualmente en Instagram, desarrollada en Python y Streamlit.** Interfaz en español, adaptable a computadora y teléfono, con miniaturas generadas automáticamente y almacenamiento local persistente.

## 1. Funciones disponibles

| Función | Computadora | Celular |
| --- | --- | --- |
| Ver el feed cronológico | Sí | Sí |
| Explorar miniaturas de fotos y videos | Sí | Sí |
| Buscar por título y descripción | Sí | Sí |
| Reproducir video y ver fotografía | Sí | Sí |
| Abrir y compartir la URL de una publicación | Sí | Sí |
| Leer y escribir comentarios | Sí | Sí |
| Subir fotos sin iniciar sesión | Sí | Sí |

**Se omiten expresamente:** Tendencias, Suscripciones, Ver más tarde, Me gusta, Mis videos y Mis fotos. No se implementan seguidores, cuentas de visitantes, notificaciones ni mensajería privada. La interfaz se inspira en la distribución de Instagram, pero **no** utiliza la API, las marcas, el servicio ni el backend de Instagram.

Los videos y las fotos tienen **título, descripción y fecha** como únicos metadatos editoriales visibles. Los identificadores, nombres y rutas de archivo son campos técnicos internos necesarios para su funcionamiento.

## 2. Instalación (Windows, macOS y Linux)

Requisitos: **Python 3.11 o superior**, conexión a Internet para instalar dependencias y espacio disponible para la biblioteca.

Abre una terminal dentro de la carpeta `Hildagram`.

**Windows (PowerShell):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Si PowerShell no permite activar el entorno virtual, puedes omitir la activación usando `.venv\Scripts\python.exe -m pip install -r requirements.txt` y `.venv\Scripts\python.exe -m streamlit run app.py`.

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Al ejecutar el comando desde `Hildagram`, Streamlit abre la app automáticamente en el navegador predeterminado porque `.streamlit/config.toml` define `headless = false` en la sección `[server]`. Si no se abre una pestaña, usa la dirección que aparece en la terminal, normalmente **http://localhost:8501**.

## 3. Acceso desde el celular

1. Ejecuta Hildagram en la computadora, dentro de la misma red Wi-Fi del celular:

   ```bash
   python -m streamlit run app.py --server.address 0.0.0.0
   ```

2. Averigua la dirección IP local de la computadora (por ejemplo, con `ipconfig` en Windows o `ip addr` en Linux).
3. Desde el teléfono, abre `http://IP-DE-TU-COMPUTADORA:8501`, sustituyendo el texto por esa IP real. Permite el puerto 8501 en el cortafuegos si fuera necesario.
4. El teléfono mostrará **Inicio, Explorar, Buscar y Subir**. Se pueden reproducir fotos y videos y usar los comentarios.

Si deseas acceso **desde Internet**, instala la aplicación en un servidor propio con **HTTPS y almacenamiento persistente**. No publiques directamente un puerto sin HTTPS, controles de red y medidas de seguridad adecuadas.

## 4. Uso de la galería

**Publicar:** abre **Subir** desde una computadora o un celular, elige una foto, escribe el título, la descripción opcional y la fecha, y pulsa **Publicar**. Cualquier visitante con acceso a la app puede publicar. La foto aparece de inmediato en la galería, con una miniatura y una ficha en SQLite. Los videos existentes siguen disponibles para reproducir.

**Explorar:** entra a **Explorar** para ver una cuadrícula de miniaturas. Cada una abre la publicación completa. Usa **Anterior** y **Siguiente** para colecciones grandes. **Buscar** encuentra coincidencias en títulos y descripciones, con filtros por tipo.

**Feed:** en **Inicio** utiliza las burbujas **Todo, Fotos y Videos** para filtrar. Pulsa **Ver más publicaciones** para seguir cargando el feed.

## 5. Estructura del proyecto

```text
Hildagram/
├── app.py                         # Inicio Streamlit y despacho de páginas
├── requirements.txt              # Dependencias de Python
├── .streamlit/config.toml         # Límite de subida y tema
├── assets/
│   ├── styles.css                 # Frontend CSS por bloques comentados
│   └── device.js                  # Detección adicional de móvil
├── hildagram/
│   ├── config.py                  # Configuración central
│   ├── frontend/
│   │   ├── navigation.py          # Navegación izquierda/inferior
│   │   ├── components.py          # Componentes del feed
│   │   └── pages.py               # Inicio, explorar, buscar, subir
│   ├── backend/
│   │   ├── device.py               # Detección para adaptar el feed
│   │   └── service.py              # Reglas de negocio y CRUD
│   ├── media/
│   │   ├── storage.py              # Almacenamiento y eliminación segura
│   │   └── thumbnails.py           # Procesamiento de foto/video con FFmpeg
│   └── data/
│       └── database.py             # SQLite, consultas y comentarios
├── data/
│   └── hildagram.db                # Se crea automáticamente
├── media/
│   ├── photos/                     # Fotografías originales
│   ├── videos/                     # Videos convertidos a .mp4
│   ├── thumbnails/                 # Vistas previas .webp
│   └── .trash/                     # Papelera transaccional de recuperación
└── tests/test_core.py              # Pruebas de datos y archivos multimedia
```

Las carpetas persistentes existen desde el primer inicio. Los archivos de producción dentro de `data/` y `media/` están excluidos de Git, para evitar publicarlos accidentalmente.

## 6. Configuración, límites y persistencia

- **Formatos de subida:** JPG, PNG y WebP.
- **Tamaño máximo:** 20 MiB por foto, definido también en `.streamlit/config.toml`.
- **Máximo editorial:** título de 140 caracteres y descripción de 2,000 caracteres.
- **Miniaturas:** WebP cuadrado de 480 × 480 píxeles. En video se extrae un fotograma automáticamente.
- **Conversión:** FFmpeg incluido en `imageio-ffmpeg`, por lo que no hace falta instalar FFmpeg manualmente en plataformas compatibles. Procesar videos largos consume CPU y espacio temporal.
- **Base de datos:** SQLite local; los videos/fotos no se almacenan dentro de la base, sino en el repositorio `media/`.
- **Orden:** fecha de publicación, descendente; ante fechas iguales, orden de creación.
- **Eliminación:** archivos movidos temporalmente a `.trash/`, registro borrado y archivos purgados. En caso de interrupción, el siguiente arranque restaura los archivos si la ficha SQL aún existe o los limpia si el borrado ya concluyó.

Para **copias de seguridad**, detén la aplicación y copia **juntos** los directorios `data/` y `media/`. Restaurar solo uno de ellos dejaría entradas sin archivos o archivos sin entradas.

**Importante para despliegues:** si usas Streamlit Community Cloud u otro alojamiento con sistema de archivos efímero, la base SQLite y los archivos pueden perderse al reiniciar o reconstruir el servicio. Usa un servidor con disco/volumen persistente o adapta la capa de datos a PostgreSQL y la de media a un almacenamiento de objetos para producción.

## 7. Pruebas

Las pruebas comprueban creación, edición, búsqueda, comentarios, miniaturas, conversión de video, borrado, recuperación después de una interrupción y validaciones de seguridad. Instala `pytest` si deseas ejecutarlas:

```bash
python -m pip install pytest
python -m pytest -q
```

En una ventana privada y desde un celular, abre **Subir**, publica una foto y verifica que aparezca en **Inicio** y **Explorar**. Prueba también un archivo inválido y abre un video existente.

## 8. Nota sobre la experiencia Instagram

Se sigue la **distribución visual** de la captura aportada: navegación izquierda en escritorio, navegación inferior en celular, burbujas circulares, feed central de publicaciones y panel informativo derecho. Es una aplicación funcional para una colección propia, **no una reproducción completa** de la red social de Instagram. Algunas funciones sociales están fuera del alcance solicitado y no se incluyen.

El proyecto emplea encabezados `BLOQUE` y comentarios de propósito antes de secciones relacionadas en Python, CSS, JavaScript y configuración. Las capas frontend, backend, media y data están separadas para permitir mantenimiento.
