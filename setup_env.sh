#!/bin/bash

# DTFX Professional - Environment Setup Script (Linux/macOS)

echo "🚀 Iniciando configuración del entorno para DTFX Professional..."

# Verificar si Python está instalado
if ! command -v python3 &> /dev/null
then
    echo "❌ Error: Python 3 no está instalado. Por favor, instálalo antes de continuar."
    exit 1
fi

# Crear entorno virtual si no existe
if [ ! -d "venv" ]; then
    echo "📦 Creando entorno virtual (venv)..."
    python3 -m venv venv
else
    echo "✅ El entorno virtual ya existe."
fi

# Activar entorno virtual
echo "🔌 Activando entorno virtual..."
source venv/bin/activate

# Actualizar pip
echo "🆙 Actualizando pip..."
pip install --upgrade pip

# Instalar dependencias
if [ -f "requirements.txt" ]; then
    echo "📥 Instalando dependencias desde requirements.txt..."
    pip install -r requirements.txt
else
    echo "⚠️ Advertencia: requirements.txt no encontrado."
fi

echo "✨ Configuración completada con éxito."
echo "💡 Para activar el entorno manualmente, usa: source venv/bin/activate"
