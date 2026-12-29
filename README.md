# kicad-ai-components

Componentes electrónicos listos para [KiCad AI](https://github.com/Niko-Vanetti/kicad-ai-extension): su 3D, su simulación y,
si KiCad no los trae, su símbolo y su huella. Cada pieza tiene una carpeta con su nombre.

```
Components/LM317/
  ficha.json     qué es, medidas, pines y de dónde sale cada cifra
  3D/            todo lo del 3D
  Sim/           todo lo de la simulación
  Symbol/        su símbolo de KiCad, si KiCad no lo trae
  Footprint/     su huella de KiCad, si KiCad no la trae
  Datasheet/     los enlaces a sus hojas de datos
```

## Piezas

<!-- piezas: lo escribe la CI -->
| Pieza | Qué es | Clase | 3D | Simulación | Símbolo | Huella |
|---|---|---|:-:|:-:|:-:|:-:|
| [**AO3400A**](Components/AO3400A) | MOSFET de canal N | semiconductores |  | [✓](Components/AO3400A/Sim) | de KiCad | de KiCad |
| [**AO3401A**](Components/AO3401A) | MOSFET de canal P | semiconductores |  | [✓](Components/AO3401A/Sim) | de KiCad | de KiCad |
| [**Arduino-Leonardo**](Components/Arduino-Leonardo) | ATmega32U4 a 16 MHz con USB nativo (Micro-USB) y tiras hembra compatibles con Uno | placas | [✓](Components/Arduino-Leonardo/3D) | [✓](Components/Arduino-Leonardo/Sim) |  |  |
| [**Arduino-Mega-2560-R3**](Components/Arduino-Mega-2560-R3) | ATmega2560 a 16 MHz con 54 pines digitales, 16 analógicos y 4 UART | placas | [✓](Components/Arduino-Mega-2560-R3/3D) | [✓](Components/Arduino-Mega-2560-R3/Sim) |  |  |
| [**Arduino-Nano**](Components/Arduino-Nano) | ATmega328P a 16 MHz en formato compacto con dos tiras macho soldadas hacia abajo (paso… | placas | [✓](Components/Arduino-Nano/3D) | [✓](Components/Arduino-Nano/Sim) |  |  |
| [**Arduino-Uno-R3**](Components/Arduino-Uno-R3) | ATmega328P a 16 MHz | placas | [✓](Components/Arduino-Uno-R3/3D) | [✓](Components/Arduino-Uno-R3/Sim) |  |  |
| [**Arduino-Uno-R4-WiFi**](Components/Arduino-Uno-R4-WiFi) | Renesas RA4M1 (ARM Cortex-M4 a 48 MHz, 5 V) con módulo ESP32-S3-MINI-1 para Wi-Fi/BLE,… | placas | [✓](Components/Arduino-Uno-R4-WiFi/3D) | [✓](Components/Arduino-Uno-R4-WiFi/Sim) |  |  |
| [**D500**](Components/D500) | LiDAR D500 (STL-19P) | sensores | [✓](Components/D500/3D) | [✓](Components/D500/Sim) |  |  |
| [**DHT22**](Components/DHT22) | Sensor de temperatura y humedad DHT22 | sensores | [✓](Components/DHT22/3D) | [✓](Components/DHT22/Sim) |  |  |
| [**DRV8144AHQRYJRQ1**](Components/DRV8144AHQRYJRQ1) | Controlador de medio puente automotriz 4.5-35 V, 30 A máx., con medida IPROPI, regulación… | chips | [✓](Components/DRV8144AHQRYJRQ1/3D) | [✓](Components/DRV8144AHQRYJRQ1/Sim) | [✓](Components/DRV8144AHQRYJRQ1/Symbol) | [✓](Components/DRV8144AHQRYJRQ1/Footprint) |
| [**DRV8145HQRXZRQ1**](Components/DRV8145HQRXZRQ1) | Automotive half-bridge driver with current sense, ITRIP, SR, DIAG and diagnostics, HW… | chips | [✓](Components/DRV8145HQRXZRQ1/3D) | [✓](Components/DRV8145HQRXZRQ1/Sim) | [✓](Components/DRV8145HQRXZRQ1/Symbol) | [✓](Components/DRV8145HQRXZRQ1/Footprint) |
| [**ESP32-C3-SuperMini**](Components/ESP32-C3-SuperMini) | ESP32-C3 RISC-V ultracompacta de 16 pines (22,52 × 18,0 mm), con USB-C nativo, antena… | placas | [✓](Components/ESP32-C3-SuperMini/3D) | [✓](Components/ESP32-C3-SuperMini/Sim) |  |  |
| [**ESP32-CAM**](Components/ESP32-CAM) | ESP32-S con cámara OV2640, ranura microSD, flash LED blanco (GPIO4) y antena PCB/u.FL | placas | [✓](Components/ESP32-CAM/3D) | [✓](Components/ESP32-CAM/Sim) |  |  |
| [**ESP32-DevKit-V1**](Components/ESP32-DevKit-V1) | ESP32-WROOM-32 de 30 pines (doble núcleo, Wi-Fi y Bluetooth, lógica de 3,3 V) | placas | [✓](Components/ESP32-DevKit-V1/3D) | [✓](Components/ESP32-DevKit-V1/Sim) |  |  |
| [**ESP32-P4-Function-EV-Board**](Components/ESP32-P4-Function-EV-Board) | Placa oficial de evaluación ESP32-P4 (88 × 74 mm) con módulo auxiliar ESP32-C6-MINI-1… | placas | [✓](Components/ESP32-P4-Function-EV-Board/3D) | [✓](Components/ESP32-P4-Function-EV-Board/Sim) |  |  |
| [**ESP32-P4-WIFI6**](Components/ESP32-P4-WIFI6) | ESP32-P4-WIFI6 (Waveshare) | placas | [✓](Components/ESP32-P4-WIFI6/3D) | [✓](Components/ESP32-P4-WIFI6/Sim) |  |  |
| [**ESP32-S3-DevKitC-1**](Components/ESP32-S3-DevKitC-1) | ESP32-S3-WROOM-1 de 44 pines con doble USB-C (UART y USB nativo OTG), LED RGB integrado… | placas | [✓](Components/ESP32-S3-DevKitC-1/3D) | [✓](Components/ESP32-S3-DevKitC-1/Sim) |  |  |
| [**FC-51**](Components/FC-51) | Detector de obstáculos infrarrojo FC-51 | sensores | [✓](Components/FC-51/3D) | [✓](Components/FC-51/Sim) |  |  |
| [**Final-de-carrera**](Components/Final-de-carrera) | Final de carrera (microinterruptor) | sensores | [✓](Components/Final-de-carrera/3D) | [✓](Components/Final-de-carrera/Sim) |  |  |
| [**GP2Y0A21YK0F**](Components/GP2Y0A21YK0F) | Sensor de distancia Sharp GP2Y0A21 | sensores | [✓](Components/GP2Y0A21YK0F/3D) | [✓](Components/GP2Y0A21YK0F/Sim) |  |  |
| [**HC-SR04**](Components/HC-SR04) | Sensor de distancia HC-SR04 | sensores | [✓](Components/HC-SR04/3D) | [✓](Components/HC-SR04/Sim) |  |  |
| [**HC-SR501**](Components/HC-SR501) | Detector de movimiento HC-SR501 | sensores | [✓](Components/HC-SR501/3D) | [✓](Components/HC-SR501/Sim) |  |  |
| [**MG90S**](Components/MG90S) | Servo MG90S | motores | [✓](Components/MG90S/3D) | [✓](Components/MG90S/Sim) |  |  |
| [**MG996R**](Components/MG996R) | Servo MG996R | motores | [✓](Components/MG996R/3D) | [✓](Components/MG996R/Sim) |  |  |
| [**Modulo-L298N**](Components/Modulo-L298N) | Controlador de motores L298N | drivers | [✓](Components/Modulo-L298N/3D) | [✓](Components/Modulo-L298N/Sim) |  |  |
| [**Modulo-LDR**](Components/Modulo-LDR) | Sensor de luz con LDR | sensores | [✓](Components/Modulo-LDR/3D) | [✓](Components/Modulo-LDR/Sim) |  |  |
| [**Modulo-MPU-6050**](Components/Modulo-MPU-6050) | Acelerómetro y giróscopo MPU-6050 | sensores | [✓](Components/Modulo-MPU-6050/3D) | [✓](Components/Modulo-MPU-6050/Sim) |  |  |
| [**Modulo-TCRT5000**](Components/Modulo-TCRT5000) | Sensor de línea TCRT5000 | sensores | [✓](Components/Modulo-TCRT5000/3D) | [✓](Components/Modulo-TCRT5000/Sim) |  |  |
| [**Motor-130**](Components/Motor-130) | Motor de continua tipo 130 | motores | [✓](Components/Motor-130/3D) | [✓](Components/Motor-130/Sim) |  |  |
| [**Portapilas-1xAA**](Components/Portapilas-1xAA) | Portapilas de 1 pila AA | alimentacion | [✓](Components/Portapilas-1xAA/3D) | [✓](Components/Portapilas-1xAA/Sim) |  |  |
| [**Portapilas-2xAA**](Components/Portapilas-2xAA) | Portapilas de 2 pilas AA | alimentacion | [✓](Components/Portapilas-2xAA/3D) | [✓](Components/Portapilas-2xAA/Sim) |  |  |
| [**Portapilas-4xAA**](Components/Portapilas-4xAA) | Portapilas de 4 pilas AA | alimentacion | [✓](Components/Portapilas-4xAA/3D) | [✓](Components/Portapilas-4xAA/Sim) |  |  |
| [**SS14**](Components/SS14) | Diodo | semiconductores |  | [✓](Components/SS14/Sim) | de KiCad | de KiCad |
<!-- fin de piezas -->

## Usarlas

- **Con KiCad AI** no hay que bajar nada: busca la pieza aquí antes de crearla.
- **Sin KiCad AI**, clona el repositorio e importa en KiCad el `.kicad_sym` y el `.kicad_mod` de la pieza. Para ver su 3D, crea
  en *Preferencias > Configurar rutas* la variable `KICAD_AI_3D` con la carpeta `Components`.

## Añadir una pieza

- KiCad AI sube sola la simulación de cada pieza de fabricante que crea, si se lo permites.
- A mano, o con tu IA: [ORGANIZACION.md](ORGANIZACION.md) dice qué archivos van y dónde. Las reglas de la simulación y de la
  revisión están en [CONTRIBUTING.md](CONTRIBUTING.md).

Solo entra lo que se puede compartir: ni PDF de fabricantes, ni sus modelos SPICE, ni modelos 3D de otros.

## Lo demás del repositorio

| Carpeta o archivo | Para qué |
|---|---|
| `index.json` | El índice que baja KiCad AI. Lo escribe la CI |
| `parts/` | Copia de las simulaciones para los KiCad AI ya instalados. La escribe la CI |
| `familias/` | Qué valores pide la simulación de cada familia |
| `tools/`, `schema/` | Los programas que revisan y ordenan |
| `servidor/`, `servicio.json` | Recibe las piezas de quien no tiene cuenta de GitHub |

Licencia de los datos: CC-BY-NC-SA-4.0 con un permiso adicional para tus diseños ([LICENCIA.md](LICENCIA.md)). Programas de
`tools/`: GPL-3.0-or-later.
