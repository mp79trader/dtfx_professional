@echo off
:: DTFX Professional - Environment Setup Script (Windows)

echo 🚀 Iniciando configuracion del entorno para DTFX Professional...

:: Verificar si Python esta instalado
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ Error: Python no esta instalado o no esta en el PATH.
    pause
    exit /b 1
)

:: Crear entorno virtual si no existe
if not exist venv (
    echo 📦 Creando entorno virtual (venv)...
    python -m venv venv
) else (
    echo ✅ El entorno virtual ya existe.
)

:: Activar entorno virtual e instalar dependencias
echo 🔌 Activando entorno virtual e instalando dependencias...
call venv\Scripts\activate && (
    echo 🆙 Actualizando pip...
    python -m pip install --upgrade pip
    if exist requirements.txt (
        echo 📥 Instalando dependencias desde requirements.txt...
        pip install -r requirements.txt
    ) else (
        echo ⚠️ Advertencia: requirements.txt no encontrado.
    )
)

echo ✨ Configuracion completada con exito.
echo 💡 Para activar el entorno manualmente, usa: venv\Scripts\activate
pause
