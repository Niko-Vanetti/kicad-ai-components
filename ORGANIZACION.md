# Cómo se organiza cada componente

Cada pieza es **una carpeta con su nombre** dentro de `Components/`, y dentro cada cosa va en la suya. Esta guía sirve para una
persona o para una IA. `python tools/carpetas.py` dice si una carpeta la cumple; la CI hace la misma comprobación.

```
Components/MG90S/
  ficha.json              la escribes tú     qué es, medidas, pines, cifras y de dónde sale cada una
  3D/
    modelo.glb            tú                 el 3D, con colores y texturas
    vista.jpg             tú                 la lámina para verlo sin abrirlo
    NOTAS.md              tú                 qué es oficial, qué es estimado y qué quedó flojo
    forma.forge           tú, si se atornilla  la forma de montaje de Agent3D
    fuente/               tú, recomendado    el código con el que se hizo el modelo
    <pieza>.wrl           la CI              el cuerpo 3D de un chip, sacado de sus medidas
  Sim/
    simulacion.json       KiCad AI           el modelo SPICE de un chip o semiconductor, con sus pruebas
    <pieza>.lib           la CI              ese modelo, listo para ngspice
    datos.json            la CI              en las demás piezas, las cifras de la ficha que usa la simulación
  Symbol/<pieza>.kicad_sym     la CI         si KiCad no trae el símbolo
  Footprint/<pieza>.kicad_mod  la CI         si KiCad no trae la huella
  Datasheet/README.md          la CI         los enlaces a las hojas de datos; los PDF no se copian
```

No van más archivos ni otros nombres. Cada carpeta lleva al menos `3D/modelo.glb` o `Sim/simulacion.json`. Lo que pone «la CI»
se genera solo al entrar en `main`: no lo escribas ni lo corrijas a mano.

## Subir una pieza, paso a paso

1. `git clone https://github.com/Niko-Vanetti/kicad-ai-components`, entra en la carpeta y crea una rama: `git switch -c mi-pieza`.
2. Pon tus archivos en `Components/<PIEZA>/` como en el dibujo de arriba.
3. `python tools/carpetas.py`. Solo necesita Python 3.10 o posterior. Corrige lo que diga hasta que todas sean correctas.
4. [Compara el modelo con la pieza real](#antes-de-darlo-por-bueno). Eso no lo sabe hacer el programa.
5. `git add Components`, commit, `git push -u origin mi-pieza` y abre un pull request. Mejor uno por grupo de piezas que uno enorme.
6. La CI repite la comprobación. Si pasa, lo mira una persona antes de entrar.

KiCad AI sube solo las simulaciones que crea, sin cuenta de GitHub: ver [servidor/](servidor/README.md).

**Si vienes de Agent3D**, los pasos 2 y 3 los hace un programa. Copia cada archivo a su sitio y dice qué le falta a cada pieza:

```
python tools/desde_agent3d.py RUTA_DE_AGENT3D --autor TU_USUARIO_DE_GITHUB [TIPO ...]
```

Se puede repetir. Conserva `manufacturer`, `mpn`, `aliases`, `kicad` y `contains` si ya los corregiste aquí. La lámina se genera
allí con `node modelos/ver-componente.mjs modelos/componentes/ID/modelo.glb`.

**Si tienes algo con las rutas de antes** (`componentes/<clase>/<pieza>/`), `python tools/carpetas.py --convertir` lo pasa a su
sitio. Si llega así en un pull request, la CI lo convierte al entrar.

## Cómo se llama la carpeta

Como el número de parte de la ficha (`mpn`), escrito como lo escribe el fabricante: `LM317`, `ESP32-S3-WROOM-1`, `HC-SR04`.

- Solo letras sin acentos, números, guiones y puntos. Lo demás se cambia por un guion: «Módulo L298N» es `Modulo-L298N`.
- En una placa cuyo número no dice nada se usa su nombre: la A000066 es `Arduino-Uno-R3`.
- Si dos fabricantes usan el mismo número, la segunda lleva el suyo detrás: `LM317-STMicroelectronics`.
- Dos carpetas no pueden diferenciarse solo en las mayúsculas: en Windows serían la misma.

La clase (placa, sensor, motor…) no es una carpeta. La dice el `kind` de la ficha, y sale en la tabla del README:

| `kind` | Clase | Ejemplos |
|---|---|---|
| `board` | placas | Arduino Uno, ESP32-S3-DevKitC-1 |
| `module` | modulos | ESP32-S3-WROOM-1, nRF24L01 |
| `chip` | chips | DRV8145, L298N, ATmega328P |
| `sensor` | sensores | HC-SR04, MPU-6050 |
| `motor`, `servo` | motores | motor 130, brushless, MG90S |
| `driver`, `esc` | drivers | módulo L298N, ESC 4 en 1 |
| `battery`, `supply` | alimentacion | portapilas, LiPo, regulador montado |
| `lcd`, `display` | pantallas | LCD1602, OLED |
| `connector` | conectores | borneras, USB-C, JST |
| `switch` | interruptores | pulsadores, palancas |
| `semiconductor` | semiconductores | MOSFET, diodos, LED |
| `passive` | pasivos | resistencias, condensadores, bobinas |
| `mechanical` | mecanica | ruedas, separadores, carcasas |

**Un chip, su módulo y su placa son tres piezas**: `ESP32-S3`, `ESP32-S3-WROOM-1` y `ESP32-S3-DevKitC-1`. Cada una tiene sus pines
y sus medidas. La placa dice lo que lleva montado con `"contains": ["ESP32-S3-WROOM-1"]`, cuando esa carpeta ya exista.

Los colores, las marcas de vendedor o el largo de los pines no abren otra carpeta. Los otros nombres de la misma pieza van en
`aliases`. Si cambian los pines o las medidas, sí es otra pieza.

## `ficha.json`

```json
{
 "name": "Sensor de distancia HC-SR04",
 "kind": "sensor",
 "manufacturer": "Genérico",
 "mpn": "HC-SR04",
 "aliases": ["HCSR04"],
 "about": "Mide distancia con ultrasonidos. Origen en el centro de la placa, en su cara trasera; las cápsulas miran a +Z y los pines salen hacia -Y.",
 "size": [45, 26, 16.1],
 "mass_g": 9,
 "pins": {
  "VCC":  {"role": "power", "min": 4.5, "max": 5.5, "at": [-3.81, -16, -1.27]},
  "TRIG": {"role": "signal", "at": [-1.27, -16, -1.27]},
  "ECHO": {"role": "data", "at": [1.27, -16, -1.27]},
  "GND":  {"role": "ground", "at": [3.81, -16, -1.27]}
 },
 "sensor": {"device": "ultrasonic", "idle_mA": 15, "reach_mm": 4000, "half_deg": 15},
 "figures": [
  {"what": "Alcance y precisión", "value": "de 2 a 400 cm, 3 mm", "source": "https://www-users.cs.york.ac.uk/~mjf/roach/Datasheets/HCSR04_Manual.pdf"},
  {"what": "Peso", "value": "9 g", "assumed": true}
 ],
 "license": "CC-BY-NC-SA-4.0",
 "author": "usuario-de-github"
}
```

| Campo | Qué es |
|---|---|
| `name`, `about` | Nombre visible, y qué es en dos o tres frases con el origen y los ejes |
| `manufacturer`, `mpn` | Fabricante y número de parte exacto. En módulos sin marca, `Genérico` y su nombre habitual |
| `aliases` | Otros nombres con los que se busca |
| `size` | El cuerpo en milímetros `[x, y, z]`, como lo da la hoja |
| `mass_g` | Lo que pesa entero |
| `pins` | Uno por pin, con su nombre de la serigrafía o de la hoja |
| `joined` | Pines unidos por dentro: `[["GND", "GND2"]]` |
| `props` | Lo que el usuario puede ajustar, con `default`, `min`, `max`, `unit` y `text` |
| `contains` | Otras carpetas de aquí que esta pieza lleva montadas |
| `kicad` | Con qué símbolo y qué huella de KiCad va. Está explicado más abajo |
| `figures` | De dónde sale cada cifra |
| `license`, `author` | Siempre `CC-BY-NC-SA-4.0`, y el usuario de GitHub de quien la hizo |

Se admiten los demás campos de Agent3D (`rest`, `exit`…).

**Pines.** `at` es la punta donde se conecta, en milímetros y en los mismos ejes que el modelo. `role` es uno de estos:

| `role` | Para qué | Lleva además |
|---|---|---|
| `power` | Entrada de alimentación | `min` y `max` en voltios |
| `source` | Da tensión | `volts` (en las baterías no: sale de sus celdas) |
| `ground` | Masa | |
| `gpio` | Pin de un microcontrolador | `bus: "sda"` o `"scl"` si es su I2C habitual |
| `signal` | Entrada de señal | |
| `data`, `output` | Salida de datos, salida de potencia | |
| `bus` | I2C, SPI y parecidos | `bus` |
| `motor` | Terminal de un motor | |
| `passive` | Terminal sin polaridad ni sentido | |
| `none` | No conectado, o de uso interno | |

**Cifras.** Cada dato que alguien vaya a usar en un cálculo aparece en `figures`. Si leíste la cifra en una página, pon
`source` con su dirección. Si es típica, estimada o recordada, pon `"assumed": true`. Una fuente inventada es peor que un
«supuesto».

## Los datos para simular

Hay dos caminos según la pieza.

**Un chip o un semiconductor** lleva `Sim/simulacion.json`: el modelo SPICE sacado de su hoja de datos, con pruebas que se repiten en
ngspice. Lo crea la IA de KiCad AI y llega solo. **No hace falta que lo escribas para subir el 3D.** Si la carpeta del chip ya
existe, añade ahí el modelo y las líneas que falten en la ficha. Para corregir una simulación, cambia el archivo y sube su
`version`.

**Lo demás** se simula con un bloque en la ficha, llamado igual que su `kind`. La CI lo copia, con los pines y los ajustes, a
`Sim/datos.json`:

| `kind` | Obligatorio | Si se sabe |
|---|---|---|
| `board` | `"board": "esp32:esp32:esp32s3"`, el nombre con el que compila Arduino | |
| `servo` | `travel_deg`, `volts`, `torque_Nm`, `deg_per_s`, `stall_mA`; los tres del medio con dos valores, a la tensión baja y a la alta | `idle_mA`, `dead_us`, `silence_ms` |
| `motor` | `volts`, `rpm`, `idle_mA`, `stall_mA` | `load_mA`, `load_rpm`, `inertia_gcm2`. Brushless: `"type": "bldc"`, `kv`, `poles` |
| `esc` | `outputs` (cuántos motores), `max_mA` (por motor), `protocols`: `["pwm", "oneshot125", "dshot300"]` | `cells`: `[2, 6]` |
| `battery` | `count`, `configs`, `cells` | |
| `driver` | `supply`, `bridges`, `max_mA` | `drop_V`, `high_ohms`, `low_ohms`, `idle_mA` |
| `sensor` | `device`: qué mide | `idle_mA`, alcance, ángulos y tiempos |
| `lcd` | `columns`, `rows` | `logic_mA`, `light_mA` |

Los nombres son los de Agent3D. Un motor de tres cables es `bldc` y se conecta a un ESC.

## `3D/modelo.glb`

Se usa en la simulación 3D al lado de placas reales, así que tiene que parecerse a la pieza y encajar al milímetro.

**Medidas y ejes**
- Unidades en milímetros y **+Z hacia arriba**, como hace Agent3D. (Es distinto de lo habitual en glTF, que es metros y +Y.)
- El origen, donde diga `about`. En una placa, el centro de la cara de abajo.
- Mismo origen, mismos ejes y mismos nombres de pin en `modelo.glb`, `ficha.json` y `forma.forge`.

**Nodos**
- `body`: el cuerpo.
- `pin_NOMBRE`: un nodo vacío en la punta de cada pin, a menos de 0,5 mm del `at` de la ficha.
- Lo que se mueve, en su propio nodo: `eje` en motores y servos, `brazo` en un servo.
- Lo que se enciende, con un material de nombre propio: `led_on`, `led_l`.
- Los nodos con malla no van girados. Gira la malla.

**Aspecto**
- Colores y materiales reales: metal que parezca metal, plástico mate, máscara de soldadura con su brillo.
- Se lee la serigrafía útil: nombres de pin, polaridad, `TX`/`RX`. En un chip, su número.
- Bordes con un bisel pequeño. Un cubo perfecto parece falso.
- Sin piezas flotando, caras del revés ni superficies que parpadeen.
- Sin logotipos ni marcas.

**Peso**
- Hasta 900 kB y 80 000 triángulos. En una mesa puede haber treinta piezas a la vez.
- Texturas dentro del archivo, en PNG o JPG.
- Se admite `KHR_mesh_quantization`, que es lo que deja `empaquetar.mjs`. No se admiten Draco ni Meshopt.

**De quién es**
- Hecho por ti o con tu código. Un modelo de GrabCAD, SnapEDA o el STEP del fabricante no se puede volver a publicar aquí.
- Los de otra persona solo entran si su licencia es CC0, y se dice en `NOTAS.md` con la dirección.

## Piezas que van soldadas en una PCB

Las borneras, los conectores, los pulsadores o los condensadores que en KiCad salen grises o sin 3D también caben. La ficha
dice qué huella mejora y qué pin es cada pad:

```json
"kicad": {
 "footprints": ["TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"],
 "pads": {"1": "1", "2": "2"},
 "offset_mm": [0, 0, 0],
 "turn_deg": 0
}
```

`offset_mm` y `turn_deg` (alrededor de Z, en sentido antihorario visto desde arriba) son lo que hay que mover y girar el modelo
para que caiga sobre la huella. Si lo haces con el origen de la huella, sobran. Copia el nombre exacto de la biblioteca de
KiCad.

Son las que más se repiten: con una bornera, un USB-C y un pulsador bien hechos mejoran casi todas las placas.

## Antes de darlo por bueno

`tools/carpetas.py` comprueba que ficha y modelo casen entre sí. **No sabe si se parecen a la pieza real.** Eso lo compruebas tú:

1. Pon `3D/vista.jpg` al lado de varias fotos de esa pieza exacta y del plano del fabricante. Cada elemento, en su sitio.
2. Compara el orden de los pines con la tabla del fabricante, contando desde el conector. No lo copies de una placa parecida.
3. Si no encontraste una medida o una tabla, dilo en `NOTAS.md`.

## Lo que no se toca

`parts/`, `familias/`, `index.json`, la tabla del README y todo lo que arriba pone «la CI». `parts/` es la copia de cada
`simulacion.json` que leen las versiones de KiCad AI ya instaladas. Para borrar una pieza con simulación, quita su carpeta y su
copia de `parts/`.

## Licencia y privacidad

Al subir una pieza la publicas con la licencia [CC-BY-NC-SA-4.0 y su permiso para diseños](LICENCIA.md): cualquiera puede usarla
y vender las placas que diseñe con ella, pero no vender la pieza; si la vuelve a publicar cita el origen.
Este repositorio es público: ni rutas de tu equipo, ni correos, ni claves. El comprobador busca las más corrientes.
