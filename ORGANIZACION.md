# Cómo se organiza cada componente

Una pieza es **una carpeta con todo dentro**: los datos, el 3D y la simulación. Quien abre la carpeta de la
ESP32-S3-DevKitC-1 encuentra ahí todo lo que hace falta para verla, conectarla y simularla.

Esta guía sirve para una persona o para una IA. Si la carpeta cumple lo que dice aquí, `python tools/carpetas.py` lo
confirma y la CI la acepta.

## Si vienes de Agent3D

La `ficha.json`, el `modelo.glb` y el `forma.forge` de Agent3D ya valen: el formato es el mismo con cinco datos más. Hay un
programa que hace el traslado:

```
git clone https://github.com/Niko-Vanetti/kicad-ai-components
cd kicad-ai-components
git switch -c componentes-3d
python tools/desde_agent3d.py RUTA_DE_AGENT3D --autor TU_USUARIO_DE_GITHUB
```

Crea las carpetas de los 30 componentes y dice qué le falta a cada una. Probado con la biblioteca del 26-12-2026, falta esto:

| Componente | Qué falta |
|---|---|
| Todos los que tienen modelo | `vista.jpg`. Agent3D no guarda sus láminas en git. Genera `vistas.jpg` con `node modelos/ver-componente.mjs modelos/componentes/ID/modelo.glb` y repite la orden: la copia sola. Si pasa de 400 kB, redúcela |
| `servo_sg90` | El `modelo.glb`, y pasar su bloque `servo` al formato del MG90S (dos tensiones, dos pares, dos velocidades) |
| `lcd1602_i2c` | El `modelo.glb` |

Puedes repetir la orden las veces que quieras. Conserva `manufacturer`, `mpn`, `aliases`, `kicad` y `contains` si ya los
corregiste aquí; lo demás lo vuelve a traer de Agent3D. Para traer solo algunos, ponlos al final:
`… --autor TU_USUARIO esp32_s3_devkitc hc_sr04`.

Revisa el fabricante y el número de parte que propone el programa. Después sigue en [Subirlo](#subirlo).

## La carpeta

```
componentes/<clase>/<pieza>/
  ficha.json         siempre           qué es, medidas, pines, cifras y de dónde sale cada una
  modelo.glb         casi siempre      el 3D, con colores y texturas
  vista.jpg          con modelo.glb    la lámina para verlo sin abrirlo
  NOTAS.md           con modelo.glb    qué es oficial, qué es estimado y qué quedó flojo
  simulacion.json    en los chips      el modelo SPICE con sus pruebas; lo escribe KiCad AI
  forma.forge        si se atornilla   la forma de montaje de Agent3D
  fuente/            recomendado       el código con el que se hizo el modelo
```

No van más archivos ni otros nombres. Cada carpeta lleva al menos `modelo.glb` o `simulacion.json`.

`<pieza>` va en minúsculas, con guiones y sin acentos: `esp32-s3-devkitc-1`, `hc-sr04`, `drv8145hqrxzrq1`.
`<clase>` la decide el `kind` de la ficha:

| `kind` | Carpeta | Ejemplos |
|---|---|---|
| `board` | `placas/` | Arduino Uno, ESP32-S3-DevKitC-1 |
| `module` | `modulos/` | ESP32-S3-WROOM-1, nRF24L01 |
| `chip` | `chips/` | DRV8145, L298N, ATmega328P |
| `sensor` | `sensores/` | HC-SR04, MPU-6050 |
| `motor`, `servo` | `motores/` | motor 130, brushless, MG90S |
| `driver`, `esc` | `drivers/` | módulo L298N, ESC 4 en 1 |
| `battery`, `supply` | `alimentacion/` | portapilas, LiPo, regulador montado |
| `lcd`, `display` | `pantallas/` | LCD1602, OLED |
| `connector` | `conectores/` | borneras, USB-C, JST |
| `switch` | `interruptores/` | pulsadores, palancas |
| `semiconductor` | `semiconductores/` | MOSFET, diodos, LED |
| `passive` | `pasivos/` | resistencias, condensadores, bobinas |
| `mechanical` | `mecanica/` | ruedas, separadores, carcasas |

### «ESP32-S3» son tres piezas

| Pieza | Carpeta |
|---|---|
| El chip | `chips/esp32-s3/` |
| El módulo con antena y blindaje, que se suelda | `modulos/esp32-s3-wroom-1/` |
| La placa con USB y pines, que se pincha | `placas/esp32-s3-devkitc-1/` |

Cada una tiene sus pines y sus medidas, así que cada una tiene su carpeta. La placa dice lo que lleva montado con
`"contains": ["modulos/esp32-s3-wroom-1"]`, cuando esa carpeta ya exista.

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

**Un chip o un semiconductor** lleva `simulacion.json`: el modelo SPICE sacado de su hoja de datos, con pruebas que se repiten en
ngspice. Lo crea la IA de KiCad AI y llega solo. **No hace falta que lo escribas para subir el 3D.** Si la carpeta del chip ya
existe, añade ahí el modelo y las líneas que falten en la ficha. Para corregir una simulación, cambia el archivo y sube su
`version`.

**Lo demás** se simula con un bloque en la ficha, llamado igual que su `kind`:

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

## `modelo.glb`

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

1. Pon `vista.jpg` al lado de varias fotos de esa pieza exacta y del plano del fabricante. Cada elemento, en su sitio.
2. Compara el orden de los pines con la tabla del fabricante, contando desde el conector. No lo copies de una placa parecida.
3. Si no encontraste una medida o una tabla, dilo en `NOTAS.md`.

## Subirlo

KiCad AI sube solo lo que crea, sin cuenta de GitHub: ver [servidor/](servidor/README.md). Lo que sigue es para subir a mano.

1. Comprueba: `python tools/carpetas.py`. Solo necesita Python 3.10 o posterior.
2. En una rama: `git add componentes`, commit y `git push -u origin componentes-3d`.
3. Abre un pull request. Mejor uno por clase (placas, sensores, motores) que uno enorme.
4. La CI repite la comprobación. Si pasa, lo mira una persona antes de entrar.

No toques `parts/`, `kicad/`, `familias/` ni `index.json`: al entrar en `main` los genera la CI. `parts/` es la copia de cada
`simulacion.json` que leen las versiones de KiCad AI ya instaladas. Para borrar una pieza con simulación, quita su carpeta y su
copia de `parts/`.

Al subir una pieza la publicas con la licencia [CC-BY-NC-SA-4.0 y su permiso para diseños](LICENCIA.md): cualquiera puede usarla
y vender las placas que diseñe con ella, pero no vender la pieza; si la vuelve a publicar cita el origen.
Este repositorio es público: ni rutas de tu equipo, ni correos, ni claves. El comprobador busca las más corrientes.
