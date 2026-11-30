@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo == Produtora de documentarios - instalacao ==
where python >nul 2>nul
if errorlevel 1 goto sem_python
python --version
where ffmpeg >nul 2>nul
if errorlevel 1 goto sem_ffmpeg
goto venv

:sem_python
echo Python nao encontrado. Instale gratuitamente: winget install Python.Python.3.12
echo ou baixe em https://www.python.org/downloads/ (marque "Add python.exe to PATH"). Depois rode este arquivo de novo.
pause
exit /b 1

:sem_ffmpeg
echo FFmpeg nao encontrado (gratuito, necessario para editar e renderizar).
set "R="
set /p R=Instalar agora com o winget? [s/N] 
if /i not "%R%"=="s" goto ffmpeg_manual
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
:ffmpeg_manual
echo Feche e abra esta janela de novo para o FFmpeg entrar no PATH e rode instalar.bat outra vez.
echo (Manual: https://www.gyan.dev/ffmpeg/builds/ - versao "release full")
pause
exit /b 1

:venv
echo Criando ambiente virtual em 16_AUTOMACOES\.venv (nao altera o Python do sistema)...
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip -q
echo Instalando: numpy, Pillow, faster-whisper (transcricao local)...
pip install -r requirements.txt -q
python -m playwright install chromium
set "Y="
set /p Y=Instalar tambem as bibliotecas de publicacao no YouTube (opcional)? [s/N] 
if /i "%Y%"=="s" pip install -r requirements-youtube.txt -q
python produtora.py diagnostico
echo "Gerando vinheta e encerramento em alta resolução (~2 min)..."
python produtora.py identidade
echo.
echo Pronto! Para abrir o painel, clique duas vezes em abrir_painel.bat
pause
