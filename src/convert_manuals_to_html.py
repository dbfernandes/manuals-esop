import argparse
import base64
import html
import os
import sys
import time
from pathlib import Path
from urllib.parse import quote


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_DIR = PROJECT_ROOT / "manuals"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "manuals_html"
DEFAULT_MODE = "pdfjs"
PDFJS_DIR = PROJECT_ROOT / "pdfjs"
PDFJS_LIBRARY = "pdf.min.js"
PDFJS_WORKER = "pdf.worker.min.js"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera arquivos HTML para os PDFs de manuais."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help=f"Diretorio com PDFs de entrada. Padrao: {DEFAULT_INPUT_DIR}",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Diretorio de saida dos HTMLs. Padrao: {DEFAULT_OUTPUT_DIR}",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Recria HTMLs mesmo quando o arquivo de saida ja existe.",
    )
    parser.add_argument(
        "--mode",
        choices=("pdfjs", "viewer", "docling"),
        default=DEFAULT_MODE,
        help=(
            "pdfjs cria um carrossel proprio com texto selecionavel; "
            "viewer embute o PDF original usando o navegador; "
            "docling extrai conteudo para HTML semantico. Padrao: pdfjs."
        ),
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=1.5,
        help="Escala inicial de renderizacao das paginas no modo pdfjs. Padrao: 1.5.",
    )
    parser.add_argument(
        "--image-mode",
        choices=("embedded", "referenced", "placeholder"),
        default="embedded",
        help="Usado apenas em --mode docling. Padrao: embedded.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Converte somente os primeiros N PDFs, util para teste rapido.",
    )
    return parser.parse_args()


def output_path_for(pdf_path: Path, input_dir: Path, output_dir: Path) -> Path:
    relative = pdf_path.relative_to(input_dir)
    return output_dir / relative.with_suffix(".html")


def html_pdf_href(pdf_path: Path, html_path: Path) -> str:
    relative_pdf_path = os.path.relpath(pdf_path, start=html_path.parent)
    return quote(Path(relative_pdf_path).as_posix())


def html_asset_href(asset_path: Path, html_path: Path) -> str:
    relative_asset_path = os.path.relpath(asset_path, start=html_path.parent)
    return quote(Path(relative_asset_path).as_posix())


def ensure_pdfjs_assets() -> tuple[Path, Path]:
    library_path = PDFJS_DIR / PDFJS_LIBRARY
    worker_path = PDFJS_DIR / PDFJS_WORKER

    missing_assets = [
        asset for asset in (library_path, worker_path) if not asset.is_file()
    ]
    if missing_assets:
        missing = ", ".join(str(asset) for asset in missing_assets)
        raise FileNotFoundError(
            f"Arquivos do PDF.js nao encontrados: {missing}. "
            "Baixe pdf.min.js e pdf.worker.min.js para pdfjs/."
        )

    return library_path, worker_path


def write_pdfjs_carousel_html(
    pdf_path: Path,
    html_path: Path,
    scale: float,
) -> bool:
    library_path, worker_path = ensure_pdfjs_assets()
    title = html.escape(pdf_path.stem)
    library_href = html_asset_href(library_path, html_path)
    worker_href = html_asset_href(worker_path, html_path)
    pdf_base64 = base64.b64encode(pdf_path.read_bytes()).decode("ascii")

    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(
        f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    html,
    body {{
      min-height: 100%;
      margin: 0;
      background: #ffffff;
      color: #222222;
      font: 14px/1.4 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}

    body {{
      min-height: 100vh;
    }}

    .page-control {{
      position: absolute;
      top: 50%;
      z-index: 5;
      width: 44px;
      height: 56px;
      border: 0;
      border-radius: 0;
      background: rgba(32, 36, 39, 0.72);
      color: #ffffff;
      font: 700 26px/1 system-ui, sans-serif;
      cursor: pointer;
      transform: translateY(-50%);
    }}

    .page-control:hover:not(:disabled) {{
      background: rgba(32, 36, 39, 0.88);
    }}

    .page-control:disabled {{
      opacity: 0;
      cursor: default;
      pointer-events: none;
    }}

    .page-control.prev {{
      left: 0;
    }}

    .page-control.next {{
      right: 0;
    }}

    .page-status {{
      position: absolute;
      left: 50%;
      bottom: 12px;
      z-index: 5;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(32, 36, 39, 0.72);
      color: #ffffff;
      min-width: 92px;
      text-align: center;
      font-weight: 600;
      transform: translateX(-50%);
    }}

    .stage {{
      min-height: 100vh;
      overflow: auto;
      display: grid;
      justify-items: center;
      align-items: start;
      padding: 18px;
      box-sizing: border-box;
    }}

    .page {{
      position: relative;
      background: white;
    }}

    canvas {{
      display: block;
    }}

    .textLayer {{
      position: absolute;
      inset: 0;
      overflow: hidden;
      opacity: 1;
      line-height: 1;
      text-align: initial;
      text-size-adjust: none;
      forced-color-adjust: none;
      transform-origin: 0 0;
    }}

    .textLayer span,
    .textLayer br {{
      position: absolute;
      color: transparent;
      white-space: pre;
      cursor: text;
      transform-origin: 0% 0%;
    }}

    .textLayer ::selection {{
      background: rgba(0, 95, 255, 0.28);
    }}

    .loading,
    .error {{
      padding: 24px;
      color: #222222;
    }}
  </style>
</head>
<body>
  <main class="stage">
    <div id="message" class="loading">Carregando...</div>
    <div id="page" class="page" hidden>
      <button type="button" id="prevPage" class="page-control prev" aria-label="Pagina anterior" title="Pagina anterior">&lt;</button>
      <canvas id="canvas"></canvas>
      <div id="textLayer" class="textLayer"></div>
      <button type="button" id="nextPage" class="page-control next" aria-label="Proxima pagina" title="Proxima pagina">&gt;</button>
      <div class="page-status"><span id="pageNum">1</span> / <span id="pageCount">...</span></div>
    </div>
  </main>

  <script src="{library_href}"></script>
  <script>
    pdfjsLib.GlobalWorkerOptions.workerSrc = "{worker_href}";

    const pdfBase64 = "{pdf_base64}";
    const defaultScale = {scale};
    const pageBox = document.getElementById("page");
    const canvas = document.getElementById("canvas");
    const textLayer = document.getElementById("textLayer");
    const message = document.getElementById("message");
    const pageNum = document.getElementById("pageNum");
    const pageCount = document.getElementById("pageCount");
    const prevPage = document.getElementById("prevPage");
    const nextPage = document.getElementById("nextPage");

    let pdfDoc = null;
    let currentPage = 1;
    let rendering = false;
    let pendingPage = null;

    function base64ToBytes(value) {{
      const binary = atob(value);
      const bytes = new Uint8Array(binary.length);
      for (let index = 0; index < binary.length; index += 1) {{
        bytes[index] = binary.charCodeAt(index);
      }}
      return bytes;
    }}

    function updateControls() {{
      pageNum.textContent = currentPage;
      pageCount.textContent = pdfDoc ? pdfDoc.numPages : "...";
      prevPage.disabled = !pdfDoc || currentPage <= 1;
      nextPage.disabled = !pdfDoc || currentPage >= pdfDoc.numPages;
    }}

    async function renderPage(number) {{
      rendering = true;
      updateControls();
      const page = await pdfDoc.getPage(number);
      const viewport = page.getViewport({{ scale: defaultScale }});
      const pixelRatio = window.devicePixelRatio || 1;
      const context = canvas.getContext("2d");

      canvas.width = Math.floor(viewport.width * pixelRatio);
      canvas.height = Math.floor(viewport.height * pixelRatio);
      canvas.style.width = `${{viewport.width}}px`;
      canvas.style.height = `${{viewport.height}}px`;
      pageBox.style.width = `${{viewport.width}}px`;
      pageBox.style.height = `${{viewport.height}}px`;
      textLayer.style.width = `${{viewport.width}}px`;
      textLayer.style.height = `${{viewport.height}}px`;
      textLayer.textContent = "";

      await page.render({{
        canvasContext: context,
        viewport,
        transform: pixelRatio !== 1 ? [pixelRatio, 0, 0, pixelRatio, 0, 0] : null,
      }}).promise;

      const textContent = await page.getTextContent();
      await pdfjsLib.renderTextLayer({{
        textContentSource: textContent,
        container: textLayer,
        viewport,
        textDivs: [],
      }}).promise;

      message.hidden = true;
      pageBox.hidden = false;
      rendering = false;

      if (pendingPage !== null) {{
        const next = pendingPage;
        pendingPage = null;
        await renderPage(next);
      }}
    }}

    function queueRenderPage(number) {{
      currentPage = Math.min(Math.max(number, 1), pdfDoc.numPages);
      updateControls();
      if (rendering) {{
        pendingPage = currentPage;
      }} else {{
        renderPage(currentPage);
      }}
    }}

    prevPage.addEventListener("click", () => queueRenderPage(currentPage - 1));
    nextPage.addEventListener("click", () => queueRenderPage(currentPage + 1));
    window.addEventListener("keydown", (event) => {{
      if (event.key === "ArrowLeft") queueRenderPage(currentPage - 1);
      if (event.key === "ArrowRight") queueRenderPage(currentPage + 1);
    }});

    pdfjsLib.getDocument({{ data: base64ToBytes(pdfBase64) }}).promise
      .then((doc) => {{
        pdfDoc = doc;
        updateControls();
        return renderPage(currentPage);
      }})
      .catch((error) => {{
        message.hidden = false;
        message.className = "error";
        message.textContent = `Erro ao carregar PDF: ${{error.message}}`;
      }});
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )
    print(f"OK    {pdf_path} -> {html_path}", flush=True)
    return True


def write_pdf_viewer_html(pdf_path: Path, html_path: Path) -> bool:
    title = html.escape(pdf_path.stem)
    pdf_href = html_pdf_href(pdf_path, html_path)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(
        f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    html,
    body {{
      width: 100%;
      height: 100%;
      margin: 0;
      background: #2f3437;
    }}

    object {{
      display: block;
      width: 100%;
      height: 100vh;
      border: 0;
    }}

    .fallback {{
      box-sizing: border-box;
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 24px;
      color: #f7f7f7;
      font: 16px/1.5 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      text-align: center;
    }}

    .fallback a {{
      color: #9ed0ff;
    }}
  </style>
</head>
<body>
  <object data="{pdf_href}" type="application/pdf">
    <div class="fallback">
      <p>Seu navegador nao exibiu o PDF embutido. <a href="{pdf_href}">Abrir o PDF original</a>.</p>
    </div>
  </object>
</body>
</html>
""",
        encoding="utf-8",
    )
    print(f"OK    {pdf_path} -> {html_path}", flush=True)
    return True


def convert_pdf_with_docling(
    converter: object,
    pdf_path: Path,
    html_path: Path,
    image_mode: object,
) -> bool:
    from docling.datamodel.base_models import ConversionStatus

    start = time.monotonic()
    result = converter.convert(pdf_path, raises_on_error=False)

    if result.status not in {ConversionStatus.SUCCESS, ConversionStatus.PARTIAL_SUCCESS}:
        print(f"ERRO  {pdf_path}: status={result.status.value}", file=sys.stderr)
        return False

    html_path.parent.mkdir(parents=True, exist_ok=True)
    result.document.save_as_html(html_path, image_mode=image_mode, html_lang="pt-BR")
    elapsed = time.monotonic() - start
    print(f"OK    {pdf_path} -> {html_path} ({elapsed:.1f}s)", flush=True)
    return True


def build_docling_converter() -> tuple[object, object]:
    from docling.document_converter import DocumentConverter
    from docling_core.types.doc import ImageRefMode

    return DocumentConverter(), ImageRefMode


def main() -> int:
    args = parse_args()
    input_dir = args.input_dir
    output_dir = args.output_dir

    if not input_dir.is_dir():
        print(f"Diretorio de entrada nao encontrado: {input_dir}", file=sys.stderr)
        return 2

    pdf_paths = sorted(input_dir.rglob("*.pdf"))
    if args.limit is not None:
        pdf_paths = pdf_paths[: args.limit]

    if not pdf_paths:
        print(f"Nenhum PDF encontrado em {input_dir}", file=sys.stderr)
        return 1

    converter = None
    image_mode = None
    if args.mode == "docling":
        converter, image_ref_mode = build_docling_converter()
        image_mode = image_ref_mode(args.image_mode)

    converted = 0
    skipped = 0
    failed = 0

    for index, pdf_path in enumerate(pdf_paths, start=1):
        html_path = output_path_for(pdf_path, input_dir, output_dir)
        prefix = f"[{index}/{len(pdf_paths)}]"

        if html_path.exists() and not args.overwrite:
            skipped += 1
            print(f"{prefix} SKIP  {html_path} ja existe", flush=True)
            continue

        print(f"{prefix} Gerando {html_path}", flush=True)
        try:
            if args.mode == "pdfjs":
                ok = write_pdfjs_carousel_html(
                    pdf_path,
                    html_path,
                    args.scale,
                )
            elif args.mode == "viewer":
                ok = write_pdf_viewer_html(pdf_path, html_path)
            else:
                ok = convert_pdf_with_docling(converter, pdf_path, html_path, image_mode)

            if ok:
                converted += 1
            else:
                failed += 1
        except KeyboardInterrupt:
            print("\nInterrompido pelo usuario.", file=sys.stderr)
            return 130
        except Exception as exc:
            failed += 1
            print(f"ERRO  {pdf_path}: {exc}", file=sys.stderr)

    print(
        f"Concluido: {converted} convertido(s), {skipped} ignorado(s), "
        f"{failed} erro(s). Saida: {output_dir}",
        flush=True,
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
