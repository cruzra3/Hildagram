# Descargar y Ejecutar Hildagram en otra computadora

Guía para **macOS y Linux**. Necesitas Internet para clonar e instalar dependencias.
No se encontró un remoto Git local para confirmar la URL. Sustituye TU_USUARIO
por el dueño real del repositorio y verifica el enlace antes de clonar. Si el código
aún no está en GitHub, primero debe subirse; esta guía no crea el repositorio remoto.

1. **Comprueba Git y Python.** Abre una terminal:

   ```bash
   git --version
   python3 --version
   ```

   Deben aparecer versiones. Usa Python 3.11 o superior. Si falta una herramienta,
   instálala antes de continuar.

2. **Elige dónde guardar el proyecto.** Por ejemplo:

   ```bash
   cd ~/Documents
   ```

   La carpeta debe existir. No uses una ubicación donde ya haya otra carpeta Hildagram.

3. **Descarga el proyecto y entra en su carpeta.**

   ```bash
   git clone https://github.com/TU_USUARIO/Hildagram.git
   cd Hildagram
   ```

   Si es privado, necesitas acceso. Para autenticación HTTPS usa un token cuando
   solicite contraseña, no la contraseña de GitHub. No incluyas tokens en la URL
   ni en archivos. Los pasos siguientes se ejecutan dentro de Hildagram.

4. **Crea un entorno virtual nuevo.**

   ```bash
   python3 -m venv .venv
   ```

   No copies el entorno del equipo anterior. Los comandos usan directamente su
   Python, sin tener que activarlo. Este entorno está excluido por el .gitignore
   actual del proyecto.

5. **Instala las bibliotecas.**

   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   ```

   Espera a que termine sin errores. No uses --break-system-packages. Si falla,
   guarda el mensaje y resuelve ese paso antes de continuar.

6. **Ejecuta las pruebas automáticas.**

   ```bash
   .venv/bin/python -m pip install pytest
   .venv/bin/python -m pytest -q
   ```

   Deben terminar sin fallos. Estas pruebas comprueban código; no sustituyen
   revisar la aplicación en el navegador. Esta guía se preparó revisando el
   proyecto local, sin instalarlo ni ejecutar sus pruebas en otra computadora.

7. **Restaura tu galería, si tienes una copia.** Detén Hildagram en ambos equipos.
   Copia la base `data/hildagram.db` junto con la carpeta `media/`, que incluye
   originales y miniaturas. Respalda el destino antes de reemplazar los archivos.

8. **Inicia y comprueba la aplicación.**

   ```bash
   .venv/bin/python -m streamlit run app.py
   ```

   Streamlit abre la app automáticamente en el navegador predeterminado.
   Si no se abre una pestaña, usa la dirección que aparece en la terminal,
   normalmente http://localhost:8501.
   Deja abierta la terminal. Entra en **Subir** desde una computadora o un celular y publica una foto pequeña sin iniciar sesión. Comprueba Inicio y Explorar. Si restauraste datos, revisa también un video anterior.

9. **Detén y vuelve a abrir la app.** Pulsa Ctrl+C en la terminal para detenerla.
   Otro día entra en la carpeta Hildagram y repite el comando del paso 8. No hace
   falta crear el entorno ni instalar las bibliotecas cada vez.

La galería se guarda fuera del repositorio. imageio-ffmpeg proporciona FFmpeg en plataformas compatibles; si las pruebas de video fallan, revisa ese mensaje antes de continuar.
Clonar descarga código e historial, no los archivos ignorados. Trasladar datos es
un paso separado y privado. Esta guía ejecuta la aplicación localmente; no la
publica en Internet.
