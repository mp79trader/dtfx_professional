#!/bin/bash

# DTFX Professional - Sistema Completo Interactivo
# Un solo script para todo: instalación, entrenamiento, backtesting y trading

set -e  # Salir si hay error

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Funciones de utilidad
print_header() {
    echo ""
    echo -e "${CYAN}════════════════════════════════════════════════════════${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}════════════════════════════════════════════════════════${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Verificar Python
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 no encontrado"
        echo "Por favor instala Python 3.10, 3.11 o 3.12"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)
    
    print_success "Python encontrado: $PYTHON_VERSION"
    
    # Verificar versión compatible
    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 13 ]; then
        print_warning "Python 3.13+ detectado"
        print_warning "Algunas librerías pueden no ser compatibles"
        print_warning "Recomendamos Python 3.10, 3.11 o 3.12"
        echo ""
        read -p "¿Continuar de todas formas? (s/n) [n]: " continue_anyway
        continue_anyway=${continue_anyway:-n}
        
        if [ "$continue_anyway" != "s" ]; then
            print_info "Por favor instala Python 3.10, 3.11 o 3.12"
            print_info "Ejemplo: sudo apt install python3.11 python3.11-venv"
            exit 1
        fi
    elif [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
        print_error "Python $PYTHON_VERSION es muy antiguo"
        print_info "Se requiere Python 3.10 o superior"
        exit 1
    fi
}

# Configurar entorno virtual
setup_venv() {
    print_header "CONFIGURACIÓN DEL ENTORNO"
    
    if [ ! -d "venv" ]; then
        print_info "Creando entorno virtual..."
        python3 -m venv venv
        print_success "Entorno virtual creado"
    else
        print_success "Entorno virtual ya existe"
    fi
    
    print_info "Activando entorno virtual..."
    if [ -f "venv/Scripts/activate" ]; then
        source venv/Scripts/activate
    else
        source venv/bin/activate
    fi
    
    print_info "Actualizando pip y setuptools..."
    pip install --upgrade pip setuptools wheel --quiet
    
    print_info "Instalando dependencias (esto puede tardar unos minutos)..."
    
    # Intentar instalación normal
    if pip install -r requirements.txt --quiet 2>/dev/null; then
        print_success "Dependencias instaladas correctamente"
    else
        print_warning "Instalación normal falló, intentando método alternativo..."
        
        # Instalar dependencias críticas primero
        print_info "Instalando dependencias críticas..."
        pip install numpy pandas scipy --quiet
        pip install pyyaml loguru python-dotenv --quiet
        
        # Instalar ML
        print_info "Instalando TensorFlow y Keras..."
        pip install tensorflow keras scikit-learn --quiet 2>/dev/null || {
            print_warning "TensorFlow falló, instalando versión compatible..."
            pip install tensorflow-cpu keras scikit-learn --quiet
        }
        
        # Instalar trading
        print_info "Instalando librerías de trading..."
        pip install yfinance backtrader --quiet
        
        # MetaTrader5 solo en Windows
        if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
            pip install MetaTrader5 --quiet 2>/dev/null || {
                print_warning "MetaTrader5 no disponible, solo se usará yfinance"
            }
        else
            print_warning "MetaTrader5 no disponible en Linux"
            print_info "Se usará yfinance para datos y backtesting"
            print_info "Para trading en vivo, usa Windows o configura Wine"
        fi
        
        # Instalar análisis técnico
        print_info "Instalando indicadores técnicos..."
        pip install ta pandas-ta --quiet
        
        # Instalar visualización
        print_info "Instalando librerías de visualización..."
        pip install matplotlib plotly seaborn --quiet
        
        print_success "Dependencias instaladas (método alternativo)"
    fi
}

# Configurar símbolo
configure_symbol() {
    print_header "CONFIGURACIÓN DE SÍMBOLO"
    echo ""
    echo "Selecciona el símbolo a operar:"
    echo ""
    echo "1) MNQZ25 - Micro Nasdaq 100 Futures (Dic 2025)"
    echo "2) MESZ25 - Micro E-mini S&P 500 Futures (Dic 2025)"
    echo "3) NQ  - Nasdaq 100 Futures (estándar)"
    echo "4) ES  - E-mini S&P 500 Futures (estándar)"
    echo ""
    read -p "Selecciona (1-4) [1]: " symbol_choice
    symbol_choice=${symbol_choice:-1}
    
    case $symbol_choice in
        1) SYMBOL="MNQZ25" ;;
        2) SYMBOL="MESZ25" ;;
        3) SYMBOL="NQ" ;;
        4) SYMBOL="ES" ;;
        *) SYMBOL="MNQZ25" ;;
    esac
    
    print_success "Símbolo seleccionado: $SYMBOL"
    
    # Actualizar config.yaml
    sed -i "s/symbol: \".*\"/symbol: \"$SYMBOL\"/" config/config.yaml
    
    export TRADING_SYMBOL=$SYMBOL
}

# Configurar timeframe
configure_timeframe() {
    echo ""
    echo "Selecciona el timeframe para análisis:"
    echo ""
    echo "1) 15M - 15 minutos (Recomendado)"
    echo "2) 1H  - 1 hora"
    echo "3) 4H  - 4 horas"
    echo "4) 1D  - Diario"
    echo ""
    read -p "Selecciona (1-4) [1]: " tf_choice
    tf_choice=${tf_choice:-1}
    
    case $tf_choice in
        1) TIMEFRAME="15M" ;;
        2) TIMEFRAME="1H" ;;
        3) TIMEFRAME="4H" ;;
        4) TIMEFRAME="1D" ;;
        *) TIMEFRAME="15M" ;;
    esac
    
    print_success "Timeframe seleccionado: $TIMEFRAME"
    export TRADING_TIMEFRAME=$TIMEFRAME
}

# Entrenar modelo
train_model() {
    print_header "ENTRENAMIENTO DE RED NEURONAL"
    
    print_info "Símbolo: $SYMBOL"
    print_info "Timeframe: $TIMEFRAME"
    print_warning "Esto puede tomar 30-60 minutos"
    echo ""
    
    read -p "¿Continuar con entrenamiento? (s/n) [s]: " confirm
    confirm=${confirm:-s}
    
    if [ "$confirm" != "s" ]; then
        print_info "Entrenamiento cancelado"
        return
    fi
    
    print_info "Descargando datos históricos y entrenando..."
    echo ""
    
    python train.py
    
    if [ $? -eq 0 ]; then
        print_success "Entrenamiento completado exitosamente"
        echo ""
        print_info "Modelo guardado en: models/dtfx_lstm_model.h5"
        echo ""
        echo "Presiona Enter para volver al menú..."
        read
    else
        print_error "Error en el entrenamiento"
        echo ""
        echo "Presiona Enter para continuar..."
        read
        exit 1
    fi
}

# Backtesting
run_backtest() {
    print_header "BACKTESTING"
    
    # Verificar que existe el modelo
    if [ ! -f "models/dtfx_lstm_model.h5" ]; then
        print_error "Modelo no encontrado"
        print_info "Debes entrenar el modelo primero (opción 1)"
        return
    fi
    
    print_info "Símbolo: $SYMBOL"
    print_info "Timeframe: $TIMEFRAME"
    echo ""
    
    # Opciones de backtesting
    echo "Opciones de backtesting:"
    echo ""
    echo "1) Backtest rápido (1 año)"
    echo "2) Backtest completo (2 años)"
    echo "3) Backtest extenso (3 años)"
    echo "4) Personalizado"
    echo ""
    read -p "Selecciona (1-4) [2]: " bt_choice
    bt_choice=${bt_choice:-2}
    
    case $bt_choice in
        1) YEARS=1 ;;
        2) YEARS=2 ;;
        3) YEARS=3 ;;
        4) 
            read -p "¿Cuántos años de datos? [2]: " YEARS
            YEARS=${YEARS:-2}
            ;;
        *) YEARS=2 ;;
    esac
    
    print_info "Ejecutando backtesting con $YEARS años de datos..."
    echo ""
    
    python backtest.py
    
    if [ $? -eq 0 ]; then
        print_success "Backtesting completado"
        echo ""
        print_info "Revisa los resultados arriba"
        echo ""
        read -p "Presiona Enter para continuar..."
    else
        print_error "Error en backtesting"
    fi
}

# Trading en demo
run_demo_trading() {
    print_header "TRADING EN DEMO"
    
    # Verificar modelo
    if [ ! -f "models/dtfx_lstm_model.h5" ]; then
        print_error "Modelo no encontrado"
        print_info "Debes entrenar el modelo primero (opción 1)"
        return
    fi
    
    print_warning "Asegúrate de tener MetaTrader 5 abierto"
    print_warning "Y configurado en config/config.yaml"
    echo ""
    
    print_info "Símbolo: $SYMBOL"
    print_info "Riesgo: 0.20% por trade"
    print_info "Max trades/día: 2"
    echo ""
    
    read -p "¿Iniciar trading en DEMO? (s/n) [s]: " confirm
    confirm=${confirm:-s}
    
    if [ "$confirm" != "s" ]; then
        print_info "Trading cancelado"
        return
    fi
    
    print_success "Iniciando trading en modo DEMO..."
    print_info "Presiona Ctrl+C para detener"
    echo ""
    
    python live_trading.py --mode demo
}

# Trading en real
run_live_trading() {
    print_header "TRADING EN REAL"
    
    # Verificar modelo
    if [ ! -f "models/dtfx_lstm_model.h5" ]; then
        print_error "Modelo no encontrado"
        print_info "Debes entrenar el modelo primero"
        return
    fi
    
    print_warning "⚠️  MODO REAL - DINERO REAL ⚠️"
    echo ""
    print_warning "Verifica que has cumplido:"
    echo "  ✓ Modelo entrenado con accuracy > 0.75"
    echo "  ✓ Backtesting con Sharpe > 1.5"
    echo "  ✓ Mínimo 1 mes en demo con resultados positivos"
    echo "  ✓ Win rate en demo > 55%"
    echo ""
    
    read -p "¿Has cumplido TODOS los requisitos? (yes/no): " confirm1
    
    if [ "$confirm1" != "yes" ]; then
        print_info "Operación cancelada"
        print_info "Prueba primero en demo (opción 3)"
        return
    fi
    
    echo ""
    print_warning "ÚLTIMA ADVERTENCIA"
    print_warning "Vas a operar con DINERO REAL"
    echo ""
    read -p "¿Estás COMPLETAMENTE seguro? (YES/no): " confirm2
    
    if [ "$confirm2" != "YES" ]; then
        print_info "Operación cancelada"
        return
    fi
    
    print_success "Iniciando trading en modo REAL..."
    print_info "Presiona Ctrl+C para detener"
    echo ""
    
    python live_trading.py --mode live
}

# Ver configuración
view_config() {
    print_header "CONFIGURACIÓN ACTUAL"
    
    echo "Símbolo: $SYMBOL"
    echo "Timeframe: $TIMEFRAME"
    echo ""
    echo "Configuración completa en: config/config.yaml"
    echo ""
    
    cat config/config.yaml | grep -A 20 "TRADING:"
    
    echo ""
    read -p "Presiona Enter para continuar..."
}

# Ver resultados
view_results() {
    print_header "RESULTADOS Y LOGS"
    
    echo "1) Ver logs de entrenamiento"
    echo "2) Ver logs de backtesting"
    echo "3) Ver logs de trading"
    echo "4) Ver modelo guardado"
    echo "5) Volver"
    echo ""
    read -p "Selecciona (1-5): " log_choice
    
    case $log_choice in
        1)
            if ls logs/training_*.log 1> /dev/null 2>&1; then
                tail -100 logs/training_*.log | less
            else
                print_error "No hay logs de entrenamiento"
            fi
            ;;
        2)
            if ls logs/backtest_*.log 1> /dev/null 2>&1; then
                tail -100 logs/backtest_*.log | less
            else
                print_error "No hay logs de backtesting"
            fi
            ;;
        3)
            if ls logs/live_trading_*.log 1> /dev/null 2>&1; then
                tail -100 logs/live_trading_*.log | less
            else
                print_error "No hay logs de trading"
            fi
            ;;
        4)
            if [ -f "models/dtfx_lstm_model.h5" ]; then
                ls -lh models/dtfx_lstm_model.h5
                print_success "Modelo encontrado"
            else
                print_error "Modelo no encontrado"
            fi
            ;;
        5)
            return
            ;;
    esac
    
    echo ""
    read -p "Presiona Enter para continuar..."
}

# Menú principal
main_menu() {
    while true; do
        clear
        print_header "DTFX PROFESSIONAL TRADING SYSTEM"
        
        echo -e "${CYAN}Símbolo actual: ${GREEN}$SYMBOL${NC}"
        echo -e "${CYAN}Timeframe: ${GREEN}$TIMEFRAME${NC}"
        echo ""
        
        echo "═══ CONFIGURACIÓN ═══"
        echo "1) Configurar símbolo y timeframe"
        echo ""
        echo "═══ DESARROLLO ═══"
        echo "2) Entrenar red neuronal (30-60 min)"
        echo "3) Ejecutar backtesting"
        echo ""
        echo "═══ TRADING ═══"
        echo "4) Trading en DEMO"
        echo "5) Trading en REAL ⚠️"
        echo ""
        echo "═══ UTILIDADES ═══"
        echo "6) Ver configuración"
        echo "7) Ver resultados y logs"
        echo "8) Ayuda"
        echo "9) Salir"
        echo ""
        
        read -p "Selecciona una opción (1-9): " choice
        
        case $choice in
            1)
                configure_symbol
                configure_timeframe
                ;;
            2)
                train_model
                ;;
            3)
                run_backtest
                ;;
            4)
                run_demo_trading
                ;;
            5)
                run_live_trading
                ;;
            6)
                view_config
                ;;
            7)
                view_results
                ;;
            8)
                show_help
                ;;
            9)
                print_success "¡Hasta luego!"
                exit 0
                ;;
            *)
                print_error "Opción inválida"
                sleep 2
                ;;
        esac
    done
}

# Ayuda
show_help() {
    print_header "AYUDA - DTFX PROFESSIONAL"
    
    cat << EOF
ORDEN RECOMENDADO:

1. Configurar símbolo (opción 1)
   - Selecciona MNQ o MES
   - Selecciona timeframe (15M recomendado)

2. Entrenar modelo (opción 2)
   - Descarga 3 años de datos automáticamente
   - Entrena red neuronal LSTM
   - Tarda 30-60 minutos
   - Verifica accuracy > 0.75

3. Backtesting (opción 3)
   - Prueba la estrategia en datos históricos
   - Verifica Sharpe Ratio > 1.5
   - Verifica Win Rate > 55%

4. Trading en Demo (opción 4)
   - Configura MT5 en config/config.yaml
   - Opera en cuenta demo mínimo 1 mes
   - Monitorea resultados diariamente

5. Trading en Real (opción 5)
   - Solo después de éxito en demo
   - Verifica todos los requisitos
   - Empieza con riesgo mínimo

ARCHIVOS IMPORTANTES:

- config/config.yaml - Configuración principal
- models/dtfx_lstm_model.h5 - Modelo entrenado
- logs/ - Todos los logs del sistema

SOPORTE:

- README.md - Documentación completa
- QUICK_START.md - Guía rápida
- SISTEMA_FINAL.md - Resumen del sistema

EOF
    
    echo ""
    read -p "Presiona Enter para continuar..."
}

# Inicio del script
clear
print_header "DTFX PROFESSIONAL - INSTALACIÓN Y CONFIGURACIÓN"

# Verificar Python
check_python

# Configurar entorno
setup_venv

# Configuración inicial
if [ -z "$TRADING_SYMBOL" ]; then
    configure_symbol
    configure_timeframe
else
    SYMBOL=$TRADING_SYMBOL
    TIMEFRAME=${TRADING_TIMEFRAME:-15M}
fi

# Menú principal
main_menu
