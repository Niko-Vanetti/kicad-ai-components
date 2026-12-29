"""Pasa la biblioteca de componentes de Agent3D al formato de Components/.

    python tools/desde_agent3d.py RUTA_DE_AGENT3D --autor "usuario de GitHub" [TIPO ...]

Copia ficha, modelo, forma de montaje, notas y código de cada tipo, y dice qué falta en cada uno. No sube nada.
Lo usa quien tiene los derechos de esos modelos: al subirlos los publica con CC-BY-NC-SA-4.0.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from carpetas import HOME, LICENSE, MODEL, NOTES, VIEW, check, dump, place, read  # noqa: E402

# TIPO en Agent3D: (cómo se llama su pieza allí y en la ruta vieja de aquí, fabricante, número de parte, carpeta en modelos/componentes)
KNOWN = {
    "arduino_leonardo": ("arduino-leonardo", "Arduino", "A000057", "arduino-leonardo"),
    "arduino_mega": ("arduino-mega-2560", "Arduino", "A000067", "arduino-mega"),
    "arduino_nano": ("arduino-nano", "Arduino", "A000005", "arduino-nano"),
    "arduino_uno": ("arduino-uno-r3", "Arduino", "A000066", "arduino-uno"),
    "arduino_uno_r4_wifi": ("arduino-uno-r4-wifi", "Arduino", "ABX00087", "arduino-uno-r4-wifi"),
    "battery_aa_1": ("portapilas-aa-1", "Genérico", "Portapilas 1xAA", "portapilas-1"),
    "battery_aa_2": ("portapilas-aa-2", "Genérico", "Portapilas 2xAA", "portapilas-2"),
    "battery_aa_4": ("portapilas-aa-4", "Genérico", "Portapilas 4xAA", "portapilas-4"),
    "dht22": ("dht22", "Aosong", "DHT22", "dht22"),
    "driver_l298n": ("modulo-l298n", "Genérico", "Módulo L298N", "l298n"),
    "esp32_c3_supermini": ("esp32-c3-supermini", "Genérico", "ESP32-C3 SuperMini", "esp32-c3-supermini"),
    "esp32_cam": ("esp32-cam", "Ai-Thinker", "ESP32-CAM", "esp32-cam"),
    "esp32_devkit_v1": ("esp32-devkit-v1", "Genérico", "ESP32 DevKit V1", "esp32-devkit-v1"),
    "esp32_p4_function_ev": ("esp32-p4-function-ev-board", "Espressif", "ESP32-P4-Function-EV-Board", "esp32-p4-function-ev"),
    "esp32_p4_wifi6": ("esp32-p4-wifi6", "Waveshare", "ESP32-P4-WIFI6", "esp32-p4-wifi6"),
    "esp32_s3_devkitc": ("esp32-s3-devkitc-1", "Espressif", "ESP32-S3-DevKitC-1", "esp32-s3-devkitc"),
    "hc_sr04": ("hc-sr04", "Genérico", "HC-SR04", "hc-sr04"),
    "imu_mpu6050": ("modulo-mpu6050", "Genérico", "Módulo MPU-6050", "imu-mpu6050"),
    "ir_obstacle_fc51": ("fc-51", "Genérico", "FC-51", "ir-obstacle-fc51"),
    "lcd1602_i2c": ("lcd1602-i2c", "Genérico", "LCD1602 I2C", "lcd1602-i2c"),
    "lidar_d500": ("lidar-d500", "LDROBOT", "D500", "lidar-d500"),
    "light_ldr": ("modulo-ldr", "Genérico", "Módulo LDR", "light-ldr"),
    "limit_switch": ("final-de-carrera", "Genérico", "Final de carrera", "limit-switch"),
    "line_tcrt5000": ("modulo-tcrt5000", "Genérico", "Módulo TCRT5000", "line-tcrt5000"),
    "motor_dc_130": ("motor-dc-130", "Genérico", "Motor 130", "motor-130"),
    "pir_hc_sr501": ("hc-sr501", "Genérico", "HC-SR501", "pir-hc-sr501"),
    "servo_mg90s": ("servo-mg90s", "Genérico", "MG90S", "mg90s"),
    "servo_mg996r": ("servo-mg996r", "Genérico", "MG996R", "mg996r"),
    "servo_sg90": ("servo-sg90", "Genérico", "SG90", "sg90"),
    "sharp_gp2y0a21": ("sharp-gp2y0a21", "Sharp", "GP2Y0A21YK0F", "sharp-gp2y0a21"),
}
NAMES = {old: (maker, mpn) for old, maker, mpn, _source in KNOWN.values()}


def bring(root: Path, kind: str, author: str) -> Path:
    card = read(root / "backend/agent3d/plugins/electronics/library" / kind / "ficha.json")
    _old, maker, mpn, source = KNOWN.get(kind) or ("", "Genérico", card["name"], kind.replace("_", "-"))
    out = place({**card, "manufacturer": maker, "mpn": mpn})
    out.mkdir(parents=True, exist_ok=True)
    head = {"name": card.pop("name"), "kind": card.pop("kind"), "manufacturer": maker, "mpn": mpn, "aliases": []}
    if (out / "ficha.json").is_file():          # lo que ya se rellenó aquí no se pierde
        old = read(out / "ficha.json")
        head.update({k: old[k] for k in ("manufacturer", "mpn", "aliases") if old.get(k)})
        card.update({k: old[k] for k in ("kicad", "contains") if old.get(k)})
    (out / "ficha.json").write_text(dump({**head, **card, "license": LICENSE, "author": author}), encoding="utf-8",
                                    newline="\n")
    made = root / "modelos/componentes" / source
    for file, target in ((root / "frontend/src/plugins/electronics/library" / kind / "modelo.glb", MODEL),
                         (root / "backend/agent3d/plugins/electronics/library" / kind / "forma.forge", "3D/forma.forge"),
                         (made / "NOTAS.md", NOTES), (made / "vistas.jpg", VIEW),
                         (made / "modelo.mjs", "3D/fuente/modelo.mjs"), (made / "textura.py", "3D/fuente/textura.py"),
                         (made / "ficha.json", "3D/fuente/ficha.json")):
        if file.is_file():
            (out / target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, out / target)
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agent3d", type=Path)
    ap.add_argument("--autor", required=True)
    ap.add_argument("tipos", nargs="*")
    args = ap.parse_args()
    library = args.agent3d / "backend/agent3d/plugins/electronics/library"
    if not library.is_dir():
        ap.error(f"no encuentro la biblioteca en {library}")
    wrong = 0
    for kind in args.tipos or sorted(p.parent.name for p in library.glob("*/ficha.json")):
        folder = bring(args.agent3d, kind, args.autor)
        errors = check(folder)
        if kind not in KNOWN:
            print(f"  {kind}: revisa `manufacturer` y `mpn` en su ficha, y que la carpeta se llame como el número de parte")
        wrong += bool(errors)
        print(("✗ " if errors else "✓ ") + folder.relative_to(HOME.parent).as_posix())
        for error in errors:
            print(f"    {error}")
    print("Listo para subir" if not wrong else f"{wrong} carpetas por completar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
