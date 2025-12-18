@echo off
echo Instalando Quantum Doge Trader...
echo.

rem Criar ambiente virtual (opcional)
python -m venv venv
call venv\Scripts\activate.bat

rem Instalar dependências básicas
pip install python-binance pandas numpy matplotlib python-dotenv colorlog

rem Instalar em modo desenvolvimento
pip install -e .

echo.
echo Instalação concluída!
echo Para executar: python run.py
pause