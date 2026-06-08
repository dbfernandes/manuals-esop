# Manuals ESOP

Scripts para transformar a planilha de manuais em JSON e gerar arquivos HTML a partir dos PDFs de manuais.

## Estrutura

- `src/esop_csv_to_json.py`: converte `manuals.csv` em `manuals.json`.
- `src/convert_manuals_to_html.py`: gera HTMLs para os PDFs em `manuals/`.
- `manuals.csv`: planilha de entrada.
- `manuals.json`: JSON gerado a partir da planilha.
- `manuals/`: PDFs de entrada.
- `manuals_html/`: HTMLs gerados.
- `pdfjs/`: arquivos estáticos do PDF.js usados no modo padrão de conversão.

## Instalação

O fluxo padrão usa apenas a biblioteca padrão do Python e os arquivos já presentes em `pdfjs/`.

Para usar o modo `docling`, instale as dependências:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Gerar o JSON

Execute a partir da raiz do projeto:

```bash
python3 src/esop_csv_to_json.py
```

Esse comando lê `manuals.csv`, ignora as famílias configuradas no script e escreve `manuals.json`.

## Gerar HTMLs dos PDFs

Modo padrão, usando PDF.js:

```bash
python3 src/convert_manuals_to_html.py
```

Por padrão, o script lê PDFs de `manuals/` e grava os HTMLs em `manuals_html/`.

Para recriar arquivos que já existem:

```bash
python3 src/convert_manuals_to_html.py --overwrite
```

Para testar com poucos arquivos:

```bash
python3 src/convert_manuals_to_html.py --limit 5
```

Para embutir o PDF no visualizador nativo do navegador:

```bash
python3 src/convert_manuals_to_html.py --mode viewer
```

Para converter com Docling:

```bash
python3 src/convert_manuals_to_html.py --mode docling
```

## Opções úteis

```bash
python3 src/convert_manuals_to_html.py --help
```

Principais opções:

- `--input-dir`: diretório dos PDFs de entrada.
- `--output-dir`: diretório dos HTMLs gerados.
- `--overwrite`: recria HTMLs existentes.
- `--mode`: escolhe entre `pdfjs`, `viewer` e `docling`.
- `--scale`: escala inicial das páginas no modo `pdfjs`.
- `--limit`: converte apenas os primeiros N PDFs.
