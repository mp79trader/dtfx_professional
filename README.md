# DTFX Professional Trading System

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![MetaTrader 5](https://img.shields.io/badge/Platform-MetaTrader%205-blue.svg)](https://www.metatrader5.com/)
[![Machine Learning](https://img.shields.io/badge/ML-LSTM-orange.svg)](https://en.wikipedia.org/wiki/Long_short-term_memory)

Sistema de trading institucional completo con Machine Learning para futuros NQ/ES, diseñado para operar basándose en estructura de mercado (SMC) y validación mediante Inteligencia Artificial.

---

## 📌 Tabla de Contenidos
- [🎯 Características](#-características)
- [📋 Requisitos](#-requisitos)
- [🚀 Instalación](#-instalación)
- [📚 Uso](#-uso)
- [📊 Estructura del Proyecto](#-estructura-del-proyecto)
- [🎓 Cómo Funciona](#-cómo-funciona)
- [📈 Optimización](#-optimización)
- [🔧 Solución de Problemas](#-solución-de-problemas)
- [📝 Licencia](#-licencia)

## 🎯 Características

### Análisis de Mercado
- ✅ Detección automática de Swing Highs/Lows
- ✅ Identificación de BOS (Break of Structure)
- ✅ Detección de CHoCH (Change of Character)
- ✅ Zonas Supply/Demand automáticas
- ✅ Fibonacci automático (30%, 50%, 70%)
- ✅ Análisis multitemporal (1M, 5M, 15M, 1H, 4H, 1D)

### Machine Learning
- ✅ Red Neuronal LSTM para validación de zonas
- ✅ Entrenamiento con datos históricos
- ✅ Predicción de probabilidad de éxito
- ✅ Features multitemporales y técnicos

### Gestión de Riesgo
- ✅ Riesgo dinámico por trade (0.25%)
- ✅ Stop Loss y Take Profit automáticos
- ✅ Trailing Stop con EMA21
- ✅ Breakeven automático
- ✅ Máximo 1-3 trades por día

### Ejecución
- ✅ Conexión directa con MetaTrader 5
- ✅ Ejecución automática de órdenes
- ✅ Gestión de posiciones en tiempo real
- ✅ Cambio automático de dirección

## 📋 Requisitos

### Software
- Python 3.10 o superior
- MetaTrader 5
- Cuenta de trading (demo o real)

### Hardware Recomendado
- CPU: 4+ cores
- RAM: 8GB mínimo
- Disco: 10GB libres
- Internet: Conexión estable

## 🚀 Instalación

### 1. Clonar o Descargar

```bash
cd dtfx_professional
```

### 2. Crear Entorno Virtual

```bash
python -m venv venv

# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Instalar Dependencias

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configurar MT5

Edita `config/config.yaml`:

```yaml
MT5:
  account: 12345678  # Tu número de cuenta
  password: "tu_password"
  server: "tu_servidor"
```

### 5. Configurar Parámetros de Trading

En `config/config.yaml`, ajusta:

```yaml
TRADING:
  symbol: "NQU24"  # Tu símbolo
  risk:
    percent_per_trade: 0.25
    max_daily_loss: 1.0
    max_trades_per_day: 3
```

## 📚 Uso

### Paso 1: Entrenar la Red Neuronal

**IMPORTANTE:** Debes entrenar el modelo antes de operar.

```bash
python train.py
```

Esto:
1. Descarga 3 años de datos históricos de MT5
2. Detecta estructura de mercado y zonas
3. Crea labels de entrenamiento
4. Entrena la red neuronal LSTM
5. Guarda el modelo en `models/dtfx_lstm_model.h5`

**Tiempo estimado:** 30-60 minutos

**Salida esperada:**
```
Datos descargados: 50000+ registros
Swings detectados: 1000+ highs, 1000+ lows
Zonas detectadas: 500+ supply, 500+ demand
Labels creados: 10000+ positivos
Accuracy: 0.75+
AUC: 0.80+
```

### Paso 2: Hacer Backtesting

```bash
python backtest.py
```

Esto:
1. Carga el modelo entrenado
2. Ejecuta backtesting en datos históricos
3. Genera reporte de resultados
4. Muestra métricas de rendimiento

**Métricas clave:**
- Sharpe Ratio > 1.5
- Win Rate > 55%
- Profit Factor > 1.8
- Max Drawdown < 15%

### Paso 3: Operar en Demo

```bash
python live_trading.py --mode demo
```

Esto:
1. Conecta con MT5 en cuenta demo
2. Analiza mercado en tiempo real
3. Ejecuta trades automáticamente
4. Gestiona posiciones activas

**Monitoreo:**
- Logs en `logs/trading_{fecha}.log`
- Panel en MT5 con información en tiempo real

### Paso 4: Operar en Real (Cuando estés listo)

```bash
python live_trading.py --mode live
```

⚠️ **ADVERTENCIA:** Solo usa modo live después de:
- Entrenar modelo con accuracy > 0.75
- Backtesting con Sharpe > 1.5
- Mínimo 1 mes en demo con resultados positivos

## 📊 Estructura del Proyecto

```
dtfx_professional/
├── config/
│   └── config.yaml          # Configuración principal
├── data/
│   └── historical/          # Datos históricos
├── models/
│   ├── neural_network.py    # Red neuronal LSTM
│   ├── dtfx_lstm_model.h5   # Modelo entrenado
│   └── scaler.pkl           # Scaler para normalización
├── strategies/
│   ├── market_structure.py  # Detección de estructura
│   └── dtfx_strategy.py     # Estrategia principal
├── backtesting/
│   └── backtest_engine.py   # Motor de backtesting
├── utils/
│   ├── mt5_connector.py     # Conector MT5
│   └── helpers.py           # Funciones auxiliares
├── logs/                    # Logs del sistema
├── train.py                 # Script de entrenamiento
├── backtest.py              # Script de backtesting
├── live_trading.py          # Trading en vivo
└── requirements.txt         # Dependencias
```

## 🎓 Cómo Funciona

### 1. Análisis de Estructura

El sistema analiza el mercado en múltiples timeframes:

1. **15M (Estructura):** Detecta swings, BOS, CHoCH
2. **1M (Ejecución):** Busca entradas precisas
3. **1H/4H (Contexto):** Valida dirección general

### 2. Detección de Zonas

Identifica zonas Supply/Demand basándose en:
- Mechas significativas (>1.5x del cuerpo)
- Rechazo con volumen alto
- Ruptura de estructura previa

### 3. Fibonacci Automático

Traza niveles desde:
- **Origen:** Mecha que sacó liquidez
- **Destino:** Punto de ruptura
- **Niveles:** 30%, 50%, 70%

### 4. Validación con IA

La red neuronal evalúa:
- Patrón de velas
- Volumen relativo
- Indicadores técnicos
- Contexto multitemporal

**Salida:** Probabilidad 0-1 (>0.8 = entrada válida)

### 5. Gestión de Trade

Una vez en posición:
1. **SL inicial:** En extremo de zona (o 70% Fibonacci)
2. **TP:** En extensiones Fibonacci (127%, 162%)
3. **Breakeven:** A 30 pips de ganancia
4. **Trailing:** Con EMA21

### 6. Cambio de Dirección

Si el precio toca zona contraria:
1. Cierra posición actual
2. Abre posición opuesta
3. Ajusta SL/TP automáticamente

## 📈 Optimización

### Ajustar Parámetros

Edita `config/config.yaml`:

```yaml
STRUCTURE:
  swing_detection:
    lookback_period: 5      # Más bajo = más swings
    min_swing_size: 20      # Más bajo = swings menores
  
  supply_demand:
    min_zone_size: 15       # Tamaño mínimo de zona
    max_zone_size: 60       # Tamaño máximo de zona
```

### Reentrenar Modelo

Después de cambiar parámetros:

```bash
python train.py
```

### Optimización Genética

Para encontrar mejores parámetros:

```bash
python optimize.py --method genetic --generations 50
```

## 🔧 Solución de Problemas

### Error: "No se pudo conectar a MT5"

1. Verifica que MT5 esté abierto
2. Revisa credenciales en `config.yaml`
3. Prueba con cuenta demo primero

### Error: "Accuracy muy baja (<0.60)"

1. Descarga más datos históricos
2. Ajusta parámetros de detección de zonas
3. Aumenta `lookback_candles` en red neuronal

### Error: "Pocas zonas detectadas"

1. Reduce `min_swing_size`
2. Reduce `min_zone_size`
3. Aumenta rango de fechas de entrenamiento

### Backtesting con pérdidas

1. Aumenta filtros (ADX, ATR)
2. Reduce `max_trades_per_day`
3. Aumenta `min_swing_size` para swings más fuertes

## 📞 Soporte

Para problemas o preguntas:

1. Revisa logs en `logs/`
2. Verifica configuración en `config/config.yaml`
3. Asegúrate de tener modelo entrenado

## ⚠️ Advertencias

1. **Riesgo:** Trading implica riesgo de pérdida de capital
2. **Demo primero:** Siempre prueba en demo antes de real
3. **Backtesting:** No garantiza resultados futuros
4. **Monitoreo:** Supervisa el sistema regularmente
5. **Capital:** Solo usa capital que puedas permitirte perder

## 📝 Licencia

Este proyecto está bajo la Licencia MIT - mira el archivo [LICENSE](LICENSE) para detalles.

---

**Desarrollado con ❤️ para traders profesionales**
