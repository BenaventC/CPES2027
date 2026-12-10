"""Rend pipeline.mmd en pipeline.pdf avec Chrome headless et mermaid.js (repli si mmdc est absent)."""
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
MERMAID_JS = Path.home() / '.cache' / 'mermaid' / 'mermaid.min.js'
CHROME = next((Path.home() / '.cache' / 'puppeteer' / 'chrome').glob('*/chrome-linux64/chrome'), None)

PAGE = '''<!doctype html><html><head><meta charset="utf-8">
<style>html,body{{margin:0;background:#fff}}</style></head><body>
<div class="mermaid" id="m">{source}</div>
<script src="file://{js}"></script>
<script>
mermaid.initialize({{startOnLoad:false, flowchart:{{htmlLabels:true}}}});
mermaid.run({{nodes:[document.getElementById('m')]}}).then(() => {{
  const svg = document.querySelector('svg');
  const vb = svg.viewBox.baseVal;
  svg.setAttribute('width', vb.width);
  svg.setAttribute('height', vb.height);
  svg.style.maxWidth = 'none';
  svg.style.display = 'block';
  const style = document.createElement('style');
  style.textContent = '@page{{size:' + Math.ceil(vb.width) + 'px ' + Math.ceil(vb.height) + 'px;margin:0}}';
  document.head.appendChild(style);
}});
</script></body></html>'''


def main():
    if CHROME is None or not MERMAID_JS.is_file():
        sys.exit('Chrome (puppeteer) ou mermaid.min.js introuvable : installer Mermaid CLI (mmdc).')
    source = (BASE / 'pipeline.mmd').read_text(encoding='utf-8')
    corps = source.split('---\n', 2)[-1]
    themes = ("%%{init: {'theme':'base','themeVariables':{'primaryColor':'#FFFFFF','primaryTextColor':'#222222',"
              "'primaryBorderColor':'#222222','lineColor':'#222222','fontFamily':'Arial, sans-serif'}}}%%\n")
    with tempfile.TemporaryDirectory(dir=BASE) as dossier:
        page = Path(dossier) / 'pipeline.html'
        page.write_text(PAGE.format(source=themes + corps, js=MERMAID_JS), encoding='utf-8')
        commande = [str(CHROME), '--headless=new', '--no-sandbox', '--disable-gpu', '--allow-file-access-from-files',
                    '--no-pdf-header-footer', '--virtual-time-budget=8000',
                    f'--print-to-pdf={BASE / "pipeline.pdf"}', f'file://{page}']
        subprocess.run(commande, check=True, capture_output=True, timeout=120)
    print('pipeline.pdf généré.')


if __name__ == '__main__':
    main()
