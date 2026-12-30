# Entrelinhas · Biblioteca em Flask

Catálogo local com 52 registros de exemplo, busca sem acentos e filtro de disponibilidade. Cada ficha mostra ISBN, ano, editora, número de páginas e localização. Os formulários e a API compartilham as mesmas validações.

## Executar com Python 3.10+

```sh
python -m venv .venv
# Linux e macOS
source .venv/bin/activate
# No PowerShell, use .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest -v
python napp.py
```

Abra http://127.0.0.1:5000 e pesquise por **machado**. Expanda a ficha de um livro ou edite a disponibilidade.

## API JSON

| Método | Caminho | Resultado |
| --- | --- | --- |
| GET | /api/biblioteca?q=machado&status=disponivel | Lista filtrada |
| GET | /api/biblioteca/978-8532530783 | Ficha individual |
| POST | /api/biblioteca | Novo registro, 201 |
| PUT | /api/biblioteca/{isbn} | Atualização dos campos enviados, 200 |
| DELETE | /api/biblioteca/{isbn} | Remoção, 204 |

Use o formato de um registro de [biblioteca.json](arquivos/biblioteca.json) para cadastrar outro ISBN. O servidor retorna 404 para um registro ausente, 409 para ISBN duplicado e 422 para campos inválidos.

Projeto de estudo para execução local em um único processo, sem autenticação. Alterações são salvas no arquivo JSON. Os testes usam diretórios temporários e preservam o acervo de exemplo.

## Navegação no catálogo

Cada página mostra até 12 fichas. A busca conserva gênero, disponibilidade e ordenação entre páginas. A API aceita os parâmetros `genero`, `ordem=titulo` e `ordem=ano` e mantém a lista completa para os clientes existentes.
