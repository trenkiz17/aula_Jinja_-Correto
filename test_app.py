import tempfile
import unittest
from pathlib import Path

from napp import app

API = "/api/biblioteca"
BOOK = dict(isbn="978-8532530783", titulo="Dom Casmurro", autor="Machado de Assis",
            genero="Romance", ano_publicacao=1899, editora="Ática", paginas=256,
            status="disponivel", localizacao="A1")


class CatalogTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app.config.update(TESTING=True, ACERVO=Path(directory.name) / "books.json")
        self.client = app.test_client()

    def test_cycle(self):
        url = API + "/" + BOOK["isbn"]
        self.assertEqual(self.client.post(API, json=BOOK).status_code, 201)
        self.assertEqual(self.client.get(url).json, BOOK)
        self.assertEqual(self.client.put(url, json={"paginas": 12}).json["paginas"], 12)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_validation(self):
        self.client.post(API, json=BOOK)
        self.assertEqual(self.client.post(API, json=BOOK).status_code, 409)
        self.assertEqual(self.client.post(API, json=dict(BOOK, paginas=-1)).status_code, 422)
        self.assertEqual(self.client.get(API).json, [BOOK])

    def test_forms(self):
        self.assertEqual(self.client.get("/novo-livro").status_code, 200)
        self.assertEqual(self.client.post("/novo-livro", data=BOOK).status_code, 303)
        url = "/editar/" + BOOK["isbn"]
        self.assertIn(b"Editar livro", self.client.get(url).data)
        self.client.post(url, data={"titulo": "Memórias"})
        self.assertIn("Memórias", self.client.get("/?q=memorias").text)
        self.assertNotIn("Memórias", self.client.get("/biblioteca?status=indisponivel").text)

    def test_pages_and_genre(self):
        for i in range(13):
            data = dict(BOOK, isbn=str(9780000000000+i), ano_publicacao=2000+i)
            self.client.post(API, json=data)
        page = self.client.get("/?genero=Romance&ordem=ano").text
        self.assertEqual(page.count("<article>"), 12)
        self.assertIn("pagina=2", page)
        self.assertIn("genero=Romance", page)
        self.assertIn("Página 2 de 2", self.client.get("/?pagina=99").text)
        self.assertEqual(self.client.get(API+"?ordem=ano").json[0]["ano_publicacao"], 2012)
        self.assertEqual(self.client.get(API+"?genero=Poesia").json, [])
