"""Las carpetas de componentes/: una por pieza, con su ficha, su 3D y su simulación.

    python tools/carpetas.py                      revisa todas
    python tools/carpetas.py componentes/placas/esp32-s3-devkitc-1
    python tools/carpetas.py --ordenar            pone al día parts/ y componentes/ entre sí (lo hace la CI)

Solo necesita Python 3.10 o posterior. El formato está explicado en ORGANIZACION.md.
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT / "componentes"
LICENSE = "CC-BY-NC-SA-4.0"

# kind de la ficha -> carpeta en la que vive
FOLDERS = {"board": "placas", "module": "modulos", "sensor": "sensores", "motor": "motores", "servo": "motores",
           "driver": "drivers", "esc": "drivers", "battery": "alimentacion", "supply": "alimentacion",
           "lcd": "pantallas", "display": "pantallas", "chip": "chips", "semiconductor": "semiconductores",
           "connector": "conectores", "passive": "pasivos", "switch": "interruptores", "mechanical": "mecanica"}
ROLES = {"power", "ground", "source", "gpio", "signal", "data", "bus", "motor", "output", "passive", "none"}
# Los que llevan sus cifras en un bloque con el nombre de su kind, y lo que no puede faltar en él
BLOCKS = {"servo": ("travel_deg", "volts", "torque_Nm", "deg_per_s", "stall_mA"),
          "motor": ("volts", "rpm", "idle_mA", "stall_mA"),
          "esc": ("outputs", "max_mA", "protocols"),
          "battery": ("count", "configs", "cells"),
          "driver": ("supply", "bridges", "max_mA"),
          "lcd": ("columns", "rows"), "sensor": ("device",)}
MOVING = {"servo": ("eje",), "motor": ("eje",)}
FILES = {"ficha.json", "modelo.glb", "vista.jpg", "simulacion.json", "forma.forge", "NOTAS.md"}
SOURCES = {".mjs", ".js", ".py", ".json", ".md", ".scad", ".step", ".png", ".jpg"}
MAX_KB = {"modelo.glb": 900, "vista.jpg": 400}
MAX_TRIANGLES = 80_000
GLB_READS = {"KHR_mesh_quantization"}
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
PRIVATE = ((re.compile(r"[A-Za-z]:\\\\?Users|/home/\w|/Users/\w"), "una ruta de un equipo"),
           (re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}"), "un correo"),
           (re.compile(r"sk-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AIza[\w-]{30,}"), "algo que parece una clave"))


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("tiene que ser un objeto JSON")
    return data


def dump(data: dict) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def folders() -> list[Path]:
    return sorted(p for p in HOME.glob("*/*") if p.is_dir())


def _vector(value) -> bool:
    return (isinstance(value, list) and len(value) == 3
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in value))


# ---- el modelo 3D ----
def glb(path: Path) -> tuple[dict, dict, int, dict]:
    """({nodo: caja}, {nodo: sitio}, triángulos, json), en las unidades del archivo, que son milímetros."""
    raw = path.read_bytes()
    if raw[:4] != b"glTF" or struct.unpack_from("<I", raw, 8)[0] != len(raw):
        raise ValueError("no es un GLB, o está cortado")
    doc = json.loads(raw[20:20 + struct.unpack_from("<I", raw, 12)[0]])
    boxes, places, count = {}, {}, 0

    def walk(i: int, at: list, scale: list) -> tuple[list, list]:
        nonlocal count
        node = doc["nodes"][i]
        name, matrix = node.get("name", str(i)), node.get("matrix")
        holds = "mesh" in node or node.get("children")
        if holds and (matrix or [abs(v) > 1e-6 for v in node.get("rotation", [0, 0, 0])[:3]].count(True)):
            raise ValueError(f"el nodo «{name}» está girado: gira la malla, no el nodo")
        move = matrix[12:15] if matrix else node.get("translation", [0, 0, 0])
        at = [a + s * m for a, s, m in zip(at, scale, move)]
        scale = [a * b for a, b in zip(scale, node.get("scale", [1, 1, 1]))]
        places[name] = at
        low, high = [math.inf] * 3, [-math.inf] * 3
        for part in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            points = doc["accessors"][part["attributes"]["POSITION"]]
            count += (doc["accessors"][part["indices"]] if "indices" in part else points)["count"] // 3
            for k in range(3):
                ends = [at[k] + scale[k] * points[side][k] for side in ("min", "max")]
                low[k], high[k] = min(low[k], *ends), max(high[k], *ends)
        for child in node.get("children", []):
            a, b = walk(child, at, scale)
            low, high = [min(v) for v in zip(low, a)], [max(v) for v in zip(high, b)]
        boxes[name] = (low, high)
        return low, high

    ends = [walk(i, [0, 0, 0], [1, 1, 1]) for i in doc["scenes"][doc.get("scene", 0)]["nodes"]]
    boxes[""] = [min(v) for v in zip(*(e[0] for e in ends))], [max(v) for v in zip(*(e[1] for e in ends))]
    return boxes, places, count, doc


def check_model(path: Path, card: dict) -> list[str]:
    try:
        boxes, places, triangles, doc = glb(path)
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as err:
        return [f"modelo.glb no se puede leer: {err}"]
    out = []
    unknown = set(doc.get("extensionsRequired") or []) - GLB_READS
    if unknown:
        out.append(f"modelo.glb pide {', '.join(sorted(unknown))}: exporta sin compresión Draco ni Meshopt")
    if any("uri" in item for key in ("buffers", "images") for item in doc.get(key) or []):
        out.append("modelo.glb usa archivos de fuera: mete las texturas dentro")
    if triangles > MAX_TRIANGLES:
        out.append(f"modelo.glb tiene {triangles} triángulos; el tope es {MAX_TRIANGLES}")
    if "body" not in boxes:
        out.append("a modelo.glb le falta el nodo «body»")
    missing = [n for n in MOVING.get(card.get("kind"), ()) if n not in boxes]
    if missing:
        out.append(f"a modelo.glb le falta el nodo {', '.join(missing)}: lo que se mueve va aparte")
    if _vector(card.get("size")):
        # La hoja da el cuerpo; el modelo puede asomar un poco más por orejas y terminales, nunca quedarse corto.
        want = sorted(card["size"])
        sizes = [sorted(h - l for l, h in zip(*boxes[n])) for n in ("body", "") if n in boxes]
        if not any(all(w - max(1, 0.04 * w) <= g <= w + max(4.5, 0.2 * w) for g, w in zip(s, want)) for s in sizes):
            got = " × ".join(f"{v:.2f}" for v in sizes[0])
            out.append(f"el modelo mide {got} y `size` dice {card['size']}: ¿está en milímetros?")
    pins = card.get("pins") if isinstance(card.get("pins"), dict) else {}
    low, high = boxes[""]
    for name, pin in pins.items():
        if not isinstance(pin, dict) or not _vector(pin.get("at")):
            continue
        node = places.get(f"pin_{name}")
        if node is None:
            if pin.get("role") != "none":
                out.append(f"a modelo.glb le falta el nodo vacío «pin_{name}»")
        elif math.dist(node, pin["at"]) > 0.5:
            out.append(f"el pin {name} está en {[round(v, 2) for v in node]} en el modelo y en {pin['at']} en la ficha")
        if any(not a - 3 <= v <= b + 3 for v, a, b in zip(pin["at"], low, high)):
            out.append(f"el pin {name} cae fuera del modelo")
    return out


# ---- la ficha ----
def check_card(card: dict, folder: Path, has: set[str]) -> list[str]:
    out = [f"ficha.json: falta `{k}`" for k in ("name", "kind", "about", "manufacturer", "mpn", "license", "author")
           if not (isinstance(card.get(k), str) and card[k].strip())]
    kind = card.get("kind")
    if kind not in FOLDERS:
        out.append(f"ficha.json: `kind` tiene que ser uno de {', '.join(FOLDERS)}")
    elif folder.parent.name != FOLDERS[kind]:
        out.append(f"una pieza de kind «{kind}» va en componentes/{FOLDERS[kind]}/")
    if card.get("license") not in (None, LICENSE):
        out.append(f"ficha.json: `license` tiene que ser {LICENSE}")
    if not isinstance(card.get("aliases", []), list):
        out.append("ficha.json: `aliases` es una lista")
    if ("size" in card or "modelo.glb" in has) and not (_vector(card.get("size")) and min(card["size"]) > 0):
        out.append("ficha.json: `size` son tres medidas en milímetros")
    numbers = card.get(kind) if kind in BLOCKS else None
    if kind in BLOCKS:
        lacking = [k for k in BLOCKS[kind] if not isinstance(numbers, dict) or k not in numbers]
        if lacking:
            out.append(f"ficha.json: a `{kind}` le falta {', '.join(lacking)}")
    if kind == "board" and not card.get("board"):
        out.append("ficha.json: `board` es el nombre del compilador (arduino:avr:uno, esp32:esp32:esp32s3…)")

    pins = card.get("pins")
    if "simulacion.json" in has and "modelo.glb" not in has:
        pass            # sus pines ya están en simulacion.json
    elif not isinstance(pins, dict) or (not pins and kind != "mechanical"):
        out.append("ficha.json: faltan los pines (`pins`)")
    for name, pin in (pins if isinstance(pins, dict) else {}).items():
        if not isinstance(pin, dict) or pin.get("role") not in ROLES:
            out.append(f"pin {name}: `role` tiene que ser uno de {', '.join(sorted(ROLES))}")
        elif not _vector(pin.get("at")):
            out.append(f"pin {name}: `at` son tres milímetros")
        elif pin["role"] == "power" and not ("min" in pin and "max" in pin):
            out.append(f"pin {name}: una alimentación dice su `min` y su `max` en voltios")
        elif pin["role"] == "source" and "volts" not in pin and kind != "battery":
            out.append(f"pin {name}: una salida de tensión dice sus `volts`")
    known = set(pins) if isinstance(pins, dict) else set()
    for group in card.get("joined") or []:
        if not isinstance(group, list) or set(map(str, group)) - known:
            out.append(f"`joined` nombra pines que no existen: {group}")

    figures = card.get("figures")
    if "simulacion.json" not in has and not (isinstance(figures, list) and figures):
        out.append("ficha.json: `figures` dice de dónde sale cada cifra")
    for figure in figures if isinstance(figures, list) else []:
        if not isinstance(figure, dict) or not figure.get("what") or not figure.get("value"):
            out.append("cada cifra de `figures` lleva `what` y `value`")
        elif not figure.get("assumed") and not str(figure.get("source", "")).startswith("https://"):
            out.append(f"figures «{figure['what']}»: o `source` con su https, o `assumed: true`")

    link = card.get("kicad", {})
    if not isinstance(link, dict) or set(link) - {"symbols", "footprints", "pads", "offset_mm", "turn_deg"}:
        out.append("ficha.json: `kicad` solo lleva symbols, footprints, pads, offset_mm y turn_deg")
    else:
        for key in ("symbols", "footprints"):
            if any(not re.fullmatch(r"[^:]+:[^:]+", str(v)) for v in link.get(key) or []):
                out.append(f"kicad.{key}: cada una es Biblioteca:Nombre")
        if "modelo.glb" in has and link.get("footprints") and not isinstance(link.get("pads"), dict):
            out.append("kicad.pads: di qué pin es cada pad de la huella, {\"1\": \"VCC\"}")
        strange = set(map(str, (link.get("pads") or {}).values())) - known
        if strange:
            out.append(f"kicad.pads nombra pines que no existen: {', '.join(sorted(strange))}")
    for other in card.get("contains") or []:
        if not (HOME / str(other) / "ficha.json").is_file():
            out.append(f"`contains` nombra {other}, que todavía no está: quítalo o súbelo a la vez")
    return out


def check(folder: Path) -> list[str]:
    folder = folder.resolve()
    if folder.parent.parent != HOME.resolve():
        return ["una pieza va en componentes/<clase>/<pieza>/"]
    out = []
    if not SLUG.fullmatch(folder.name):
        out.append("el nombre de la carpeta va en minúsculas, con guiones y sin acentos")
    has = {p.name for p in folder.iterdir()}
    for name in sorted(has - FILES - {"fuente"}):
        out.append(f"{name} no va aquí: mira la lista de archivos de ORGANIZACION.md")
    for path in (folder / "fuente").rglob("*") if "fuente" in has else ():
        if path.is_file() and (path.suffix.lower() not in SOURCES or path.stat().st_size > 1_000_000):
            out.append(f"fuente/{path.name}: solo código, texto o imágenes de menos de 1 MB")
    for name, limit in MAX_KB.items():
        if name in has and (folder / name).stat().st_size > limit * 1024:
            out.append(f"{name} pesa más de {limit} kB")
    if "vista.jpg" in has and (folder / "vista.jpg").read_bytes()[:3] != b"\xff\xd8\xff":
        out.append("vista.jpg no es un JPG")
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix in (".json", ".md", ".mjs", ".js", ".py", ".forge", ".scad"):
            words = path.read_text(encoding="utf-8", errors="replace")
            out += [f"{path.relative_to(folder).as_posix()} contiene {what}" for rx, what in PRIVATE if rx.search(words)]
    if "ficha.json" not in has:
        return out + ["falta ficha.json"]
    try:
        card = read(folder / "ficha.json")
    except ValueError as err:
        return out + [f"ficha.json: {err}"]
    out += check_card(card, folder, has)
    if "modelo.glb" in has:
        out += check_model(folder / "modelo.glb", card)
        out += [f"con modelo.glb va también {n}" for n in ("vista.jpg", "NOTAS.md") if n not in has]
    elif "simulacion.json" not in has:
        out.append("falta modelo.glb o simulacion.json: una carpeta con solo la ficha no sirve de nada")
    if "simulacion.json" in has:
        out += check_simulation(folder)
    return out


def check_simulation(folder: Path) -> list[str]:
    """El contenido lo revisa validate.py; aquí, que no pise a la copia de parts/ sin decirlo."""
    try:
        new = read(folder / "simulacion.json")
        copy = ROOT / "parts" / f"{new['id']}.json"
        old = read(copy) if copy.is_file() else None
    except (KeyError, ValueError) as err:
        return [f"simulacion.json: {err}"]
    if old and old != new and _version(new) <= _version(old):
        return [f"simulacion.json cambió: sube su `version` por encima de {old['version']}"]
    return []


# ---- parts/ y componentes/, siempre iguales ----
def _version(record: dict) -> tuple:
    return tuple(int(v) for v in str(record.get("version", "0")).split("."))


def _kind(record: dict) -> str:
    return "chip" if record["family"] in ("chip", "opamp", "ldo") else "semiconductor"


def card_of(record: dict) -> dict:
    """La ficha de una pieza que llegó desde KiCad AI, que solo trae su simulación."""
    cad = record.get("cad") or {}
    body = cad.get("body") or {}
    size = [body.get("w"), body.get("l"), body.get("h")]
    link = {k: record["kicad"][k] for k in ("symbols", "footprints") if record["kicad"].get(k)}
    card = {"name": record["mpn"], "kind": _kind(record), "manufacturer": record["manufacturer"], "mpn": record["mpn"],
            "aliases": record.get("aliases") or [],
            "about": cad.get("description") or record["model"].get("function") or f"{record['family']} {record['mpn']}",
            "license": LICENSE, "author": "KiCad AI"}
    return {**card, **({"size": size} if all(size) else {}), **({"kicad": link} if link else {})}


def tidy() -> list[str]:
    """Lo que llega por un lado pasa al otro. Manda la versión más alta y, si empatan, lo que subió KiCad AI."""
    done, homes = [], {}
    for path in HOME.glob("*/*/simulacion.json"):
        homes[read(path)["id"]] = path
    for path in sorted((ROOT / "parts").rglob("*.json")):
        record = read(path)
        home = homes.pop(record["id"], None)
        if home is None:
            folder = HOME / FOLDERS[_kind(record)] / slug(record["mpn"])
            if (folder / "simulacion.json").is_file():      # otra marca con el mismo número
                folder = folder.with_name(f"{folder.name}-{slug(record['manufacturer'])}")
            folder.mkdir(parents=True, exist_ok=True)
            if not (folder / "ficha.json").is_file():
                (folder / "ficha.json").write_text(dump(card_of(record)), encoding="utf-8", newline="\n")
            (folder / "simulacion.json").write_bytes(path.read_bytes())
            done.append(f"{folder.relative_to(ROOT).as_posix()} creada")
        elif read(home) != record:
            new, old = (home, path) if _version(read(home)) > _version(record) else (path, home)
            old.write_bytes(new.read_bytes())
            done.append(f"{old.relative_to(ROOT).as_posix()} al día")
    for name, home in sorted(homes.items()):
        copy = ROOT / "parts" / f"{name}.json"
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(home.read_bytes())
        done.append(f"parts/{name}.json creado")
    return done


def index() -> list[dict]:
    """Lo que se publica de cada carpeta en index.json."""
    out = []
    for folder in folders():
        card = read(folder / "ficha.json")
        entry = {"id": folder.relative_to(HOME).as_posix(),
                 **{k: card[k] for k in ("name", "kind", "manufacturer", "mpn", "aliases", "size", "board", "contains",
                                         "kicad", "author") if card.get(k)},
                 "files": sorted(p.name for p in folder.iterdir() if p.is_file() and p.name in FILES)}
        if (folder / "simulacion.json").is_file():
            entry["simulation"] = read(folder / "simulacion.json")["id"]
        out.append(entry)
    return out


def main(args: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args == ["--ordenar"]:
        print("\n".join(tidy()) or "Todo estaba en su sitio")
        return 0
    wrong, todo = 0, [Path(a) for a in args] or folders()
    for folder in todo:
        errors = check(folder) if folder.is_dir() else ["no existe"]
        wrong += bool(errors)
        print(("✗ " if errors else "✓ ") + folder.as_posix())
        for error in errors:
            print(f"    {error}")
    print(f"{len(todo) - wrong} de {len(todo)} carpetas correctas")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
