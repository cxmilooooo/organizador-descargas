import tempfile
import unittest
from pathlib import Path

import organizador as org


class OrganizadorTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def crear(self, nombre: str, contenido: bytes = b"x") -> Path:
        ruta = self.carpeta / nombre
        ruta.write_bytes(contenido)
        return ruta

    def test_clasifica_por_extension(self) -> None:
        self.assertEqual(org.categoria_de(Path("foto.JPG")), "Imagenes")
        self.assertEqual(org.categoria_de(Path("informe.pdf")), "Documentos")
        self.assertEqual(org.categoria_de(Path("sin_extension")), org.OTROS)

    def test_planifica_sin_mover_nada(self) -> None:
        origen = self.crear("foto.jpg")
        movimientos = org.planificar(self.carpeta)
        self.assertEqual(len(movimientos), 1)
        self.assertTrue(origen.exists())
        self.assertIn("Imagenes", movimientos[0].destino)

    def test_ignora_ocultos_y_descargas_incompletas(self) -> None:
        self.crear(".oculto.pdf")
        self.crear("video.mp4.crdownload")
        self.crear("bueno.pdf")
        movimientos = org.planificar(self.carpeta)
        self.assertEqual([Path(m.origen).name for m in movimientos], ["bueno.pdf"])

    def test_duplicados_exactos_van_aparte(self) -> None:
        self.crear("a.pdf", b"mismo")
        self.crear("b.pdf", b"mismo")
        destinos = [Path(m.destino).parent.name for m in org.planificar(self.carpeta)]
        self.assertIn(org.DUPLICADOS, destinos)
        self.assertEqual(destinos.count(org.DUPLICADOS), 1)

    def test_nombres_repetidos_no_se_pisan(self) -> None:
        # Mismo nombre en la misma categoría, contenido distinto.
        self.crear("doc.pdf", b"uno")
        carpeta_pdf = self.carpeta / "Documentos"
        carpeta_pdf.mkdir()
        (carpeta_pdf / "doc.pdf").write_bytes(b"ya estaba")
        self.crear("doc (2).pdf", b"dos")
        movimientos = org.planificar(self.carpeta)
        destinos = [m.destino for m in movimientos]
        self.assertEqual(len(destinos), len(set(destinos)))
        self.assertTrue(all(not Path(d).exists() for d in destinos))

    def test_aplicar_y_deshacer(self) -> None:
        origen = self.crear("foto.png")
        movimientos = org.planificar(self.carpeta)
        org.aplicar(self.carpeta, movimientos)
        self.assertFalse(origen.exists())
        self.assertTrue((self.carpeta / "Imagenes" / "foto.png").exists())

        revertidos = org.deshacer(self.carpeta)
        self.assertEqual(revertidos, 1)
        self.assertTrue(origen.exists())
        self.assertFalse((self.carpeta / "Imagenes" / "foto.png").exists())

    def test_carpeta_inexistente_falla(self) -> None:
        with self.assertRaises(FileNotFoundError):
            org.planificar(self.carpeta / "no_existe")


if __name__ == "__main__":
    unittest.main()
