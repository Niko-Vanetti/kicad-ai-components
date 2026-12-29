# Para la IA que trabaje aquí

Cada pieza vive en `Components/<PIEZA>/`: `ficha.json` en la raíz, todo lo del 3D en `3D/` y todo lo de la simulación en `Sim/`.
Antes de crear o cambiar una lee [ORGANIZACION.md](ORGANIZACION.md): dice qué archivos lleva, cómo se llaman, quién los escribe y
los pasos para subirla.

- No edites a mano `parts/`, `familias/`, `index.json`, la tabla del README, `Sim/datos.json`, `Sim/*.lib`, `Symbol/`,
  `Footprint/`, `3D/*.wrl` ni `Datasheet/`: los genera la CI.
- `componentes/<clase>/<pieza>/` es la ruta de antes. Si otra guía te la pide, usa la nueva, o conviértela con
  `python tools/carpetas.py --convertir`.
- Antes de proponer un cambio, `python tools/carpetas.py` tiene que decir que todas las carpetas son correctas.
- Este repositorio es público: ni rutas de un equipo, ni correos, ni claves.
- Trabaja en una rama y abre un pull request. No subas directo a `main`.
