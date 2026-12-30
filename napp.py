"""Catálogo local para uma instância Flask."""
from pathlib import Path
from threading import RLock
from unicodedata import normalize
import re

from flask import Flask, render_template, request, redirect, url_for
import dados

app = Flask(__name__)
app.config["ACERVO"] = Path(app.root_path) / "arquivos" / "biblioteca.json"
lock = RLock()
fields = {"isbn": "ISBN", "titulo": "Título", "autor": "Autor", "genero": "Gênero",
          "ano_publicacao": "Ano de publicação", "paginas": "Páginas",
          "editora": "Editora", "localizacao": "Localização"}
statuses = {"disponivel": "Disponível", "indisponivel": "Indisponível"}


def fold(text):
    return normalize("NFKD", text).encode("ascii", "ignore").decode().casefold()


def catalog():
    return dados.load(app.config["ACERVO"])


def lookup(books, isbn):
    return next((b for b in books if b["isbn"] == isbn), None)


def search(books=None):
    query = fold(request.args.get("q", "").strip())
    status = request.args.get("status")
    genre = request.args.get("genero")
    results = [b for b in (catalog() if books is None else books)
            if (not genre or b["genero"] == genre) and (not status or b["status"] == status)
            and query in fold(" ".join(str(b[k]) for k in ("titulo", "autor", "genero", "isbn")))]

    order = request.args.get("ordem")
    if order == "titulo":
        results.sort(key=lambda b: fold(b["titulo"]))
    elif order == "ano":
        results.sort(key=lambda b: (-int(b["ano_publicacao"]), fold(b["titulo"])))
    return results


def validate(payload, previous=None):
    if not isinstance(payload, dict):
        raise ValueError("Informe um objeto JSON.")
    book = dict(previous or {})
    for key, label in fields.items():
        value = payload.get(key, book.get(key, ""))
        if type(value) not in (str, int) or not str(value).strip() or len(str(value)) > 200:
            raise ValueError(f"Confira o campo {label}.")
        book[key] = str(value).strip()
    if not re.fullmatch(r"[0-9][0-9Xx-]{8,19}", book["isbn"]):
        raise ValueError("Confira o formato do ISBN.")
    if previous and previous["isbn"] != book["isbn"]:
        raise ValueError("O ISBN identifica o livro e não pode mudar.")
    for key, limit in (("paginas", 99999), ("ano_publicacao", 9999)):
        if not book[key].isdecimal() or not 1 <= int(book[key]) <= limit:
            raise ValueError(f"Confira o campo {fields[key]}.")
        book[key] = int(book[key])
    book["status"] = payload.get("status", book.get("status", "disponivel"))
    if book["status"] not in tuple(statuses):
        raise ValueError("Escolha uma disponibilidade válida.")
    return book


def write(payload, isbn=None, remove=False):
    with lock:
        books = catalog()
        old = lookup(books, isbn)
        if isbn is not None and old is None:
            return {"erro": "Livro não encontrado."}, 404
        if remove:
            books.remove(old)
            dados.save(app.config["ACERVO"], books)
            return "", 204
        try:
            book = validate(payload, old)
        except ValueError as exc:
            return {"erro": str(exc)}, 422
        if old:
            old.update(book)
        else:
            code = book["isbn"].replace("-", "").upper()
            if any(b["isbn"].replace("-", "").upper() == code for b in books):
                return {"erro": "Este ISBN já existe no acervo."}, 409
            books.append(book)
        dados.save(app.config["ACERVO"], books)
        return book, 200 if old else 201


@app.get("/")
@app.get("/biblioteca")
def home():
    books = catalog()
    matched = search(books)
    genres = sorted({book["genero"] for book in books}, key=fold)
    pages = max(1, (len(matched) + 11) // 12)
    page = min(pages, max(1, request.args.get("pagina", 1, type=int)))
    filters = {k: request.args[k] for k in ("q", "genero", "status", "ordem") if request.args.get(k)}
    return render_template("index.html", books=matched[(page-1)*12:page*12], statuses=statuses,
                           genres=genres, total=len(matched), page=page, pages=pages, filters=filters)


@app.route("/novo-livro", methods=["GET", "POST"])
@app.route("/editar/<isbn>", methods=["GET", "POST"])
def form(isbn=None):
    book = lookup(catalog(), isbn) if isbn else {}
    if book is None:
        return "Livro não encontrado", 404
    error, status = "", 200
    if request.method == "POST":
        book = request.form.to_dict()
        result, status = write(book, isbn)
        if status < 300:
            return redirect(url_for("home"), 303)
        error = result["erro"]
    return render_template("editar_livro.html" if isbn else "form_livro.html",
                           book=book, fields=fields, statuses=statuses, error=error), status


@app.route("/api/biblioteca", methods=["GET", "POST"])
def collection():
    if request.method == "GET":
        return search()
    return write(request.get_json())


@app.route("/api/biblioteca/<isbn>", methods=["GET", "PUT", "DELETE"])
def resource(isbn):
    if request.method == "DELETE":
        return write(None, isbn, remove=True)
    if request.method == "PUT":
        return write(request.get_json(), isbn)
    book = lookup(catalog(), isbn)
    return book or ({"erro": "Livro não encontrado."}, 404)


if __name__ == "__main__":
    app.run()
