# Analizador de apuestas
Página de pronósticos que se calcula sola con GitHub Actions y se publica en GitHub Pages.

- **Actualizar ahora:** pestaña *Actions* → *Actualizar la página* → *Run workflow*.
- **Horario:** 8:17, 11:17, 14:17, 16:43, 18:23 y 22:47 (centro de México). GitHub puede tardar unos minutos más.
- **Si algo falla,** la página anterior se queda como estaba.
- La página pide contraseña: es el secreto `CLAVE` (Settings → Secrets and variables → Actions). Si lo cambias, usa *Run workflow* y todos escriben la nueva.
- `modelo/historial.bin` es el historial de parlays, cifrado con el secreto `HISTORIAL`. Ese no lo cambies; no borra los fallados.
- Las apuestas que registras se quedan en tu navegador, nunca aquí.

Ninguna apuesta es segura. Solo mayores de edad.
