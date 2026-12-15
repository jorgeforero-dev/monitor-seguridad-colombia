# Subir a GitHub y ver el mapa desde el celular

## 1. Subir el código
**GitHub Desktop:** File → Add Local Repository → elija la carpeta → Publish repository (público).

**Con git:**
```bash
git init
git add .
git commit -m "Observatorio Geografico de Seguridad Territorial Colombia"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/monitor-seguridad-colombia.git
git push -u origin main
```

## 2. Activar GitHub Pages (una sola vez)
1. En el repositorio: **Settings → Pages**.
2. En **Build and deployment → Source** elija **GitHub Actions**.
3. Vaya a la pestaña **Actions**, abra *Actualizar fuentes y publicar en GitHub Pages* y pulse **Run workflow**.
4. Al terminar (1–3 min) el enlace aparece en el job *publicar*: `https://TU_USUARIO.github.io/monitor-seguridad-colombia/`. Ábralo desde el celular.

Desde ahí se actualiza solo cada 2 horas.

## 3. Servidor con API (opcional)
Render: **New + → Blueprint** y elija el repositorio. `render.yaml` genera una `MONITOR_API_KEY` (cópiela desde el panel de Render; la interfaz la pedirá al usar los botones de escritura). Ver advertencias de disco efímero en el README.
