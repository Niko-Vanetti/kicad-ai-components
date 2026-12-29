"""Las carpetas de Components/: una por pieza, con su ficha, su 3D/, su Sim/ y lo que lleve para KiCad.

    python tools/carpetas.py                   revisa todas
    python tools/carpetas.py Components/MG90S  revisa una
    python tools/carpetas.py --convertir       pasa a su sitio lo que llegó con las rutas viejas (componentes/<clase>/<pieza>)
    python tools/carpetas.py --ordenar         además pone al día parts/, Sim/datos.json y Datasheet/ (lo hace la CI)

Solo necesita Python 3.10 o posterior. El formato está explicado en ORGANIZACION.md.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import struct
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT / "Components"
OLD = ROOT / "componentes"           # donde estaban antes: componentes/<clase>/<pieza>, con todo suelto
CARD, SIM = "ficha.json", "Sim/simulacion.json"
MODEL, VIEW, NOTES = "3D/modelo.glb", "3D/vista.jpg", "3D/NOTAS.md"
LICENSE = "CC-BY-NC-SA-4.0"

# kind de la ficha -> clase con la que sale en el índice
CLASSES = {"board": "placas", "module": "modulos", "sensor": "sensores", "motor": "motores", "servo": "motores",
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
# Lo que puede llevar cada carpeta. Con * empieza lo que hace la CI con el nombre de la pieza.
FILES = {"": {"ficha.json"}, "3D": {"modelo.glb", "vista.jpg", "NOTAS.md", "forma.forge", "*.wrl"},
         "Sim": {"simulacion.json", "datos.json", "*.lib"}, "Symbol": {"*.kicad_sym"}, "Footprint": {"*.kicad_mod"},
         "Datasheet": {"README.md"}}
SOURCES = {".mjs", ".js", ".py", ".json", ".md", ".scad", ".step", ".png", ".jpg"}
MAX_KB = {MODEL: 900, VIEW: 400}
MAX_TRIANGLES = 80_000
GLB_READS = {"KHR_mesh_quantization"}
NAME = re.compile(r"[A-Za-z0-9]+([.-][A-Za-z0-9]+)*")
TEXTS = {".json", ".md", ".mjs", ".js", ".py", ".forge", ".scad", ".lib", ".kicad_sym", ".kicad_mod"}
PRIVATE = ((re.compile(r"[A-Za-z]:\\\\?Users|/home/\w|/Users/\w"), "una ruta de un equipo"),
           (re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}"), "un correo"),
           (re.compile(r"sk-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AIza[\w-]{30,}"), "algo que parece una clave"))


def clean(text: str) -> str:
    """Un nombre que vale en Windows, en Linux y en una dirección web."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[.-]*-[.-]*", "-", re.sub(r"[^A-Za-z0-9.]+", "-", text)).strip("-.")[:80].rstrip("-.")


def key(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", clean(text).lower())


def piece_name(card: dict) -> str:
    """Cómo se llama su carpeta: el número de parte, tal como lo escribe el fabricante. En una placa cuyo número no
    dice nada (A000066), su nombre (Arduino-Uno-R3)."""
    title, mpn = re.sub(r"\(.*?\)", "", str(card.get("name", ""))), str(card.get("mpn", ""))
    return clean(title if card.get("kind") in ("board", "module") and key(mpn) not in key(title) else mpn)


def place(card: dict, sim_id: str = "") -> Path:
    """La carpeta de una pieza: la que ya tiene o, si es nueva, la que le toca. Dos fabricantes pueden usar el mismo
    número de parte: el segundo lleva su nombre detrás."""
    name, maker = piece_name(card), str(card.get("manufacturer", ""))
    if not name:
        raise ValueError("no dice su número de parte (`mpn`)")
    there = {p.name.lower(): p for p in folders()}
    family = sim_id.split("/")[0]
    for option in (name, f"{name}-{clean(maker)}", f"{name}-{clean(maker)}-{family}"):
        path = there.get(option.lower())
        if path is None:
            return HOME / option
        old = read(path / CARD) if (path / CARD).is_file() else {}
        sim = read(path / SIM).get("id") if (path / SIM).is_file() else ""
        same = not old or key(old.get("manufacturer", "")) == key(maker) or "generico" in (key(old["manufacturer"]), key(maker))
        if same and (not sim or not sim_id or sim == sim_id):
            return path
    raise ValueError(f"ya hay otra pieza en {name}")


def read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("tiene que ser un objeto JSON")
    return data


def dump(data: dict) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def folders() -> list[Path]:
    return sorted((p for p in HOME.glob("*") if p.is_dir()), key=lambda p: p.name.lower())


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
def check_card(card: dict, has: set[str]) -> list[str]:
    out = [f"ficha.json: falta `{k}`" for k in ("name", "kind", "about", "manufacturer", "mpn", "license", "author")
           if not (isinstance(card.get(k), str) and card[k].strip())]
    kind = card.get("kind")
    if kind not in CLASSES:
        out.append(f"ficha.json: `kind` tiene que ser uno de {', '.join(CLASSES)}")
    if card.get("license") not in (None, LICENSE):
        out.append(f"ficha.json: `license` tiene que ser {LICENSE}")
    if not isinstance(card.get("aliases", []), list):
        out.append("ficha.json: `aliases` es una lista")
    if ("size" in card or MODEL in has) and not (_vector(card.get("size")) and min(card["size"]) > 0):
        out.append("ficha.json: `size` son tres medidas en milímetros")
    numbers = card.get(kind) if kind in BLOCKS else None
    if kind in BLOCKS:
        lacking = [k for k in BLOCKS[kind] if not isinstance(numbers, dict) or k not in numbers]
        if lacking:
            out.append(f"ficha.json: a `{kind}` le falta {', '.join(lacking)}")
    if kind == "board" and not card.get("board"):
        out.append("ficha.json: `board` es el nombre del compilador (arduino:avr:uno, esp32:esp32:esp32s3…)")

    pins = card.get("pins")
    if SIM in has and MODEL not in has:
        pass            # sus pines ya están en su simulación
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
    if SIM not in has and not (isinstance(figures, list) and figures):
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
        if MODEL in has and link.get("footprints") and not isinstance(link.get("pads"), dict):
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
    if OLD.resolve() in folder.parents:
        return ["esa es la ruta vieja: python tools/carpetas.py --convertir la pasa a Components/"]
    if folder.parent != HOME.resolve():
        return ["una pieza va en Components/<PIEZA>/"]
    out = []
    if not NAME.fullmatch(folder.name):
        out.append("el nombre de la carpeta lleva letras sin acentos, números, guiones y puntos")
    has = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    for name in sorted(has):
        where, _, file = name.rpartition("/")
        if name.startswith("3D/fuente/"):
            path = folder / name
            if path.suffix.lower() not in SOURCES or path.stat().st_size > 1_000_000:
                out.append(f"{name}: solo código, texto o imágenes de menos de 1 MB")
        elif file not in FILES.get(where, ()) and "*" + Path(file).suffix not in FILES.get(where, ()):
            out.append(f"{name} no va aquí: mira la lista de archivos de ORGANIZACION.md")
    for name, limit in MAX_KB.items():
        if name in has and (folder / name).stat().st_size > limit * 1024:
            out.append(f"{name} pesa más de {limit} kB")
    if VIEW in has and (folder / VIEW).read_bytes()[:3] != b"\xff\xd8\xff":
        out.append(f"{VIEW} no es un JPG")
    for name in sorted(has):
        if Path(name).suffix in TEXTS:
            words = (folder / name).read_text(encoding="utf-8", errors="replace")
            out += [f"{name} contiene {what}" for rx, what in PRIVATE if rx.search(words)]
    try:
        # Lo que sube KiCad AI trae solo su simulación: la ficha la escribe la CI al entrar.
        card = read(folder / CARD) if CARD in has else card_of(read(folder / SIM)) if SIM in has else None
    except (KeyError, ValueError) as err:
        return out + [f"ficha.json: {err}"]
    if card is None:
        return out + ["falta ficha.json"]
    out += check_card(card, has)
    name = piece_name(card)
    if name and folder.name != name and not folder.name.startswith(f"{name}-{clean(str(card.get('manufacturer')))}"):
        out.append(f"la carpeta tiene que llamarse {name}, como el número de parte de la ficha")
    if MODEL in has:
        out += check_model(folder / MODEL, card)
        out += [f"con {MODEL} va también {n}" for n in (VIEW, NOTES) if n not in has]
    elif SIM not in has:
        out.append(f"falta {MODEL} o {SIM}: una carpeta con solo la ficha no sirve de nada")
    if SIM in has:
        out += check_simulation(folder)
    return out


def check_together() -> list[str]:
    """Lo que solo se ve mirando todas a la vez."""
    out, names, ids = [], {}, {}
    for folder in folders():
        if (twin := names.setdefault(folder.name.lower(), folder.name)) != folder.name:
            out.append(f"{twin} y {folder.name} son la misma carpeta en Windows")
        sim = read(folder / SIM).get("id") if (folder / SIM).is_file() else None
        if sim and (twin := ids.setdefault(sim, folder.name)) != folder.name:
            out.append(f"{twin} y {folder.name} llevan la misma simulación, {sim}")
    if any(p.is_file() for p in OLD.rglob("*")):
        out.append("hay piezas en componentes/, la ruta vieja: python tools/carpetas.py --convertir")
    return out


def check_simulation(folder: Path) -> list[str]:
    """El contenido lo revisa validate.py; aquí, que un cambio se note en su versión.

    Una corrección llega a Sim/ o a parts/, que es donde la suben los KiCad AI ya instalados."""
    try:
        new = read(folder / SIM)
        copy = ROOT / "parts" / f"{new['id']}.json"
        old = read(copy) if copy.is_file() else None
    except (KeyError, ValueError) as err:
        return [f"simulacion.json: {err}"]
    if old and old != new and _version(new) == _version(old):
        return [f"simulacion.json cambió: sube su `version` por encima de {old['version']}"]
    return []


# ---- parts/ y Components/, siempre iguales ----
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


def _write(path: Path, text: str, done: list[str]) -> None:
    """Lo que hace la CI: solo se escribe si cambió."""
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        done.append(f"{path.relative_to(ROOT).as_posix()} al día")


def convert() -> list[str]:
    """componentes/<clase>/<pieza>/ -> Components/<PIEZA>/. Quien siga la guía anterior, o tenga una propuesta de antes
    del cambio, no tiene que rehacer nada."""
    done = []
    for folder in sorted(p for p in OLD.glob("*/*") if p.is_dir()):
        files = sorted(p for p in folder.rglob("*") if p.is_file())
        if not files:
            continue
        try:
            card = read(folder / "ficha.json") if (folder / "ficha.json").is_file() else \
                card_of(read(folder / "simulacion.json"))
            from desde_agent3d import NAMES
            if folder.name in NAMES and card.get("mpn") == card.get("name"):     # Agent3D no lo sabía y repitió el nombre
                card["manufacturer"], card["mpn"] = NAMES[folder.name]
                (folder / "ficha.json").write_text(dump(card), encoding="utf-8", newline="\n")
            sim = read(folder / "simulacion.json").get("id", "") if (folder / "simulacion.json").is_file() else ""
            home = place(card, sim)
        except (OSError, KeyError, ValueError) as err:
            done.append(f"✗ {folder.relative_to(ROOT).as_posix()} se queda: {err}")
            continue
        for path in files:
            name = path.relative_to(folder).as_posix()
            target = home / {"ficha.json": CARD, "simulacion.json": SIM}.get(name, f"3D/{name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            path.replace(target)
        shutil.rmtree(folder)
        done.append(f"{folder.relative_to(ROOT).as_posix()} -> {home.relative_to(ROOT).as_posix()}")
    for folder in sorted((p for p in OLD.rglob("*") if p.is_dir()), reverse=True) + [OLD]:
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    return done


def tidy() -> list[str]:
    """Todo a su sitio. Entre parts/ y Components/ manda la versión más alta y, si empatan, lo que subió KiCad AI."""
    done, homes = convert(), {}
    for path in HOME.glob("*/" + SIM):
        homes[read(path)["id"]] = path
    for path in sorted((ROOT / "parts").rglob("*.json")):
        record = read(path)
        home = homes.pop(record["id"], None)
        if home is None:
            folder = place(card_of(record), record["id"])
            (folder / SIM).parent.mkdir(parents=True, exist_ok=True)
            (folder / SIM).write_bytes(path.read_bytes())
            done.append(f"{(folder / SIM).relative_to(ROOT).as_posix()} creado")
        elif read(home) != record:
            new, old = (home, path) if _version(read(home)) > _version(record) else (path, home)
            old.write_bytes(new.read_bytes())
            done.append(f"{old.relative_to(ROOT).as_posix()} al día")
    for name, home in sorted(homes.items()):
        copy = ROOT / "parts" / f"{name}.json"
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(home.read_bytes())
        done.append(f"parts/{name}.json creado")
    for folder in folders():
        record = read(folder / SIM) if (folder / SIM).is_file() else None
        if record and not (folder / CARD).is_file():
            _write(folder / CARD, dump(card_of(record)), done)
        if not (folder / CARD).is_file():
            continue
        card = read(folder / CARD)
        if data := sim_data(card):
            _write(folder / "Sim/datos.json", dump(data), done)
        if links := datasheets(card, record):
            _write(folder / "Datasheet/README.md", links, done)
    return done


def sim_data(card: dict) -> dict:
    """Sim/datos.json: lo que hace falta para simular una pieza que no lleva modelo SPICE. Sale de la ficha."""
    kind = card.get("kind")
    if kind != "board" and kind not in BLOCKS:
        return {}
    pins = {name: {k: v for k, v in pin.items() if k != "at"} for name, pin in (card.get("pins") or {}).items()}
    return {"generado": "Lo escribe la CI con lo que dice ficha.json. Para cambiarlo, cambia la ficha.",
            **{k: card[k] for k in ("name", "kind", kind, "props", "joined") if card.get(k)}, "pins": pins}


def datasheets(card: dict, record: dict | None) -> str:
    """Datasheet/README.md: los enlaces. El PDF es del fabricante y aquí no se copia."""
    rows = []
    sheet = (record or {}).get("datasheet") or {}
    if sheet.get("url"):
        rows.append(f"- [Hoja de datos]({sheet['url']})" + (f", SHA-256 `{sheet['sha256']}`" if sheet.get("sha256") else ""))
    sources: dict[str, list[str]] = {}
    for figure in card.get("figures") or []:
        if figure.get("source"):
            sources.setdefault(figure["source"], []).append(figure["what"])
    rows += [f"- <{url}>: {'; '.join(what)}" for url, what in sources.items()]
    return f"# {card['name']}: de dónde salen sus datos\n\n" + "\n".join(rows) + "\n" if rows else ""


FAMILIES = {"nmos": "MOSFET de canal N", "pmos": "MOSFET de canal P", "npn": "Transistor NPN", "pnp": "Transistor PNP",
            "diode": "Diodo", "opamp": "Amplificador operacional", "ldo": "Regulador lineal"}
MARKS = "<!-- piezas: lo escribe la CI -->", "<!-- fin de piezas -->"


def readme(text: str) -> str:
    """El README con su tabla de piezas al día."""
    start, end = (text.index(mark) for mark in MARKS)
    rows = ["| Pieza | Qué es | Clase | 3D | Simulación | Símbolo | Huella |", "|---|---|---|:-:|:-:|:-:|:-:|"]
    for piece in index():
        home, files = f"Components/{piece['id']}", piece["files"]
        link = piece.get("kicad") or {}

        def cell(folder: str, stock: str = "", home=home, files=files, link=link) -> str:
            if any(f.startswith(folder + "/") for f in files):
                return f"[✓]({home}/{folder})"
            return "de KiCad" if link.get(stock) else ""
        what = piece["name"]
        if key(what) == key(piece["id"]):           # repetir el número de parte no dice nada
            what = read(HOME / piece["id"] / CARD).get("about", what).split(". ")[0]
            what = FAMILIES.get(what.split(" ")[0], what)
            what = (what if len(what) <= 90 else what[:90].rsplit(" ", 1)[0] + "…").replace("|", "/").replace("\n", " ")
        rows.append(f"| [**{piece['id']}**]({home}) | {what} | {piece['class']} | {cell('3D')} | {cell('Sim')} | "
                    f"{cell('Symbol', 'symbols')} | {cell('Footprint', 'footprints')} |")
    return f"{text[:start]}{MARKS[0]}\n" + "\n".join(rows) + f"\n{text[end:]}"


def index() -> list[dict]:
    """Lo que se publica de cada carpeta en index.json. `id` es el nombre de su carpeta en Components/."""
    out = []
    for folder in folders():
        if not (folder / CARD).is_file():
            continue
        card = read(folder / CARD)
        entry = {"id": folder.name, "class": CLASSES.get(card.get("kind"), ""),
                 **{k: card[k] for k in ("name", "kind", "manufacturer", "mpn", "aliases", "size", "board", "contains",
                                         "kicad", "author") if card.get(k)},
                 "files": sorted(n for p in folder.rglob("*") if p.is_file()
                                 and not (n := p.relative_to(folder).as_posix()).startswith("3D/fuente/"))}
        if (folder / SIM).is_file():
            entry["simulation"] = read(folder / SIM)["id"]
        out.append(entry)
    return out


def main(args: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args in (["--ordenar"], ["--convertir"]):
        done = tidy() if args == ["--ordenar"] else convert()
        print("\n".join(done) or "Todo estaba en su sitio")
        return 1 if any(line.startswith("✗") for line in done) else 0
    wrong, todo = 0, [Path(a) for a in args] or folders()
    for folder in todo:
        errors = check(folder) if folder.is_dir() else ["no existe"]
        wrong += bool(errors)
        print(("✗ " if errors else "✓ ") + (f"Components/{folder.name}" if folder.parent == HOME else folder.as_posix()))
        for error in errors:
            print(f"    {error}")
    together = [] if args else check_together()
    print("".join(f"✗ {error}\n" for error in together), end="")
    print(f"{len(todo) - wrong} de {len(todo)} carpetas correctas")
    return 1 if wrong or together else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
