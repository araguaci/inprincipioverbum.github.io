"""Gera as capas dos posts (webp 1200x630) a partir de um modelo HTML/SVG.

Uso:
    python tools/capas.py                 # gera todas as capas
    python tools/capas.py o-que-e-mentir  # gera só as capas indicadas (pelo slug)
    python tools/capas.py --listar        # mostra os slugs disponíveis
    python tools/capas.py SLUG --fundo IMAGEM   # usa essa imagem de fundo (um slug só)
    python tools/capas.py --sem-fundo     # ignora as imagens de fundo e usa o símbolo SVG

Para uma capa nova: acrescente um símbolo em SYMBOLS (SVG em traço, viewBox 520x400)
e uma linha em COVERS com (slug, símbolo, sobretítulo, título, subtítulo).
O arquivo sai em assets/img/<slug>.webp.

Imagem de fundo: se existir em tools/fundos/ um arquivo terminado em <slug>.png
(ou .jpg/.jpeg/.webp), por exemplo tools/fundos/11-quatro-horas-bastam.png, ela
substitui o símbolo SVG. A imagem é recortada para 1200x630 e recebe um degradê
escuro à esquerda para o título continuar legível. Os prompts para gerar esses
fundos estão em tools/capas-prompts.json.

Requer Google Chrome (para renderizar) e cwebp (libwebp) no caminho abaixo ou no PATH.
"""
import pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
FUNDOS = ROOT / "tools" / "fundos"
EXTS = (".png", ".jpg", ".jpeg", ".webp")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CWEBP = shutil.which("cwebp") or r"C:\libwebp\bin\cwebp.exe"

G = "#c9a45c"  # ouro
S = f'fill="none" stroke="{G}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'

SYMBOLS = {
"coracao": f'''
<g {S}>
  <path d="M200 330 C120 270 70 220 70 160 C70 115 105 85 145 85 C172 85 190 100 200 120 C210 100 228 85 255 85 C295 85 330 115 330 160 C330 220 280 270 200 330 Z"/>
  <path d="M200 290 C150 250 115 215 115 170 C115 145 135 128 155 128" opacity=".45"/>
</g>
<g fill="{G}">
  <circle cx="350" cy="110" r="5" opacity=".9"/><circle cx="378" cy="88" r="4" opacity=".7"/>
  <circle cx="402" cy="122" r="3.5" opacity=".55"/><circle cx="428" cy="76" r="3" opacity=".45"/>
  <circle cx="452" cy="104" r="2.5" opacity=".35"/><circle cx="476" cy="66" r="2" opacity=".25"/>
  <circle cx="365" cy="150" r="3" opacity=".6"/><circle cx="420" cy="158" r="2.5" opacity=".4"/>
  <circle cx="470" cy="146" r="2" opacity=".25"/>
</g>''',
"mentira": f'''
<g {S}>
  <path d="M190 330 C115 272 70 222 70 162 C70 117 105 87 145 87 C168 87 184 98 190 114 L178 150 L198 182 L176 220 L194 256 L182 296 Z"/>
  <path d="M232 330 C307 272 352 222 352 162 C352 117 317 87 277 87 C254 87 238 98 232 114 L220 150 L240 182 L218 220 L236 256 L224 296 Z" opacity=".55"/>
</g>''',
"lei": f'''
<g {S}>
  <circle cx="210" cy="70" r="22"/>
  <path d="M210 30 V18 M210 122 V110 M170 70 H158 M262 70 H250 M182 42 L174 34 M238 42 L246 34 M182 98 L174 106 M238 98 L246 106" opacity=".7"/>
  <path d="M210 92 V320 M160 320 H260"/>
  <path d="M90 150 H330"/>
  <path d="M90 150 L55 240 M90 150 L125 240 M50 240 Q90 275 130 240 Z"/>
  <path d="M330 150 L295 240 M330 150 L365 240 M290 240 Q330 275 370 240 Z"/>
</g>''',
"socrates": f'''
<g {S}>
  <path d="M110 330 V150 A100 100 0 0 1 310 150 V330"/>
  <path d="M140 330 V158 A70 70 0 0 1 280 158 V330" opacity=".4"/>
  <path d="M70 330 H350"/>
  <path d="M175 262 H245 C245 290 228 302 210 302 C192 302 175 290 175 262 Z"/>
  <path d="M210 302 V318 M192 320 H228"/>
  <path d="M175 270 C160 270 158 252 172 254 M245 270 C260 270 262 252 248 254" opacity=".7"/>
</g>''',
"casa": f'''
<g {S}>
  <path d="M70 180 L210 70 L350 180"/>
  <path d="M100 160 V330 H320 V160"/>
  <path d="M210 175 C210 175 168 225 168 255 C168 280 187 296 210 296 C233 296 252 280 252 255 C252 225 210 175 210 175 Z"/>
  <path d="M60 330 H360"/>
</g>
<g {S} opacity=".7"><path d="M280 92 V128 M296 104 V128 M312 116 V128"/></g>''',
"lira": f'''
<g {S}>
  <path d="M140 90 C110 150 120 230 160 270 L260 270 C300 230 310 150 280 90"/>
  <path d="M140 90 C130 70 150 55 165 70 M280 90 C290 70 270 55 255 70"/>
  <path d="M150 115 H270"/>
  <path d="M180 115 V270 M200 115 V270 M220 115 V270 M240 115 V270" opacity=".75"/>
  <path d="M160 270 L150 320 H270 L260 270"/>
</g>''',
"livro": f'''
<g {S}>
  <path d="M210 120 C170 95 115 90 60 100 V300 C115 290 170 295 210 320 C250 295 305 290 360 300 V100 C305 90 250 95 210 120 Z"/>
  <path d="M210 120 V320"/>
  <path d="M90 140 C125 134 160 136 185 148 M90 175 C125 169 160 171 185 183 M90 210 C125 204 160 206 185 218" opacity=".5"/>
  <path d="M235 148 C260 136 295 134 330 140 M235 183 C260 171 295 169 330 175" opacity=".5"/>
  <path d="M300 100 V40 L315 55 L330 40 V100" opacity=".85"/>
</g>''',
"pao": f'''
<g {S}>
  <path d="M60 290 C60 220 110 190 170 190 C230 190 280 220 280 290 Z"/>
  <path d="M110 230 L130 210 M160 225 L180 205 M210 230 L230 210" opacity=".6"/>
  <path d="M320 150 H400 L388 300 H332 Z"/>
  <path d="M326 200 C345 192 375 208 396 198" opacity=".55"/>
  <path d="M40 300 H420"/>
</g>''',
"debate": f'''
<g {S}>
  <path d="M60 90 H230 A20 20 0 0 1 250 110 V190 A20 20 0 0 1 230 210 H120 L85 245 V210 H80 A20 20 0 0 1 60 190 V110 A20 20 0 0 1 80 90"/>
  <path d="M440 170 H290 A20 20 0 0 0 270 190 V270 A20 20 0 0 0 290 290 H380 L415 325 V290 H420 A20 20 0 0 0 440 270 V190 A20 20 0 0 0 420 170" opacity=".6"/>
  <path d="M265 60 L240 140 H275 L250 220"/>
</g>''',
"ave": f'''
<g {S}>
  <path d="M250 170 C200 110 130 80 40 90 C100 110 140 140 170 180 C200 175 225 180 250 200 C275 180 300 175 330 180 C360 140 400 110 460 90 C370 80 300 110 250 170 Z"/>
  <path d="M250 200 L235 240 L250 260 L265 240 Z"/>
  <path d="M100 100 C130 112 150 130 165 150 M400 100 C370 112 350 130 335 150" opacity=".5"/>
  <path d="M150 330 C180 300 220 300 250 315 C280 300 320 300 350 330" opacity=".45"/>
</g>''',
"ampulheta": f'''
<g {S}>
  <path d="M130 60 H290 M130 340 H290"/>
  <path d="M150 60 V75 C150 140 200 170 210 200 C220 170 270 140 270 75 V60"/>
  <path d="M150 340 V325 C150 260 200 230 210 200 C220 230 270 260 270 325 V340"/>
  <path d="M172 110 H248 C240 140 218 158 210 175 C202 158 180 140 172 110 Z" opacity=".55"/>
  <path d="M210 200 V300" opacity=".7"/>
  <path d="M168 330 C180 295 240 295 252 330 Z"/>
  <path d="M118 75 V325 M302 75 V325" opacity=".45"/>
</g>
<g fill="{G}" opacity=".7"><circle cx="118" cy="125" r="4"/><circle cx="118" cy="175" r="4"/><circle cx="118" cy="225" r="4"/><circle cx="118" cy="275" r="4"/></g>
<g {S} opacity=".6">
  <path d="M360 318 C360 300 390 296 420 304 C440 309 446 320 440 330 H370 C362 330 360 325 360 318 Z"/>
  <path d="M440 312 C452 304 462 306 466 312"/>
  <path d="M400 296 C396 280 408 270 402 254 M410 292 C414 278 404 268 412 252" opacity=".5"/>
</g>''',
}

COVERS = [
  ("o-coracao-inquieto", "coracao", "Santo Agostinho · Confissões",
   "O coração inquieto", "o desejo que dispersa e o desejo que descansa"),
  ("o-que-e-mentir", "mentira", "Santo Agostinho · Sobre a mentira",
   "O que é mentir", "o erro sincero e a vontade de enganar"),
  ("lei-natural-tomas-de-aquino", "lei", "Tomás de Aquino · Suma Teológica",
   "Lei natural", "o que você já sabe antes de qualquer código"),
  ("por-que-socrates-nao-fugiu", "socrates", "Platão · Críton",
   "Por que Sócrates não fugiu", "a porta aberta e o critério da justiça"),
  ("a-casa-que-se-basta", "casa", "Aristóteles · Sun Tzu",
   "A casa que se basta", "o que depende de você numa crise"),
  ("virtude-e-habito", "lira", "Aristóteles · Ética a Nicômaco",
   "Virtude é hábito", "tornamo-nos justos praticando atos justos"),
  ("a-arte-de-ler", "livro", "Faguet · Schopenhauer · Sêneca",
   "A arte de ler", "ler devagar, escolher bem e reler"),
  ("seneca-e-epicuro", "pao", "Sêneca · Epicuro",
   "Sêneca e Epicuro", "a preguiça agitada e o prazer que basta"),
  ("estratagemas-de-schopenhauer", "debate", "Schopenhauer · A arte de ter razão",
   "Os estratagemas de Schopenhauer", "quem quer vencer, e não ter razão"),
  ("nietzsche-genealogia-da-moral", "ave", "Nietzsche · Genealogia da moral",
   "Nietzsche contra a moral", "o ressentimento e a ordem do amor"),
  ("quatro-horas-bastam", "ampulheta", "Sêneca · Sertillanges · Newport",
   "Quatro horas bastam", "o trabalho que exige a cabeça inteira"),
]

TPL = '''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{background:radial-gradient(ellipse at 72% 45%,#3a2c1c 0%,#1c1612 45%,#0f0c0a 100%);
 font-family:Cambria,Georgia,serif;color:#efe6d6;position:relative}}
.grain{{position:absolute;inset:0;opacity:.18}}
.frame{{position:absolute;inset:28px;border:1px solid rgba(201,164,92,.35)}}
.txt{{position:absolute;left:84px;top:0;bottom:0;width:600px;display:flex;flex-direction:column;justify-content:center}}
.kick{{font-size:22px;letter-spacing:.18em;text-transform:uppercase;color:#c9a45c;margin-bottom:26px}}
h1{{font-weight:400;font-size:{size}px;line-height:1.05;margin:0 0 26px}}
.rule{{width:90px;height:2px;background:#c9a45c;margin-bottom:24px}}
.sub{{font-style:italic;font-size:30px;line-height:1.3;color:#d8ccb8}}
.site{{position:absolute;left:84px;bottom:52px;font-size:17px;letter-spacing:.3em;color:rgba(201,164,92,.75);text-transform:uppercase}}
svg.sym{{position:absolute;right:70px;top:110px;width:420px;height:400px}}
.bg{{position:absolute;inset:0;width:1200px;height:630px;object-fit:cover}}
.veil{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(15,12,10,.94) 0%,rgba(15,12,10,.86) 38%,rgba(15,12,10,.35) 62%,rgba(15,12,10,0) 80%)}}
</style></head><body>
{fundo}<svg class="grain" width="1200" height="630"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="3" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1 0 0 0 0 .9 0 0 0 0 .8 0 0 0 .5 0"/></filter><rect width="100%" height="100%" filter="url(#n)"/></svg>
<div class="frame"></div>
{simbolo}
<div class="txt"><div class="kick">{kick}</div><h1>{title}</h1><div class="rule"></div><div class="sub">{sub}</div></div>
<div class="site">In Principio Verbum</div>
</body></html>'''



def achar_fundo(slug):
    """Imagem em tools/fundos/ cujo nome termina no slug (com ou sem prefixo numérico)."""
    if not FUNDOS.is_dir():
        return None
    for f in sorted(FUNDOS.iterdir()):
        if f.suffix.lower() in EXTS and (f.stem == slug or f.stem.endswith("-" + slug)):
            return f
    return None


def gerar(slug, sym, kick, title, sub, work, fundo=None):
    size = 78 if len(title) < 20 else (66 if len(title) < 28 else 58)
    if fundo:
        camada = f'<img class="bg" src="{fundo.resolve().as_uri()}"><div class="veil"></div>\n'
        simbolo = ""
    else:
        camada = ""
        simbolo = f'<svg class="sym" viewBox="0 0 520 400">{SYMBOLS[sym]}</svg>'
    html = work / f"{slug}.html"
    html.write_text(TPL.format(fundo=camada, simbolo=simbolo, kick=kick, title=title,
                               sub=sub, size=size), encoding="utf-8")
    png = work / f"{slug}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", "--window-size=1200,630",
                    f"--screenshot={png}", html.as_uri()], check=True, capture_output=True)
    webp = OUT / f"{slug}.webp"
    subprocess.run([CWEBP, "-q", "86", str(png), "-o", str(webp)], check=True, capture_output=True)
    origem = f"fundo {fundo.name}" if fundo else "símbolo SVG"
    nome = webp.relative_to(ROOT) if webp.is_relative_to(ROOT) else webp
    print(nome, webp.stat().st_size, "bytes", f"({origem})")


def main(args):
    args = list(args)
    if "--listar" in args:
        for c in COVERS:
            f = achar_fundo(c[0])
            print(c[0], f"(fundo: {f.name})" if f else "")
        return
    sem_fundo = "--sem-fundo" in args
    if sem_fundo:
        args.remove("--sem-fundo")
    fundo_dado = None
    if "--fundo" in args:
        i = args.index("--fundo")
        if i + 1 >= len(args):
            sys.exit("--fundo precisa do caminho da imagem")
        fundo_dado = pathlib.Path(args[i + 1])
        del args[i:i + 2]
        if not fundo_dado.is_file():
            sys.exit(f"imagem de fundo não encontrada: {fundo_dado}")
        if len(args) != 1:
            sys.exit("--fundo vale para um slug só: python tools/capas.py SLUG --fundo IMAGEM")
    escolhidas = [c for c in COVERS if not args or c[0] in args]
    faltando = set(args) - {c[0] for c in COVERS}
    if faltando:
        sys.exit(f"slug desconhecido: {', '.join(sorted(faltando))}")
    with tempfile.TemporaryDirectory() as tmp:
        for c in escolhidas:
            fundo = None if sem_fundo else (fundo_dado or achar_fundo(c[0]))
            gerar(*c, pathlib.Path(tmp), fundo=fundo)


if __name__ == "__main__":
    main(sys.argv[1:])
