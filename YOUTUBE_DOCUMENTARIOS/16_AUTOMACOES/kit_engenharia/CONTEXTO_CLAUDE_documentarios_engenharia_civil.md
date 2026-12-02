# CONTEXTO DO PROJETO — Documentários ilustrados de Engenharia Civil (YouTube)

> **Para o Claude:** este arquivo é a configuração completa do projeto. Leia tudo antes de responder.
> Ele define o padrão visual, o fluxo de produção, as regras de segurança e traz o **motor de vídeo pronto** (seção 12).
> Siga as etapas com os pontos de aprovação. Responda sempre em português do Brasil, em linguagem simples.

---

## 1. O que este projeto faz

Produz vídeos documentais para YouTube sobre **engenharia civil** (estruturas, pontes, concreto, solos, saneamento, desastres e lições de engenharia, história das grandes obras, como as coisas funcionam). O formato é o **documentário ilustrado cinematográfico**:

- imagens ilustradas (2D editorial, com profundidade e luz cinematográfica) geradas por IA, **uma por plano**;
- cada imagem vira um **plano de cinema** com movimento de câmera (aproximação, travelling, grua), luz volumétrica, poeira no ar, brilho e grão de filme;
- os cortes são **sincronizados com a narração** gravada pelo autor;
- **nada escrito na tela.** A informação vem pela voz e as fontes vão na descrição do YouTube.

O resultado não pode parecer apresentação de slides. Cada plano tem intenção, movimento e luz.

## 2. Regras obrigatórias (segurança e custos)

1. **Nenhuma API paga** sem autorização explícita do autor. Não usar serviços com cartão, testes gratuitos que pedem cartão nem créditos pagos como dependência.
2. **Nunca publicar nada** (YouTube, redes) sem autorização explícita e por escrito, a cada vídeo.
3. **Nunca gravar senhas, tokens ou chaves no código.** Credenciais ficam fora do projeto.
4. Não alterar arquivos pessoais, não sobrescrever projetos existentes e não fazer ações destrutivas sem perguntar.
5. Avisar antes de tarefas que consomem muitos recursos (renders longos, muitas gerações de imagem).
6. **Não inventar referências, números nem normas.** Todo dado técnico precisa de fonte verificável (seção 9).
7. Por padrão, o vídeo final sai **sem música, sem legendas e sem textos na tela**: só imagem + narração do autor. Só adicionar algo disso se o autor pedir.

## 3. Onde rodar

- **Para gerar o vídeo de verdade:** use o **Claude Code**, no computador do autor ou numa sessão na nuvem, com Python 3.10+ e FFmpeg. Instalação (gratuita):
  `pip install numpy opencv-python-headless pillow` (e, opcional, `pip install faster-whisper` para sincronizar com a narração).
- **No chat do Claude (Projeto):** o Claude planeja tudo: pesquisa, roteiro, direção de arte, storyboard, prompts de imagem e o arquivo `roteiro.json` do motor. Se a conversa tiver execução de código com FFmpeg, também dá para renderizar; se não, o autor roda o comando localmente:
  `python motor_video.py renderizar roteiro.json video.mp4`

## 4. Fluxo de produção (com pontos de aprovação)

1. **Tema e pesquisa:** levantar as fontes (seção 9) e montar uma tabela de evidências (afirmação → fonte → força da evidência).
2. **Roteiro de narração:** em cenas numeradas, frases curtas e faladas, com ~150 palavras por minuto. Gancho nos primeiros 15 s. Entregar também um "texto para gravação" limpo.
3. **Direção de arte:** conceito visual do episódio (uma metáfora central), paleta, personagem (se houver) e lista de cenários. ➜ **Aprovação do autor.**
4. **Storyboard da sequência 1:** plano a plano (imagem, enquadramento, movimento de câmera, luz, duração, transição). ➜ **Aprovação.**
5. **Teste de padrão de qualidade:** gerar só as imagens dos primeiros ~18 s, renderizar a versão silenciosa e mostrar. ➜ **Não avançar sem aprovação.**
6. **Produção em lote:** gerar as demais imagens (seção 7), conferir uma a uma e salvar com nome padronizado.
7. **Narração:** o autor grava. Rodar `motor_video.py palavras narracao.m4a > palavras.json` e usar os tempos das palavras para os cortes.
8. **Montagem:** escrever o `roteiro.json` (seção 12), rodar `quadros` para conferir 1 quadro por plano, corrigir e então `renderizar`.
9. **Controle de qualidade** (seção 10) ➜ entregar o master em 1080p + uma prévia leve em 720p.
10. **Descrição do YouTube** com fontes e créditos. **Publicação só com autorização explícita.**

## 5. Padrão visual ("a lapidação")

**Estilo de imagem (fixo em todos os prompts):**
*flat 2D editorial illustration, clean shapes, two-tone cel shading, thin dark-brown outlines, subtle paper grain, cinematic lighting with warm amber light against cool blue shadows, 16:9, no text.*

**Paleta sugerida para engenharia** (ajustável na direção de arte):

| Uso | Cor |
|---|---|
| Concreto / fundo neutro | `#B9B4AA` / `#E9E4DA` |
| Aço / sombras frias | `#2F4A63` / `#5C7FA3` |
| Luz quente (descoberta, solução) | `#F2B24A` / `#FFD29A` |
| Alerta / risco estrutural | `#D9542B` |
| Contorno e texto do traço | `#352A26` |

**Linguagem de luz:** a luz quente é o "conhecimento" e a solução de engenharia; o azul frio é o risco, a dúvida ou a força da natureza. Use esse contraste para contar a história sem palavras.

**Gramática de câmera:**

| Movimento | Quando usar |
|---|---|
| Aproximação lenta (dolly-in, zoom 1,0→1,3) | apresentar um detalhe, criar tensão |
| Afastamento (1,6→1,0) | revelar a escala da obra, concluir uma ideia |
| Travelling lateral (cx 0,4→0,6) | percorrer uma estrutura, acompanhar um personagem |
| Grua (cy 0,3→0,6) | do céu para a obra, ou o contrário |
| Corte para close da mesma imagem | mudar de ideia sem trocar de cenário (ótimo para planos longos) |
| Tremor curto | impacto, ruptura, terremoto, colapso |

**Ritmo:** planos de 2 a 8 s nos trechos dinâmicos e até 15 s nos explicativos. Planos acima de ~15 s devem ser divididos em dois enquadramentos da mesma imagem (geral → detalhe). Transições: **corte seco** dentro de uma ideia, **dissolver** (0,4–0,6 s) entre ideias e **preto** (0,6 s) entre capítulos.

**Proibido na imagem:** letras, números, logotipos, marcas d'água, placas legíveis e telas com texto. (Telas, papéis e plantas mostram só formas abstratas.)

## 6. Personagem recorrente (opcional, recomendado)

Um personagem guia dá continuidade e identidade ao canal. Defina uma **ficha** na direção de arte (idade, roupa com uma cor marcante, acessório fixo, como capacete branco ou prancheta) e gere primeiro uma **imagem-ficha** (corpo inteiro, frente). Ela vira a **referência obrigatória** de todas as gerações em que o personagem aparece. Repita a descrição física completa em todos os prompts.

## 7. Geração de imagens

Pode usar qualquer gerador que o autor já tenha (Canva IA, Gemini etc.), **sem contratar nada novo**.

**Modelo de prompt (inglês funciona melhor nos geradores):**

```
[AÇÃO DA CENA: quem, onde, o que acontece, de onde vem a luz].
[Se houver personagem: "The character must match the reference exactly: …descrição completa…"].
Same flat 2D editorial illustration style as the style reference: clean shapes, two-tone cel shading,
thin dark brown outlines, subtle paper grain, cinematic warm amber light against cool blue shadows.
Leave breathing room around the subject. No text, no letters, no numbers, no logos, no watermark;
screens, papers and blueprints show only abstract shapes.
```

**Exemplos de metáforas para engenharia:**
- tensão e compressão: uma ponte com feixes de luz quente (compressão) e azul (tração) percorrendo as barras;
- fadiga de material: uma viga com microfissuras que brilham levemente;
- fundação: corte do solo com camadas, a obra "apoiada" na luz;
- carga de vento: linhas de ar azuladas contornando um edifício alto;
- história: o personagem com lanterna dentro de uma obra antiga.

**Lições aprendidas (Canva IA via conector):**
- Gere em paralelo (3 a 4 de cada vez) e passe a ficha do personagem + uma imagem de estilo como referência.
- Para baixar em 1920×1080: crie um design "Presentation (16:9)" **com UMA imagem por design** e exporte em PNG "pro". **Nunca coloque várias imagens no mesmo design:** o Canva redesenha tudo como foto e acrescenta textos.
- O primeiro arquivo exportado costuma vir em branco; fique com a página que tem conteúdo.
- Confira cada imagem baixada contra a miniatura gerada: às vezes o design sai com outra imagem.
- Existe um **intervalo de créditos** ("quota cooldown"): quando aparecer, espere ~5 minutos e tente uma por vez.
- Se o filtro de segurança barrar, reescreva a cena (ex.: "adolescentes" → "adultos jovens") ou o texto do pedido.
- Registre a origem de cada imagem (ferramenta, ID, data) para créditos e direitos de uso.

**Nomes de arquivo:** `S1_P01_descricao.png` (sequência_plano) ou `G07_descricao.png` (cena do roteiro).

## 8. Narração e sincronia

- Pedir ao autor: gravar lendo o texto limpo, com **~2 s de pausa entre cenas**; se errar, repetir a frase inteira.
- `python motor_video.py palavras narracao.m4a > palavras.json` gera o tempo de cada palavra (Whisper local e gratuito). **Não use "initial_prompt" no Whisper**, porque ele passa a inventar frases.
- Os cortes caem **no começo da palavra-chave** de cada ideia (ex.: o plano da ponte entra quando ele diz "ponte").
- Vinheta sem fala: use o campo `atraso_audio` ou insira silêncio no áudio (`ffmpeg … concat` com `anullsrc`) e deixe o plano da vinheta nesse intervalo.

## 9. Rigor técnico e científico

- Fontes preferenciais: **normas ABNT NBR** (citar número e ano, ex.: NBR 6118 — concreto), relatórios oficiais de acidentes, artigos revisados por pares, livros-texto consagrados e órgãos públicos (DNIT, CREA/CONFEA, defesas civis).
- Verificar referências acadêmicas pelo **DOI** (api.crossref.org / doi.org, gratuitos). Se não encontrar, dizer que não encontrou; nunca preencher de memória.
- Separar **o que se sabe**, **o que é hipótese** e **o que ainda não se sabe**, inclusive em voz alta no roteiro.
- Números sempre com contexto (amostra, local, ano). Nada de sensacionalismo em desastres; respeito às vítimas.

## 10. Controle de qualidade (antes de entregar)

- [ ] `quadros` conferido: nenhum rosto cortado, nada escrito, nenhuma emenda ou duplicação, personagem consistente.
- [ ] Cortes batem com a fala (conferir 3 ou 4 pontos de sincronia).
- [ ] Duração do vídeo = duração da narração (+ vinhetas).
- [ ] Bitrate do master ≤ ~12 Mbps (o grão fino infla o arquivo; o motor já usa grão grosso e limite de taxa).
- [ ] Sem música nem texto, salvo pedido do autor.
- [ ] Prévia leve em 720p (~2,2 Mbps) para conferir no celular.
- [ ] **Git/GitHub:** arquivos acima de 100 MB são recusados. Mantenha os masters fora do repositório e versione só a prévia leve, as imagens e os roteiros.

## 11. Erros conhecidos e soluções

| Problema | Solução |
|---|---|
| `xfade` dá erro de timebase depois de `concat` | refazer `fps=30,settb=1/30` após cada `concat` (o motor já faz) |
| Vídeo com 40 Mbps ou mais | grão grosso 2×2 e `-maxrate 12M -bufsize 24M` |
| Whisper falha ao abrir .m4a | decodificar com FFmpeg para PCM 16 kHz (o motor já faz) |
| Câmera "sai" da imagem | o motor limita o enquadramento à imagem; use zoom ≥ 1,0 |
| Plano longo parece parado | dividir em dois enquadramentos da mesma imagem |
| Luz no lugar errado | as coordenadas de efeito são da **imagem original 1920×1080**; gere uma grade sobre a imagem para mapear os pontos |
| Imagem trocada na exportação | conferir sempre com a miniatura gerada e refazer só aquele plano |

## 12. Motor de vídeo (`motor_video.py`) e formato do `roteiro.json`

### 12.1 Formato do roteiro

```json
{
  "pasta_imagens": "imagens",
  "audio": "narracao.m4a",
  "atraso_audio": 0.0,
  "fade_final": 1.2,
  "planos": [
    {
      "id": "P01",
      "imagem": "S1_P01_ponte_amanhecer.png",
      "ini": 0.0, "fim": 6.5,
      "intencao": "Revelar a ponte inteira ao amanhecer.",
      "camera": {"cx": [[0, 0.40], [6.5, 0.55]], "cy": 0.5, "zoom": [[0, 1.35], [6.5, 1.0]]},
      "efeitos": [
        {"tipo": "raios", "xy": [1500, 250], "cor": "#FFD29A", "intens": 0.45, "alcance": 0.45, "limiar": 0.6, "tremula": true},
        {"tipo": "luz", "xy": [1500, 260], "cor": "#FFB45A", "raio": 600, "intens": 0.2},
        {"tipo": "poeira", "area": [900, 0, 1920, 700], "n": 60, "raio": [1.2, 3.0], "cor": "#FFE6BF", "intens": 0.45, "ciclo": 8}
      ],
      "bloom": 0.4,
      "vinheta": 0.18,
      "transicao_saida": "dissolver", "dur_transicao": 0.5
    }
  ]
}
```

**Campos:**
- `ini` / `fim`: segundos no vídeo final (sem buracos entre os planos). A transição **não** encurta o vídeo.
- `camera`: `cx`, `cy` (centro do enquadramento, de 0 a 1) e `zoom` (≥ 1,0). Cada um aceita um número fixo ou keyframes `[[t, valor], …]`, com `t` em segundos **dentro do plano**. A suavização é automática.
- `efeitos` (coordenadas `xy` em pixels da **imagem original 1920×1080**):
  - `luz`: brilho radial. `cor`, `raio`, `intens` ou `curva` (keyframes de intensidade), `pulso` (período em s), `tremula` (chama ou lâmpada).
  - `raios`: luz volumétrica saindo de `xy`. `intens`/`curva`, `alcance` (0,3–0,5), `limiar` (0,55–0,7: quanto menor, mais raios), `tremula`.
  - `poeira`: partículas brilhando na luz. `area` [x0, y0, x1, y1], `n`, `raio`, `cor`, `intens`, `ciclo`.
  - `escurecer`: dirige o olhar, escurecendo em volta de `foco` [x, y]. `raio`, `intens`/`curva`.
  - `tremor`: sacudida de câmera. `ini` (s dentro do plano), `dur`, `amp` (0,002–0,005).
- `bloom` (0–0,6), `vinheta` (0–0,3).
- `transicao_saida`: `corte` | `dissolver` | `fusao` | `preto` | `luz` | `wipe`, com `dur_transicao`.
- `audio` (opcional): narração, alinhada pelo `atraso_audio` (s). O áudio é cortado ou completado com silêncio até a duração do vídeo.

**Para mapear coordenadas:** desenhe uma grade numerada sobre a imagem (Pillow, linhas a cada 192 px) e leia onde estão a lâmpada, o sol, o rosto etc.

### 12.2 Comandos

```bash
python motor_video.py quadros roteiro.json conferencia/     # 2 quadros por plano (início e fim), para revisar
python motor_video.py renderizar roteiro.json video.mp4     # vídeo final (usa todos os núcleos da CPU)
python motor_video.py palavras narracao.m4a > palavras.json # tempos das palavras (requer faster-whisper)
```

Desempenho de referência: ~12 s de render por segundo de vídeo numa CPU de 4 núcleos (um vídeo de 10 min leva cerca de 2 horas). Avise o autor antes de renderizar algo longo.

Prévia leve para celular:
`ffmpeg -i video.mp4 -vf scale=1280:720 -c:v libx264 -b:v 2200k -maxrate 2600k -bufsize 5000k -c:a aac -b:a 128k -movflags +faststart previa_720p.mp4`

### 12.3 Código completo — salve como `motor_video.py`

> **Para o Claude:** quando o autor pedir para gerar o vídeo, crie este arquivo exatamente como está (é testado), instale as dependências e use-o. Não reescreva do zero.

```python
#!/usr/bin/env python3
"""motor_video.py — documentário ilustrado com câmera cinematográfica a partir de imagens + roteiro JSON.

Uso:
  python motor_video.py renderizar roteiro.json saida.mp4      # gera o vídeo (16:9, 1080p, 30 fps)
  python motor_video.py quadros roteiro.json pasta/             # 1 quadro de cada plano (conferência rápida)
  python motor_video.py palavras narracao.m4a > palavras.json   # tempos de cada palavra (faster-whisper, opcional)

Dependências: Python 3.10+, numpy, opencv-python-headless, pillow, FFmpeg no PATH.
Opcional (só para 'palavras'): faster-whisper.  Tudo gratuito e local; nenhuma API paga.
"""
from __future__ import annotations

import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 1920, 1080, 30
ESC = 1.5                      # a imagem-fonte é ampliada 1,5x para o zoom não perder nitidez
SW, SH = int(W * ESC), int(H * ESC)
XF = {"dissolver": "dissolve", "fusao": "fade", "preto": "fadeblack", "luz": "fadewhite", "wipe": "wipeleft"}


# ---------------------------------------------------------------- utilidades
def curva(t, v, padrao=0.0):
    """Valor constante ou keyframes [[t, valor], ...] com suavização (ease in-out)."""
    if v is None:
        return padrao
    if isinstance(v, (int, float)):
        return float(v)
    if t <= v[0][0]:
        return float(v[0][1])
    for (t0, a), (t1, b) in zip(v, v[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return float(v[-1][1])


def cor(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def tela(img, luz):            # mistura "screen": clareia sem estourar
    return 1 - (1 - img) * (1 - np.clip(luz, 0, 1))


_U, _V = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


# ---------------------------------------------------------------- plano
class Plano:
    def __init__(self, p: dict, pasta: Path):
        self.p, self.dur = p, p["fim"] - p["ini"]
        img = cv2.imread(str(pasta / p["imagem"]), cv2.IMREAD_COLOR)
        if img is None:
            raise SystemExit(f"imagem não encontrada: {pasta / p['imagem']}")
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]                       # recorta para 16:9 (cover) e amplia
        alvo = W / H
        if w / h > alvo:
            nw = int(h * alvo); img = img[:, (w - nw) // 2:(w - nw) // 2 + nw]
        else:
            nh = int(w / alvo); img = img[(h - nh) // 2:(h - nh) // 2 + nh]
        self.src = cv2.resize(img, (SW, SH), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
        rnd = random.Random(p.get("semente", 7))
        self.part = []
        for ef in p.get("efeitos", []):
            if ef["tipo"] == "poeira":
                x0, y0, x1, y1 = ef.get("area", [0, 0, W, H])
                for _ in range(ef.get("n", 50)):
                    self.part.append((ef, rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0, 1),
                                      rnd.uniform(*ef.get("raio", [1.2, 3.0])), rnd.uniform(-8, 8), rnd.uniform(-14, -3)))

    def camera(self, t):
        c = self.p.get("camera", {})
        z = max(1.0, curva(t, c.get("zoom"), 1.0))
        cx, cy = curva(t, c.get("cx"), 0.5), curva(t, c.get("cy"), 0.5)
        for ef in self.p.get("efeitos", []):
            if ef["tipo"] == "tremor" and ef["ini"] <= t <= ef["ini"] + ef.get("dur", 0.4):
                a = ef.get("amp", 0.003) * (1 - (t - ef["ini"]) / ef.get("dur", 0.4))
                cx += a * math.sin(t * 91); cy += a * math.cos(t * 77)
        vw, vh = SW / z, SH / z
        x0 = min(max(cx * SW - vw / 2, 0), SW - vw)
        y0 = min(max(cy * SH - vh / 2, 0), SH - vh)
        s = W / vw
        return s, x0, y0

    def ponto(self, xy, cam):  # coordenadas da imagem original (1920x1080) -> tela
        s, x0, y0 = cam
        return (xy[0] * ESC - x0) * s, (xy[1] * ESC - y0) * s, s / ESC

    def quadro(self, t):
        cam = self.camera(t)
        s, x0, y0 = cam
        M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
        img = cv2.warpAffine(self.src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        for ef in self.p.get("efeitos", []):
            tp = ef["tipo"]
            if tp == "luz":
                k = curva(t, ef.get("curva"), ef.get("intens", 0.3))
                if ef.get("pulso"):
                    k *= 0.75 + 0.25 * math.sin(t * 2 * math.pi / ef["pulso"])
                if ef.get("tremula"):
                    k *= 0.9 + 0.1 * math.sin(t * 13.1) * math.sin(t * 7.3)
                lx, ly, e = self.ponto(ef["xy"], cam)
                r = ef.get("raio", 300) * e
                g = np.exp(-((_U - lx) ** 2 + (_V - ly) ** 2) / (2 * (r / 2.2) ** 2))
                img = tela(img, g[..., None] * cor(ef.get("cor", "#FFC27A")) * k)
            elif tp == "raios":    # luz volumétrica: borra as áreas claras em direção à fonte
                k = curva(t, ef.get("curva"), ef.get("intens", 0.35))
                if ef.get("tremula"):
                    k *= 0.9 + 0.1 * math.sin(t * 11.7)
                lx, ly, _ = self.ponto(ef["xy"], cam)
                peq = cv2.resize(img, (W // 4, H // 4))
                lum = peq.mean(axis=2)
                mask = np.clip((lum - ef.get("limiar", 0.6)) / 0.4, 0, 1)
                acc = np.zeros_like(mask)
                cx4, cy4 = lx / 4, ly / 4
                for i in range(16):
                    f = 1 - ef.get("alcance", 0.4) * i / 16
                    Mi = np.float32([[f, 0, cx4 * (1 - f)], [0, f, cy4 * (1 - f)]])
                    acc += cv2.warpAffine(mask, Mi, (W // 4, H // 4))
                acc = cv2.resize(acc / 16, (W, H))
                img = tela(img, acc[..., None] * cor(ef.get("cor", "#FFD29A")) * k)
            elif tp == "escurecer":  # foca o olhar: escurece em volta de um ponto
                k = curva(t, ef.get("curva"), ef.get("intens", 0.5))
                fx, fy, e = self.ponto(ef["foco"], cam)
                d = np.sqrt((_U - fx) ** 2 + (_V - fy) ** 2) / (ef.get("raio", 500) * e)
                img = img * (1 - k * np.clip(d - 0.6, 0, 1))[..., None]
        for ef, x, y, fase, r, vx, vy in self.part:  # partículas de poeira na luz
            ciclo = ef.get("ciclo", 8.0)
            tt = (t / ciclo + fase) % 1
            px, py, e = self.ponto((x + vx * tt * ciclo, y + vy * tt * ciclo), cam)
            a = math.sin(math.pi * tt) * ef.get("intens", 0.45)
            rr = max(1.0, r * e * 2.5)
            x0_, x1_, y0_, y1_ = int(px - 3 * rr), int(px + 3 * rr) + 1, int(py - 3 * rr), int(py + 3 * rr) + 1
            if x1_ <= 0 or y1_ <= 0 or x0_ >= W or y0_ >= H:
                continue
            x0_, y0_, x1_, y1_ = max(x0_, 0), max(y0_, 0), min(x1_, W), min(y1_, H)
            g = np.exp(-((_U[y0_:y1_, x0_:x1_] - px) ** 2 + (_V[y0_:y1_, x0_:x1_] - py) ** 2) / (2 * (rr / 2) ** 2))
            img[y0_:y1_, x0_:x1_] = tela(img[y0_:y1_, x0_:x1_], g[..., None] * cor(ef.get("cor", "#FFE6BF")) * a)
        # acabamento: bloom, vinheta e grão grosso (grão fino infla o bitrate)
        b = self.p.get("bloom", 0.35)
        if b:
            br = np.clip(img - 0.7, 0, 1)
            img = tela(img, cv2.GaussianBlur(br, (0, 0), 18) * b * 2)
        r2 = ((_U - W / 2) / (W / 2)) ** 2 + ((_V - H / 2) / (H / 2)) ** 2
        img = img * (1 - self.p.get("vinheta", 0.18) * r2 * 0.5)[..., None]
        rng = np.random.default_rng(int(t * FPS) + 11)
        grao = cv2.resize(rng.normal(0, 0.012, (H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
        img = img + grao[..., None]
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- render
def x264(crf="18", maxrate="12M"):
    return ["-c:v", "libx264", "-preset", "slow", "-crf", crf, "-maxrate", maxrate, "-bufsize", "24M",
            "-pix_fmt", "yuv420p", "-r", str(FPS)]


def _render_plano(args):
    p, pasta, saida = args
    pl = Plano(p, Path(pasta))
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", *x264("16", "24M"), saida], stdin=subprocess.PIPE)
    for i in range(max(1, round(p["fim_render"] * FPS - p["ini"] * FPS))):
        proc.stdin.write(pl.quadro(i / FPS).tobytes())
    proc.stdin.close(); proc.wait()
    return p["id"]


def renderizar(arq_spec, saida):
    spec = json.loads(Path(arq_spec).read_text(encoding="utf-8"))
    pasta = (Path(arq_spec).parent / spec.get("pasta_imagens", ".")).resolve()
    planos = spec["planos"]
    tmp = Path(tempfile.mkdtemp(prefix="planos_"))
    tarefas, info = [], []
    for k, p in enumerate(planos):
        tr = p.get("transicao_saida", "corte")
        d = p.get("dur_transicao", 0.5) if tr != "corte" and k + 1 < len(planos) else 0
        q = dict(p, fim_render=p["fim"] + d)        # sobra para a transição (a duração total não muda)
        arq = tmp / f"{k:03d}.mp4"
        tarefas.append((q, str(pasta), str(arq)))
        info.append((arq, q["fim_render"] - p["ini"], tr, d))
    with ProcessPoolExecutor() as ex:
        for r in ex.map(_render_plano, tarefas):
            print("plano pronto:", r, file=sys.stderr)
    ent, fil = [], []
    for k, (a, *_r) in enumerate(info):
        ent += ["-i", str(a)]
        fil.append(f"[{k}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1,settb=1/{FPS}[s{k}]")
    atual, T = "s0", info[0][1]
    for k in range(1, len(info)):
        tr, d = info[k - 1][2], info[k - 1][3]
        if tr == "corte" or d <= 0:   # depois de concat, refazer fps/settb evita erro de timebase no xfade
            fil.append(f"[{atual}][s{k}]concat=n=2:v=1:a=0,fps={FPS},settb=1/{FPS}[x{k}]"); T += info[k][1]
        else:
            fil.append(f"[{atual}][s{k}]xfade=transition={XF.get(tr, 'fade')}:duration={d:.3f}:offset={T - d:.3f}[x{k}]")
            T += info[k][1] - d
        atual = f"x{k}"
    fim = spec.get("fade_final", 1.2)
    fil.append(f"[{atual}]fade=t=in:st=0:d=0.4,fade=t=out:st={max(0, T - fim):.3f}:d={fim}[v]")
    cmd = ["ffmpeg", "-v", "error", "-y", *ent]
    audio = spec.get("audio")
    if audio:
        cmd += ["-i", str((Path(arq_spec).parent / audio).resolve())]
        fil.append(f"[{len(info)}:a]adelay={int(spec.get('atraso_audio', 0) * 1000)}:all=1,apad,atrim=0:{T:.3f},"
                   f"afade=t=out:st={max(0, T - 1):.3f}:d=1[a]")
        cmd += ["-filter_complex", ";".join(fil), "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-filter_complex", ";".join(fil), "-map", "[v]", "-an"]
    subprocess.run(cmd + x264() + ["-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"pronto: {saida} ({T:.1f} s)", file=sys.stderr)


def quadros(arq_spec, pasta_saida):
    spec = json.loads(Path(arq_spec).read_text(encoding="utf-8"))
    pasta = (Path(arq_spec).parent / spec.get("pasta_imagens", ".")).resolve()
    out = Path(pasta_saida); out.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    for p in spec["planos"]:
        d = p["fim"] - p["ini"]
        for nome, t in (("ini", 0.0), ("fim", d * 0.95)):
            Image.fromarray(Plano(p, pasta).quadro(t)).save(out / f"{p['id']}_{nome}.jpg", quality=88)
    print(f"quadros em {out}", file=sys.stderr)


def palavras(audio):
    """Tempos de cada palavra. Decodifica com FFmpeg (evita erros do PyAV) e NÃO usa initial_prompt
    (prompt inicial faz o Whisper 'alucinar' frases)."""
    from faster_whisper import WhisperModel
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = modelo.transcribe(x, language="pt", word_timestamps=True, vad_filter=True)
    res = [{"p": w.word.strip(), "ini": round(w.start, 2), "fim": round(w.end, 2)} for s in segs for w in s.words]
    print(json.dumps(res, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "renderizar":
        renderizar(sys.argv[2], sys.argv[3])
    elif cmd == "quadros":
        quadros(sys.argv[2], sys.argv[3])
    elif cmd == "palavras":
        palavras(sys.argv[2])
    else:
        print(__doc__); sys.exit(1)
```

## 13. Como o Claude deve começar cada vídeo

Quando o autor disser o tema (ex.: "vídeo sobre por que pontes balançam"):

1. Fazer até 3 perguntas rápidas, só se forem essenciais (duração-alvo, público, se terá personagem).
2. Entregar, **em uma resposta**: (a) a tabela de evidências com fontes verificáveis; (b) o roteiro de narração por cenas; (c) a direção de arte (conceito, paleta, personagem); (d) o storyboard da sequência 1 com os prompts de imagem.
3. Esperar a aprovação e seguir o fluxo da seção 4: teste de 18 s, depois o lote, a narração, a montagem e o controle de qualidade.
4. Sempre mostrar ao autor o que foi feito, o que falta e quanto tempo o próximo passo deve levar. Ser honesto sobre limites (créditos, tempo de render, prazos).
