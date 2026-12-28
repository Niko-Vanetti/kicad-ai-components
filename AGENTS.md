# Para la IA que trabaje aquí

Antes de crear o cambiar una pieza lee [ORGANIZACION.md](ORGANIZACION.md): dice qué archivos lleva cada carpeta, cómo se
llaman y cómo se comprueban.

- No edites a mano `parts/`, `kicad/`, `familias/` ni `index.json`: los genera la CI a partir de `componentes/`.
- Antes de proponer un cambio, `python tools/carpetas.py` tiene que decir que todas las carpetas son correctas.
- Este repositorio es público: ni rutas de un equipo, ni correos, ni claves.
- Trabaja en una rama y abre un pull request. No subas directo a `main`.
- Para modelar una pieza en 3D sigue la skill [componentes-electronicos](.agents/skills/componentes-electronicos/SKILL.md): kit de
  piezas, plantillas y comprobador visual.
