"""Gera os ativos da identidade visual e o manual (00_IDENTIDADE_VISUAL/manual_identidade.html)."""
from __future__ import annotations

import html

from PIL import Image, ImageDraw

from . import audio, render
from .config import BIBLIOTECA, PASTAS, cfg, ffmpeg, log, rgb, CORES, x264_args
from .graficos import Camada, fonte, fundo, texto

ID = PASTAS["identidade"]
MARCA = PASTAS["animacoes"] / "_marca"


def monograma(tam=1024, fundo_cor=None):
    img = Image.new("RGBA", (tam, tam), rgb(fundo_cor) + (255,) if fundo_cor else (0, 0, 0, 0))
    cam = Camada(tam, tam, 3)
    c = tam / 2
    cam.arco(c, c, tam * 0.34, -90, 230, "creme", 255, tam * 0.035)
    cam.circulo(c, c, tam * 0.075, "bordo_claro" if fundo_cor != "bordo" else "creme", 255)
    img.alpha_composite(cam.reduzida())
    return img


def gerar():
    c = cfg()["canal"]
    (ID / "logo").mkdir(parents=True, exist_ok=True)
    (ID / "exemplos").mkdir(exist_ok=True)
    MARCA.mkdir(parents=True, exist_ok=True)
    log("Logo, avatar e banner…")
    monograma().save(ID / "logo" / "monograma_transparente.png")
    av = monograma(800, "bordo")
    av.save(ID / "logo" / "avatar_canal_800.png")
    wm = Image.new("RGBA", (2400, 600), (0, 0, 0, 0))
    m = monograma(420)
    wm.alpha_composite(m, (40, 90))
    d = ImageDraw.Draw(wm)
    texto(d, (520, 300), c["nome"], fonte("titulo", 190), "creme", 255, "lm", tracking=0.06)
    texto(d, (530, 450), c["slogan"].upper(), fonte("texto_leve", 52), "cinza_quente", 255, "lm", tracking=0.3)
    wm.crop(wm.getbbox()).save(ID / "logo" / "assinatura_horizontal.png")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><path d="M512 164 A348 348 0 1 1 288 779" fill="none"
 stroke="{CORES['creme']}" stroke-width="36" stroke-linecap="round"/><circle cx="512" cy="512" r="77" fill="{CORES['bordo_claro']}"/></svg>"""
    (ID / "logo" / "monograma.svg").write_text(svg, encoding="utf-8")
    ban = fundo("noite", 2560, 1440, 2).convert("RGBA")
    d = ImageDraw.Draw(ban)
    ban.alpha_composite(monograma(240), (1280 - 120 - 420, 720 - 120))
    texto(d, (1280 - 160, 700), c["nome"], fonte("titulo", 120), "creme", 255, "lm", tracking=0.06)
    texto(d, (1280 - 150, 790), c["slogan"].upper(), fonte("texto_leve", 34), "cinza_quente", 255, "lm", tracking=0.3)
    ban.convert("RGB").save(ID / "logo" / "banner_youtube_2560x1440.jpg", quality=92)

    log("Exemplos das animações (16:9 e 9:16)…")
    ex = {"capitulo": {"numero": "02", "titulo": "O preço da interrupção"},
          "texto": {"frase": "Atenção é escolha — e toda escolha deixa algo de fora", "destaque": "escolha"},
          "numero": {"valor": "40", "unidade": "s", "rotulo": "mediana de foco contínuo em uma tela"},
          "citacao": {"texto": "A wandering mind is an unhappy mind", "autor": "Killingsworth & Gilbert, 2010"},
          "pergunta": {"pergunta": "Para onde foi a sua atenção hoje?"}, "rede_neural": {"rotulo": "redes de atenção"},
          "foco": {"rotulo": "foco"}, "notificacoes": {}, "troca_tarefas": {},
          "linha_do_tempo": {"eventos": "2017 — Estudo original | 2022 — Replicação | 2023 — Metanálise"},
          "diagrama": {"etapas": "Expectativa | Checagem | Resultado incerto | Nova expectativa", "layout": "ciclo"},
          "comparacao": {"esquerda_titulo": "Consolidado", "esquerda": "Trocar de tarefa tem custo",
                         "direita_titulo": "Em debate", "direita": "Efeito do celular por perto"},
          "barras": {"rotulos": "Exemplo A | Exemplo B", "valores": "3 | 5", "titulo": "apenas dados reais do roteiro"},
          "atmosfera": {"palavra": "silêncio"}, "ondas": {"rotulo": "ritmo"}, "vinheta": {}, "encerramento": {}}
    for nome, p in ex.items():
        t = 3.5 if nome == "vinheta" else 5.0
        render.quadro_preview(nome, 1920, 1080, p, t, 9, 3, fonte_ref="Autor et al., 2024" if nome == "numero" else "").save(
            ID / "exemplos" / f"{nome}_16x9.jpg", quality=88)
        if nome in ("notificacoes", "texto", "diagrama", "numero", "pergunta"):
            render.quadro_preview(nome, 1080, 1920, p, t, 9, 3).resize((540, 960)).save(ID / "exemplos" / f"{nome}_9x16.jpg", quality=88)
    card = render._card_texto(1920, 1080, "Texto sobre imagem: fio bordô e terço inferior")
    base = render.grade_documental(fundo("creme", 1920, 1080, 1)).convert("RGBA")
    base.alpha_composite(card)
    base.convert("RGB").save(ID / "exemplos" / "texto_sobre_imagem_16x9.jpg", quality=88)

    log("Vinheta de abertura e encerramento (vídeo + áudio)…")
    a = cfg()["audio"]
    audio.garantir_biblioteca()
    va = BIBLIOTECA / "sfx" / "vinheta.wav"
    if not va.exists():
        audio.gerar_audio_vinheta(va, a["duracao_vinheta"])
    tmp = MARCA / "_v.mp4"
    render.render_animacao(tmp, "vinheta", a["duracao_vinheta"], 1920, 1080, 30, {}, 3, crf=18, preset="medium")
    ffmpeg(["-i", str(tmp), "-i", str(va), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest",
            str(MARCA / "vinheta_abertura.mp4")])
    tmp2 = MARCA / "_e.mp4"
    render.render_animacao(tmp2, "encerramento", a["duracao_encerramento"], 1920, 1080, 30, {}, 4, crf=18, preset="medium")
    tri = MARCA / "_trilha.wav"
    audio.gerar_trilha(tri, a["duracao_encerramento"] + 1, "resolucao", 5)
    ffmpeg(["-i", str(tmp2), "-i", str(tri), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
            "-af", "volume=-6dB", "-shortest", str(MARCA / "encerramento.mp4")])
    for t in (tmp, tmp2, tri):
        t.unlink(missing_ok=True)
    for nome in ("vinheta_abertura", "encerramento"):  # prévias leves usadas no manual
        ffmpeg(["-i", str(MARCA / f"{nome}.mp4"), "-vf", "scale=1280:-2", "-c:v", "libx264", "-crf", "28", "-preset", "slow",
                "-c:a", "aac", "-b:a", "128k", str(MARCA / f"PREVIA_{nome}.mp4")])
    escrever_manual()
    log(f"✔ Identidade gerada: {ID} e {MARCA}")


def escrever_manual():
    c = cfg()["canal"]
    cores = "".join(f"<div class='cor'><span style='background:{v}'></span><b>{k.replace('_', ' ')}</b><code>{v}</code>"
                    f"<code>RGB {', '.join(map(str, rgb(v)))}</code></div>" for k, v in CORES.items())
    exs = sorted((ID / "exemplos").glob("*_16x9.jpg"))
    galeria = "".join(f"<figure><img src='exemplos/{e.name}'><figcaption>{html.escape(e.stem.replace('_16x9', ''))}</figcaption></figure>"
                      for e in exs)
    vert = "".join(f"<img src='exemplos/{e.name}' style='width:160px'>" for e in sorted((ID / "exemplos").glob("*_9x16.jpg")))
    doc = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Manual de Identidade</title><style>
@font-face{{font-family:PF;src:url(fontes/PlayfairDisplay-Bold.ttf)}}@font-face{{font-family:PFI;src:url(fontes/PlayfairDisplay-Italic.ttf)}}
@font-face{{font-family:IN;src:url(fontes/Inter-Regular.ttf)}}@font-face{{font-family:INB;src:url(fontes/Inter-SemiBold.ttf)}}@font-face{{font-family:MO;src:url(fontes/IBMPlexMono-Regular.ttf)}}
body{{margin:0;background:#1E1715;color:#F6F1E8;font-family:IN,system-ui,sans-serif;line-height:1.65}} main{{max-width:1080px;margin:auto;padding:60px 24px}}
h1{{font-family:PF;font-size:56px;margin:.2em 0}} h2{{font-family:PF;font-size:34px;margin:70px 0 10px;border-top:1px solid #5B4A43;padding-top:30px}}
h3{{font-family:INB;letter-spacing:.2em;text-transform:uppercase;font-size:13px;color:#B8925A}} .k{{font-family:INB;letter-spacing:.3em;font-size:12px;color:#9A4560}}
.cores{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px}} .cor span{{display:block;height:90px;border-radius:6px;border:1px solid #5B4A43}}
.cor b{{display:block;margin-top:6px;text-transform:capitalize}} code{{display:block;font-family:MO;font-size:12px;color:#A99C90}}
figure{{margin:0}} .gal{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}} img{{max-width:100%;border-radius:4px}}
figcaption{{font-size:12px;color:#A99C90;font-family:MO}} table{{width:100%;border-collapse:collapse;font-size:14px}} td,th{{border-bottom:1px solid #352A26;padding:8px;text-align:left}}
.nao li::marker{{content:'✕  ';color:#9A4560}} .sim li::marker{{content:'✓  ';color:#B8925A}} video{{width:100%;border-radius:4px}}
</style></head><body><main>
<div class="k">MANUAL DE IDENTIDADE VISUAL</div><h1>{html.escape(c['nome'])}</h1><p style="font-family:PFI;font-size:24px">{html.escape(c['slogan'])}</p>
<img src="logo/assinatura_horizontal.png" style="max-width:560px;margin:20px 0">
<h2>1. Essência</h2><p><b>Posicionamento:</b> ciência aplicada à vida real. Documentários que ajudam o espectador a compreender o próprio
comportamento com rigor, calma e honestidade sobre os limites da evidência.</p><p><b>Personalidade:</b> curiosa, rigorosa, serena, humana.
<b>Tom:</b> conversa inteligente, sem jargão desnecessário, sem sensacionalismo, sem promessas.</p>
<p><b>Estética:</b> editorial · cinematográfica · minimalista · elegante · científica · contemporânea · documental.</p>
<h2>2. Paleta</h2><div class="cores">{cores}</div>
<p>Proporção de uso: <b>60% marrom profundo/noite</b> (fundos), <b>30% creme</b> (texto e respiros), <b>10% bordô</b> (destaques, fios, pontos de foco).
Ouro é acento raro (palavras-chave nas legendas dos Shorts, capítulos no storyboard). Texto creme sobre marrom: contraste ≈ 12:1.</p>
<h2>3. Tipografia e hierarquia</h2><table><tr><th>Uso</th><th>Fonte</th><th>Tamanho em 1080p</th></tr>
<tr><td>Números de destaque</td><td>Playfair Display Black</td><td>260 px</td></tr><tr><td>Título de capítulo</td><td>Playfair Display Bold</td><td>96 px</td></tr>
<tr><td>Frase cinética</td><td>Playfair Display Bold + Itálico (destaque)</td><td>84 px</td></tr><tr><td>Texto sobre imagem</td><td>Playfair Display Bold</td><td>54 px</td></tr>
<tr><td>Rótulos / kickers</td><td>Inter SemiBold, CAIXA ALTA, tracking 0,25–0,4</td><td>24–30 px</td></tr><tr><td>Corpo / dados</td><td>Inter Light/Regular</td><td>28–38 px</td></tr>
<tr><td>Fonte científica, créditos</td><td>IBM Plex Mono, CAIXA ALTA</td><td>21–22 px</td></tr><tr><td>Legendas dos Shorts</td><td>Inter Bold</td><td>74 px (1080×1920)</td></tr></table>
<p>Todas as fontes são livres (SIL Open Font License), permitem uso comercial e estão em <code>fontes/</code>. Máximo de duas famílias por quadro.</p>
<h2>4. Sistema de títulos</h2><div class="gal"><figure><img src="exemplos/capitulo_16x9.jpg"><figcaption>Cartela de capítulo: kicker mono + título + linha que se desenha com ponto de foco</figcaption></figure>
<figure><img src="exemplos/texto_16x9.jpg"><figcaption>Frase cinética: palavras surgem em sequência; destaque em itálico bordô</figcaption></figure>
<figure><img src="exemplos/texto_sobre_imagem_16x9.jpg"><figcaption>Texto sobre imagem: fio bordô, terço inferior, degradê de legibilidade</figcaption></figure></div>
<h2>5. Elementos gráficos</h2><img src="logo/monograma_transparente.png" style="width:140px;float:right;margin-left:20px">
<p><b>O ponto de foco</b> (arco aberto + ponto bordô) é o símbolo do canal: atenção que escolhe uma direção. Aparece no monograma, no fim das linhas
de capítulo, no anel dos números e no foco seletivo.</p><p><b>Linhas finas</b> (2 px), <b>partículas de poeira em paralaxe</b> (profundidade), <b>brilho
difuso bordô</b>, <b>granulação de filme</b> e <b>vinheta de lente</b> em todos os quadros: é isso que afasta a aparência de slide.</p>
<p><b>Fundos:</b> noite (padrão) · creme (citações e respiros) · bordô (perguntas e convites à reflexão).</p>
<h2>6. Biblioteca de motion graphics</h2><div class="gal">{galeria}</div><h3>Versões verticais (Shorts)</h3><div>{vert}</div>
<h2>7. Vinheta de abertura</h2><video controls src="../06_ANIMACOES/_marca/PREVIA_vinheta_abertura.mp4"></video>
<p>5 s · linha de luz se estende, o arco do monograma se desenha, o ponto de foco acende, o nome surge com espaçamento que se abre. Som: acorde
que cresce + sino suave + grave (sintetizado, original). Entra após a abertura fria de cada episódio (cena <code>visual: vinheta</code>).</p>
<h2>8. Encerramento</h2><video controls src="../06_ANIMACOES/_marca/PREVIA_encerramento.mp4"></video>
<p>12 s com áreas livres para os elementos de tela final do YouTube (2 vídeos + inscrição; o YouTube permite tela final de 5 a 20 s).</p>
<h2>9. Thumbnails</h2><p>Três sistemas: <b>Palavra única</b> (tipográfico, com recorte bordô), <b>Objeto + contraste</b> (foto em duotone da paleta, texto à esquerda),
<b>Dado</b> (número com anel). Regras: até 3 palavras; legível a 168 px (o sistema gera a prancha de teste); um ponto focal; nada de setas, rostos exagerados ou promessas.</p>
<h2>10. Gráficos e dados</h2><ul class="sim"><li>Valores em Playfair; rótulos em Inter; fonte sempre no rodapé em mono.</li><li>Bordô para o dado em destaque, marrom médio para o restante.</li>
<li>Esquemas conceituais sempre marcados como “esquema ilustrativo”.</li><li>Nenhum número aparece sem estar na tabela de evidências do episódio.</li></ul>
<h2>11. Legendas</h2><p><b>Documentário:</b> arquivo SRT/VTT enviado ao YouTube (até 42 caracteres por linha, 2 linhas, 1–5,5 s por bloco, quebra em pontuação).
<b>Shorts:</b> legendas queimadas em grupos de até 3 palavras; palavra falada em bordô claro com leve aumento; números e palavras-chave em ouro;
posicionadas a 72% da altura (acima dos botões do app); gancho no topo em caixa bordô nos primeiros 2,6 s; barra de progresso fina no topo.</p>
<h2>12. Transições</h2><table><tr><td>Dissolver (0,6 s)</td><td>padrão entre cenas</td></tr><tr><td>Fade para preto</td><td>entrada/saída da vinheta e do encerramento</td></tr>
<tr><td>Corte seco</td><td>ênfase, mudança brusca de ideia (<code>transicao: corte</code>)</td></tr><tr><td>Deslizar</td><td>raro; mudança de lugar ou de tempo</td></tr>
<tr><td>Som</td><td>whoosh discreto nas cartelas de capítulo; nada de efeitos chamativos</td></tr></table>
<h2>13. Reconhecível, mas não repetitiva</h2><ul class="sim"><li>Cada cena recebe uma “semente”: posição do brilho, partículas e movimento de câmera variam.</li>
<li>5 movimentos de câmera em rodízio para imagens; 3 fundos; 17 animações.</li><li>B-roll nunca se repete entre episódios (registro de mídias).</li>
<li>Evite a mesma animação em cenas consecutivas; alterne imagem real, animação e tipografia.</li></ul>
<h2>14. Não fazer</h2><ul class="nao"><li>Cores fora da paleta; mais de duas fontes por quadro.</li><li>Textos longos na tela (a narração conta, a tela sublinha).</li>
<li>Emojis, setas vermelhas, rostos exagerados, “CHOCANTE”.</li><li>Transições 3D, zoom rápido, efeitos de “slide”.</li><li>Imagens sem licença registrada.</li></ul>
</main></body></html>"""
    (ID / "manual_identidade.html").write_text(doc, encoding="utf-8")
