#!/bin/bash
# Monta o EP01 completo: seq1 + cenas 7–19 (voz real) + cenas 20–45 (voz clonada, reajustadas ao tempo da fala).
set -e
R=/home/user/site-priscila/YOUTUBE_DOCUMENTARIOS
V=$R/04_NARRACOES/EP01_atencao-roubada/voz_ia
E=$R/07_PROJETOS_DE_EDICAO/EP01_atencao-roubada
F=$R/08_DOCUMENTARIOS_FINALIZADOS/EP01_atencao-roubada
mkdir -p $E/parte2_voz

# 1) trilha da voz clonada: cenas com 1,2 s de pausa entre elas + tempos de cada cena
python3 - <<'EOF'
import json, subprocess
from pathlib import Path
R=Path('/home/user/site-priscila/YOUTUBE_DOCUMENTARIOS'); V=R/'04_NARRACOES/EP01_atencao-roubada/voz_ia'
E=R/'07_PROJETOS_DE_EDICAO/EP01_atencao-roubada/parte2_voz'
PAUSA, LEAD = 1.2, 0.6
cenas=list(range(20,46)); tempos={}; t=LEAD; lista=[]
silencio=E/'pausa.wav'
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','anullsrc=r=24000:cl=mono','-t',str(PAUSA),str(silencio)],check=True)
lead=E/'lead.wav'
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','anullsrc=r=24000:cl=mono','-t',str(LEAD),str(lead)],check=True)
lista.append(lead)
for c in cenas:
    w=V/'cenas'/f'cena_{c:02d}.wav'
    d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(w)],capture_output=True,text=True).stdout)
    ini=t; t+=d+PAUSA; tempos[c]=(round(ini,3),round(t,3)); lista+= [w, silencio]
(E/'lista.txt').write_text(''.join(f"file '{p}'\n" for p in lista))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(E/'lista.txt'),'-af','loudnorm=I=-16:TP=-2:LRA=9','-ar','48000','-ac','2',str(E/'narracao_clonada.wav')],check=True)
json.dump(tempos,open(E/'tempos_cenas.json','w'),indent=1)
# 2) reajusta o roteiro de câmera: cada cena ocupa exatamente o tempo da sua fala
spec=json.load(open(R/'03_ROTEIROS/EP01_atencao-roubada/parte2_cenas20_45_silencioso_cine.json'))
novos=[];
for c in cenas:
    ps=[p for p in spec['planos'] if p['id'].startswith(f'C{c}')]
    ini,fim=tempos[c]
    if c==20: ini=0.0
    d=(fim-ini)/len(ps)
    for j,p in enumerate(ps):
        q=dict(p); od=p['fim']-p['ini']; k=d/od
        def esc(v): return [[round(tt*k,3),val] for tt,val in v] if isinstance(v,list) else v
        q['camera']={kk:esc(vv) for kk,vv in p['camera'].items()}
        q['efeitos']=[{kk:(esc(vv) if kk=='curva' else vv) for kk,vv in e.items()} for e in p.get('efeitos',[])]
        q['ini']=round(ini+j*d,3); q['fim']=round(ini+(j+1)*d,3); novos.append(q)
mono=[p for p in spec['planos'] if p.get('gerador')][0]; fim=novos[-1]['fim']
novos.append(dict(mono, ini=fim, fim=round(fim+5,3)))
spec['planos']=novos; spec['sequencia']='EP01 cenas 20–45 com narração (voz clonada da autora)'
json.dump(spec,open(R/'03_ROTEIROS/EP01_atencao-roubada/parte2_cenas20_45_voz_cine.json','w'),ensure_ascii=False,indent=1)
print('duracao parte2:', round(fim+5,1))
EOF

# 3) render das cenas 20–45 no novo tempo
cd $R/16_AUTOMACOES
python3 -c "
from produtora import cinema
from produtora.config import RAIZ
cinema.montar(RAIZ/'03_ROTEIROS/EP01_atencao-roubada/parte2_cenas20_45_voz_cine.json', RAIZ/'07_PROJETOS_DE_EDICAO/EP01_atencao-roubada/parte2_voz/cenas20_45.mp4')"

# 4) junta tudo com as duas trilhas de voz
cd $E
T1=$(ffprobe -v error -show_entries format=duration -of csv=p=0 seq1_completa.mp4)
T2=$(ffprobe -v error -show_entries format=duration -of csv=p=0 parte1/cenas07_19.mp4)
T3=$(ffprobe -v error -show_entries format=duration -of csv=p=0 parte2_voz/cenas20_45.mp4)
P1=$(python3 -c "print($T1+$T2)"); TT=$(python3 -c "print($T1+$T2+$T3)")
ffmpeg -v error -y -i seq1_completa.mp4 -i parte1/cenas07_19.mp4 -i parte2_voz/cenas20_45.mp4 \
  -i parte1/narracao_com_vinheta.wav -i parte2_voz/narracao_clonada.wav -filter_complex \
  "[0:v]settb=1/30,fps=30,format=yuv420p,setsar=1[a];[1:v]settb=1/30,fps=30,format=yuv420p,setsar=1[b];[2:v]settb=1/30,fps=30,format=yuv420p,setsar=1[c];[a][b][c]concat=n=3:v=1:a=0[v];\
[3:a]aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=0:$P1[n1];[4:a]aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=0:$T3[n2];[n1][n2]concat=n=2:v=0:a=1,afade=t=out:st=$(python3 -c "print($TT-1.5)"):d=1.5[au]" \
  -map "[v]" -map "[au]" -c:v libx264 -preset slow -crf 18 -maxrate 10M -bufsize 20M -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $F/EP01_completo_com_narracao_1080p.mp4
# 5) prévia leve (< 95 MB)
BR=$(python3 -c "print(int(88*8*1000/$TT - 128))")
ffmpeg -v error -y -i $F/EP01_completo_com_narracao_1080p.mp4 -vf scale=1280:720 -c:v libx264 -preset slow -b:v ${BR}k -maxrate $((BR*12/10))k -bufsize $((BR*2))k -c:a aac -b:a 128k -movflags +faststart $F/PREVIA_EP01_completo_com_narracao_720p.mp4
echo "PRONTO $TT s"; du -h $F/PREVIA_EP01_completo_com_narracao_720p.mp4
