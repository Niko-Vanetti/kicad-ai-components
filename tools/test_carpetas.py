"""python -m unittest discover -s tools    (no necesita nada instalado)"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carpetas  # noqa: E402

REAL = carpetas.HOME


class Base(unittest.TestCase):
    """Un repositorio de mentira con las piezas que pida cada prueba."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name, value in {"ROOT": self.root, "HOME": self.root / "Components", "OLD": self.root / "componentes"}.items():
            patcher = patch.object(carpetas, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def put(self, path: str, source) -> Path:
        out = self.root / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(source.read_bytes() if isinstance(source, Path) else
                        (source if isinstance(source, str) else json.dumps(source)).encode())
        return out

    def old_piece(self, piece: str, where: str) -> None:
        """Una pieza de verdad, puesta como estaba antes."""
        for path in (REAL / piece).rglob("*"):
            name = path.relative_to(REAL / piece).as_posix()
            if path.is_file() and (name == "ficha.json" or name.startswith("3D/")):
                self.put(f"componentes/{where}/{name.removeprefix('3D/')}", path)

    def record(self, **change) -> dict:
        return {**json.loads((REAL / "AO3400A/Sim/simulacion.json").read_text(encoding="utf-8")), **change}


class Names(unittest.TestCase):
    def test_como_los_escribe_el_fabricante(self):
        for mpn, want in {"LM317": "LM317", "LM317T/NOPB": "LM317T-NOPB", "AMS1117-3.3": "AMS1117-3.3", "MAX3232ECAE+": "MAX3232ECAE",
                          "Módulo L298N": "Modulo-L298N", "../x": "x", "a. - b.": "a-b"}.items():
            self.assertEqual(carpetas.piece_name({"mpn": mpn, "kind": "chip"}), want)
            self.assertRegex(want, carpetas.NAME)
        self.assertEqual(carpetas.piece_name({"mpn": "A000066", "name": "Arduino Uno R3", "kind": "board"}), "Arduino-Uno-R3")
        self.assertEqual(carpetas.piece_name({"mpn": "ESP32-P4-WIFI6", "name": "ESP32-P4-WIFI6 (Waveshare)", "kind": "board"}), "ESP32-P4-WIFI6")


class OldPaths(Base):
    def test_una_carpeta_vieja_va_a_su_sitio_sin_perder_nada(self):
        self.old_piece("MG90S", "motores/servo-mg90s")
        self.assertIn("ruta vieja", carpetas.check(self.root / "componentes/motores/servo-mg90s")[0])
        self.assertTrue(carpetas.check_together())
        self.assertEqual(carpetas.convert(), ["componentes/motores/servo-mg90s -> Components/MG90S"])
        self.assertFalse((self.root / "componentes").exists())
        for path in (REAL / "MG90S").rglob("*"):
            name = path.relative_to(REAL / "MG90S").as_posix()
            if path.is_file() and (name == "ficha.json" or name.startswith("3D/")):
                self.assertEqual((self.root / "Components/MG90S" / name).read_bytes(), path.read_bytes(), name)
        self.assertEqual(carpetas.check(self.root / "Components/MG90S"), [])
        self.assertEqual(carpetas.check_together() + carpetas.convert(), [])

    def test_lo_que_agent3d_manda_sin_numero_de_parte(self):
        self.old_piece("MG90S", "motores/servo-sg90")
        path = self.root / "componentes/motores/servo-sg90/ficha.json"
        path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "name": "Servo SG90", "mpn": "Servo SG90"}), encoding="utf-8")
        self.assertEqual(carpetas.convert(), ["componentes/motores/servo-sg90 -> Components/SG90"])

    def test_una_correccion_cae_en_la_pieza_que_ya_estaba(self):
        for path in (REAL / "MG90S").rglob("*"):
            if path.is_file():
                self.put(f"Components/MG90S/{path.relative_to(REAL / 'MG90S').as_posix()}", path)
        self.old_piece("MG90S", "motores/servo-mg90s")
        self.put("componentes/motores/servo-mg90s/NOTAS.md", "nuevas")
        carpetas.convert()
        self.assertEqual((self.root / "Components/MG90S/3D/NOTAS.md").read_text(), "nuevas")
        self.assertEqual([p.name for p in carpetas.folders()], ["MG90S"])

    def test_lo_que_no_se_sabe_que_es_se_queda_y_se_dice(self):
        self.put("componentes/motores/misterio/modelo.glb", "glTF")
        self.assertTrue(carpetas.convert()[0].startswith("✗"))
        self.assertTrue((self.root / "componentes/motores/misterio/modelo.glb").is_file())


class Tidy(Base):
    def test_lo_que_sube_kicad_ai_1_0_0_acaba_en_su_carpeta(self):
        record = self.record()
        self.put(f"parts/{record['id']}.json", record)
        carpetas.tidy()
        home = self.root / "Components/AO3400A"
        self.assertEqual(carpetas.read(home / "Sim/simulacion.json"), record)
        self.assertEqual(carpetas.read(home / "ficha.json")["mpn"], "AO3400A")
        self.assertTrue((home / "Datasheet/README.md").is_file())
        self.assertEqual(carpetas.check(home) + carpetas.check_together() + carpetas.tidy(), [])
        self.assertEqual(carpetas.index()[0]["simulation"], record["id"])

    def test_lo_que_sube_el_cliente_nuevo_llega_tambien_al_1_0_0(self):
        record = self.record()
        self.put("Components/AO3400A/Sim/simulacion.json", record)
        self.assertEqual(carpetas.check(self.root / "Components/AO3400A"), [])        # sin ficha: la pone la CI
        carpetas.tidy()
        self.assertEqual(carpetas.read(self.root / f"parts/{record['id']}.json"), record)
        self.assertTrue((self.root / "Components/AO3400A/ficha.json").is_file())

    def test_dos_marcas_con_el_mismo_numero(self):
        for maker in ("Marca Uno", "Marca Dos"):
            name = maker.lower().replace(" ", "-")
            self.put(f"parts/nmos/{name}/ao3400a.json", self.record(id=f"nmos/{name}/ao3400a", manufacturer=maker))
        carpetas.tidy()
        self.assertEqual([p.name for p in carpetas.folders()], ["AO3400A", "AO3400A-Marca-Uno"])
        for folder in carpetas.folders():
            self.assertEqual(carpetas.check(folder), [])

    def test_manda_la_version_mas_alta(self):
        record = self.record()
        self.put(f"parts/{record['id']}.json", record)
        carpetas.tidy()
        self.put("Components/AO3400A/Sim/simulacion.json", self.record(package="otro"))
        self.assertIn("sube su `version`", carpetas.check(self.root / "Components/AO3400A")[-1])
        self.put("Components/AO3400A/Sim/simulacion.json", self.record(package="otro", version="9.0.0"))
        carpetas.tidy()
        self.assertEqual(carpetas.read(self.root / f"parts/{record['id']}.json")["version"], "9.0.0")

    def test_una_correccion_del_1_0_0_pasa_la_revision(self):
        record = self.record()
        self.put(f"parts/{record['id']}.json", record)
        carpetas.tidy()
        self.put(f"parts/{record['id']}.json", self.record(version="9.0.0"))
        self.assertEqual(carpetas.check(self.root / "Components/AO3400A"), [])
        carpetas.tidy()
        self.assertEqual(carpetas.read(self.root / "Components/AO3400A/Sim/simulacion.json")["version"], "9.0.0")

    def test_se_nota_lo_que_esta_fuera_de_sitio(self):
        self.put("Components/AO3400A/Sim/simulacion.json", self.record())
        self.put("Components/AO3400A/modelo.glb", "glTF")
        self.put("Components/OTRA/Sim/simulacion.json", self.record())
        self.assertIn("modelo.glb no va aquí", carpetas.check(self.root / "Components/AO3400A")[0])
        self.assertIn("tiene que llamarse AO3400A", " ".join(carpetas.check(self.root / "Components/OTRA")))
        self.assertIn("misma simulación", carpetas.check_together()[0])


if __name__ == "__main__":
    unittest.main()
