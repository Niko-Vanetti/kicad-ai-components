## Pieza

- Número de parte y fabricante:
- Familia:
- Datasheet (dirección y revisión):
- ¿Deriva de otra pieza? (`id`):

## Si lleva 3D

- [ ] `python tools/carpetas.py` dice que la carpeta es correcta
- [ ] He puesto `3D/vista.jpg` al lado de una foto de la pieza real y coinciden
- [ ] El orden de los pines sale de la tabla del fabricante
- [ ] El modelo es mío: no sale de GrabCAD, SnapEDA ni del STEP del fabricante

## Si lleva simulación

- [ ] Cada valor tiene su página del datasheet en `sources`
- [ ] Enlaza símbolo y footprint que ya existen en KiCad (no crea nuevos)
- [ ] No incluye el PDF ni modelos SPICE del fabricante
- [ ] `python tools/validate.py --simular` pasa en local o en la CI

## Medidas (solo para el estado `medido`)

Montaje, instrumento y archivo con las medidas.
