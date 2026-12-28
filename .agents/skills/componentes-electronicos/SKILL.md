---
name: componentes-electronicos
description: Crea o rehace una pieza de componentes/ con su modelo 3D (GLB) hecho por código, su ficha con fuentes y su forma de montaje, compartiendo origen, ejes y nombres de pin. Úsala cuando te pidan modelar, mejorar o revisar una placa, sensor, servo, motor, batería, driver, pantalla, conector o módulo.
---

# Componentes electrónicos

Una pieza de calidad se reconoce a un palmo y se conecta sin sorpresas. **El formato lo manda [ORGANIZACION.md](../../../ORGANIZACION.md)**: léelo entero antes. Esta skill enseña a hacer el modelo y a no equivocarse. Si las dos dicen cosas distintas, vale ORGANIZACION.md.

## Reglas que no se negocian
1. **Nunca inventes una cifra ni una dirección web.** `source` solo si leíste la cifra en esa página. Lo típico o estimado lleva `"assumed": true`.
2. **Milímetros y `+Z` arriba.** Nada descargado, sin marcas ni logotipos. Sí va la serigrafía útil: pines, polaridades, `TX`/`RX`, y el número en un chip.
3. **Mismo origen, mismos ejes y mismos nombres de pin** en la ficha, el modelo y `forma.forge`.
4. **Reutiliza `scripts/kit-electronica.mjs`**: placas, pistas, tiras de pines, chips, bornas, etiquetas. No copies sus funciones.
5. **Sin evidencia no está hecho.** Mira las láminas en cada vuelta: tres como mínimo, cuatro en una placa.

## Preparar
Hace falta Node 20 o posterior, Python 3.10 o posterior y Chrome. Una sola vez, en la raíz del repositorio:
```
npm install
```

## Orden de trabajo
Se trabaja en `trabajo/ID/`, que git no guarda, y al final se copia a `componentes/<clase>/<pieza>/`. Todas las órdenes van desde la raíz.

1. **Mira la pieza de verdad antes que nada**: varias fotos y un plano acotado de esa pieza exacta. Reúne medidas, peso, tensiones y la tabla de pines. Si dos hojas no coinciden, usa la cifra prudente y escribe la otra en `figures`.
2. **Fija el origen, los ejes, los pines y los agujeros** antes de modelar.
3. **Escribe `trabajo/ID/ficha.json`** desde `plantillas/ficha-modelo.json`. Es el contrato del modelo: nodos, sitio de cada pin, límites y pesos. No es la ficha electrónica.
4. **Escribe `trabajo/ID/modelo.mjs`** con el kit. Parte de la pieza que más se parezca: copia la `fuente/` de otra carpeta a `trabajo/ID/`. Los criterios de biseles, materiales y triángulos están en [references/estetica.md](references/estetica.md).
5. **Genera y mira**, las veces que haga falta:
   ```
   node trabajo/ID/modelo.mjs
   node .agents/skills/componentes-electronicos/scripts/ver-componente.mjs trabajo/ID/modelo.glb
   ```
   Dice `CUMPLE` o qué falla, y deja `vistas.jpg` y `detalle.jpg`. Ábrelas y contesta las 12 preguntas de [references/errores-y-critica.md](references/errores-y-critica.md). Si hay `textura.py`, ejecútalo antes (necesita Pillow).
6. **Escribe la ficha electrónica** en `componentes/<clase>/<pieza>/ficha.json`, desde `plantillas/ficha-<kind>.json`. Ayuda en [references/electronica.md](references/electronica.md). Los números de las plantillas son de ejemplo: cámbialos todos.
7. **Si se atornilla o se aloja**, añade `forma.forge`: [references/montaje.md](references/montaje.md).
8. **Empaqueta el modelo**, que lo deja en la mitad de peso:
   ```
   node .agents/skills/componentes-electronicos/scripts/empaquetar.mjs trabajo/ID/modelo.glb componentes/<clase>/<pieza>/modelo.glb
   ```
9. **Copia lo demás** a la carpeta de la pieza: `vistas.jpg` como `vista.jpg` (hasta 400 kB), `NOTAS.md`, y en `fuente/` el `modelo.mjs`, el `ficha.json` del paso 3 y `textura.py` si lo hay.
10. **Comprueba**: `python tools/carpetas.py componentes/<clase>/<pieza>`.

## Antes de entregar
- [ ] La lámina, al lado de la foto y del plano **de esa pieza exacta**: cada elemento en su sitio. `CUMPLE` solo dice que modelo y ficha casan entre sí, no que se parezcan a la de verdad.
- [ ] El orden de los pines sale de la tabla del fabricante, contado desde el conector, y no de una placa parecida. Si no la encontré, lo digo en `NOTAS.md`.
- [ ] `size` es el cuerpo como lo da la hoja. Las orejas y los cables van en nodos aparte.
- [ ] Sin piezas flotando, caras del revés, superficies que parpadeen ni rótulos tapados.
- [ ] Cero marcas, y cero cifras o direcciones inventadas o copiadas de la plantilla.
- [ ] `NOTAS.md` corto y franco: qué es oficial, qué es estimado y qué quedó más flojo.
