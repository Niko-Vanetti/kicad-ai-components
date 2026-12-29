"""Genera lo que cada pieza lleva para KiCad y para ngspice, para quien lo quiera usar sin la extensión:

    Components/<PIEZA>/Symbol/*.kicad_sym, Footprint/*.kicad_mod y 3D/*.wrl    si KiCad no trae la pieza
    Components/<PIEZA>/Sim/*.lib                                              si su modelo es un archivo aparte

Una huella que solo dice su número de LCSC no se publica aquí: ese dibujo es de EasyEDA y la
extensión lo baja en cada equipo. De esas piezas se genera el símbolo y el cuerpo 3D.

    python tools/build_files.py
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from carpetas import HOME, SIM


def _put(path: Path, text: str) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build(folder: Path) -> bool:
    """Los archivos de una pieza. KICAD_AI_HOME apunta a una carpeta vacía."""
    from kicad_ai.components.kicad_link import sim_fields, spice_of
    from kicad_ai.components.record import ComponentRecord
    from kicad_ai.modules.kicad_libs import LibIndex
    from kicad_ai.parts import shelf
    from kicad_ai.parts.body import body_wrl
    from kicad_ai.parts.symbol import symbol_text
    rec = ComponentRecord.from_dict(json.loads((folder / SIM).read_text(encoding="utf-8")))
    fields, name, url = sim_fields(rec), shelf.safe_name(rec.mpn), rec.datasheet.get("url", "")
    if "Sim.Library" in fields:
        _put(folder / "Sim" / f"{name}.lib", f"* {rec.manufacturer} {rec.mpn} ({rec.id} v{rec.version})\n" + spice_of(rec))
    if not rec.cad:
        return "Sim.Library" in fields
    if rec.cad["footprint"].get("pads"):
        made = shelf.make(rec.mpn, rec.cad, LibIndex(use_global=False), url, fields)
        if not made["ok"]:
            raise SystemExit(f"{rec.id}: {made['errors']}")
        text = (shelf.footprints_dir() / f"{name}.kicad_mod").read_text(encoding="utf-8")
        # En vez de la carpeta de este equipo, una variable de KiCad que apunta a Components/
        _put(folder / "Footprint" / f"{name}.kicad_mod",
             text.replace(shelf.models_dir().as_posix(), "${KICAD_AI_3D}/" + folder.name + "/3D"))
        _put(folder / "3D" / f"{name}.wrl", (shelf.models_dir() / f"{name}.wrl").read_text(encoding="utf-8"))
    else:
        shelf.save_symbol(name, symbol_text(name, rec.cad["pins"], rec.cad.get("prefix") or "U",
                                            rec.cad["footprint"].get("kicad", ""), url,
                                            rec.cad.get("description", ""), fields))
        if rec.cad["body"].get("h") and rec.cad["body"].get("w"):
            _put(folder / "3D" / f"{name}.wrl", body_wrl([], rec.cad["body"]))
    _put(folder / "Symbol" / f"{name}.kicad_sym", shelf.symbols_file().read_text(encoding="utf-8"))
    return True


if __name__ == "__main__":
    done = []
    for path in sorted(HOME.glob("*/" + SIM)):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["KICAD_AI_HOME"] = tmp
            if build(path.parent.parent):
                done.append(path.parent.parent.name)
    print("\n".join(done) or "Ninguna pieza necesita archivos propios")
