import html
import re
import subprocess
import tempfile
from pathlib import Path


def main():
    base = Path(__file__).resolve().parent
    mermaid = Path.home() / ".cache/mermaid/mermaid.min.js"
    chromes = sorted((Path.home() / ".cache/puppeteer/chrome").glob("*/chrome-linux64/chrome"))
    if not chromes or not mermaid.is_file():
        raise FileNotFoundError("Chrome local et ~/.cache/mermaid/mermaid.min.js sont requis.")
    source = (base / "pipeline.mmd").read_text(encoding="utf-8")
    page = (
        '<!doctype html><html><head><meta charset="utf-8">'
        '<style>html,body{margin:0;background:white}</style></head><body>'
        f'<div id="pipeline" class="mermaid">{html.escape(source)}</div>'
        f'<script src="{mermaid.as_uri()}"></script>'
        "<script>mermaid.initialize({startOnLoad:false,theme:'base',"
        "themeVariables:{fontFamily:'Arial, sans-serif',fontSize:'18px'},"
        "flowchart:{htmlLabels:false}});"
        "mermaid.run({nodes:[document.getElementById('pipeline')]}).then(()=>{"
        "const svg=document.querySelector('svg'),vb=svg.viewBox.baseVal;"
        "svg.setAttribute('width',vb.width);svg.setAttribute('height',vb.height);"
        "svg.style.maxWidth='none';svg.style.display='block';"
        "const style=document.createElement('style');"
        "style.textContent='@page{size:'+Math.ceil(vb.width)+'px '+Math.ceil(vb.height)+'px;margin:0}';"
        "document.head.appendChild(style);document.body.dataset.ready='true';"
        "document.body.dataset.width=Math.ceil(vb.width);"
        "document.body.dataset.height=Math.ceil(vb.height);"
        "}).catch(e=>{document.body.dataset.error=e.message;});</script></body></html>"
    )
    flags = [
        str(chromes[-1]), "--headless=new", "--no-sandbox", "--disable-gpu",
        "--disable-background-networking", "--disable-component-update",
        "--no-first-run", "--disable-sync", "--allow-file-access-from-files",
        "--host-resolver-rules=MAP * ~NOTFOUND", "--virtual-time-budget=10000",
    ]
    with tempfile.TemporaryDirectory(dir=base) as dossier:
        fichier = Path(dossier) / "pipeline.html"
        fichier.write_text(page, encoding="utf-8")
        rendu = subprocess.run(
            flags + ["--dump-dom", fichier.as_uri()],
            check=True, capture_output=True, text=True, timeout=120,
        ).stdout
        if 'data-ready="true"' not in rendu:
            erreur = re.search(r'data-error="([^"]*)"', rendu)
            raise RuntimeError(f"Échec du rendu Mermaid : {erreur.group(1) if erreur else 'SVG non prêt'}")
        largeur = int(re.search(r'data-width="(\d+)"', rendu).group(1))
        hauteur = int(re.search(r'data-height="(\d+)"', rendu).group(1))
        subprocess.run(
            flags + ["--no-pdf-header-footer", f"--print-to-pdf={base / 'pipeline.pdf'}", fichier.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        image = base.parent / "images/pipeline_lieux_rap_full_84145.png"
        subprocess.run(
            flags + [f"--window-size={largeur},{hauteur}", "--hide-scrollbars",
                     f"--screenshot={image}", fichier.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
    print(f"Pipeline Mermaid rendu localement : {largeur} × {hauteur} px.")


if __name__ == "__main__":
    main()
