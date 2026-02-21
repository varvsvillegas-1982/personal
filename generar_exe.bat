@echo off
echo ============================================
echo  Generador de .EXE - Calculadora Productos
echo ============================================
echo.

REM Verificar que Python está instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no encontrado.
    echo Descargalo desde: https://www.python.org/downloads/
    echo Asegurate de marcar "Add Python to PATH" al instalar.
    pause
    exit /b 1
)

echo [1/3] Instalando PyInstaller...
pip install pyinstaller --quiet

echo [2/3] Generando el ejecutable...
pyinstaller --onefile --windowed --name "Calculadora_Productos" calculadora_productos.py

echo [3/3] Listo!
echo.
echo El archivo .exe esta en la carpeta: dist\Calculadora_Productos.exe
echo.
pause
