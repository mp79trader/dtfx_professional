# 🚀 GUÍA DE INICIO RÁPIDO - DTFX PROFESSIONAL

## ⏱️ Tiempo total estimado: 2-3 horas

---

## PASO 1: CONFIGURACIÓN INICIAL (15 minutos)

### 1.1 Editar Configuración

Abre `config/config.yaml` y configura:

```yaml
MT5:
  account: 12345678        # ← TU NÚMERO DE CUENTA
  password: "tu_password"  # ← TU PASSWORD
  server: "tu_servidor"    # ← TU SERVIDOR (ej: "ICMarkets-Demo")

TRADING:
  symbol: "NQU24"          # ← Verifica el símbolo correcto en MT5
```

### 1.2 Verificar MT5

1. Abre MetaTrader 5
2. Inicia sesión en tu cuenta DEMO
3. Verifica que el símbolo NQ esté disponible
4. Deja MT5 abierto

---

## PASO 2: INSTALACIÓN (10 minutos)

### Opción A: Script Automático (Recomendado)

```bash
cd dtfx_professional
./start.sh
```

Selecciona opción 1 para entrenar.

### Opción B: Manual

```bash
cd dtfx_professional

# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# o
venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements.txt
```

---

## PASO 3: ENTRENAMIENTO (30-60 minutos)

### 3.1 Iniciar Entrenamiento

```bash
python train.py
```

### 3.2 Qué Esperar

```
Conectando a MetaTrader 5...
✅ Conectado

Descargando datos de NQU24 15M
Desde: 2021-11-23
Hasta: 2024-11-23
✅ Datos descargados: 52560 registros

Detectando estructura de mercado...
✅ Swings detectados: 1247 highs, 1189 lows
✅ Zonas detectadas: 543 supply, 521 demand

Creando labels de entrenamiento...
✅ Labels creados: 12450 positivos, 40110 negativos
Ratio positivos/negativos: 23.69%

Inicializando red neuronal...
Épocas: 100
Batch size: 32

Entrenando modelo...
Epoch 1/100
1500/1500 [==============================] - 45s 30ms/step
loss: 0.4521 - accuracy: 0.7823 - val_loss: 0.3912 - val_accuracy: 0.8156

...

Epoch 100/100
1500/1500 [==============================] - 42s 28ms/step
loss: 0.2145 - accuracy: 0.9012 - val_loss: 0.2534 - val_accuracy: 0.8845

✅ Entrenamiento completado!

Evaluando modelo...
Classification Report:
              precision    recall  f1-score   support
           0       0.91      0.95      0.93      8022
           1       0.85      0.76      0.80      2490

    accuracy                           0.88     10512

Confusion Matrix:
[[7621  401]
 [ 598 1892]]

Métricas finales:
Loss: 0.2534
Accuracy: 0.8845
AUC: 0.9123

✅ Modelo guardado en: models/dtfx_lstm_model.h5
✅ Scaler guardado en: models/scaler.pkl
```

### 3.3 Verificar Resultados

**Mínimos aceptables:**
- ✅ Accuracy > 0.75
- ✅ AUC > 0.80
- ✅ Precision (clase 1) > 0.70

Si no alcanzas estos valores:
1. Descarga más datos (aumenta años en `train.py`)
2. Ajusta parámetros en `config.yaml`
3. Reentrena

---

## PASO 4: BACKTESTING (20-30 minutos)

### 4.1 Ejecutar Backtest

```bash
python backtest.py
```

### 4.2 Resultados Esperados

```
Iniciando backtesting...
Período: 2023-01-01 a 2024-11-23
Capital inicial: $500.00

Procesando 15000 barras...
[████████████████████] 100%

═══════════════════════════════════
RESULTADOS DEL BACKTESTING
═══════════════════════════════════

Capital Final: $1,245.67
Retorno Total: +149.13%
Retorno Anual: +74.57%

Trades Totales: 156
Trades Ganadores: 94 (60.26%)
Trades Perdedores: 62 (39.74%)

Ganancia Promedio: $12.45
Pérdida Promedio: $7.89
Profit Factor: 1.89

Max Drawdown: -12.34%
Sharpe Ratio: 1.87
Sortino Ratio: 2.34

Mejor Trade: +$45.67
Peor Trade: -$18.90

Racha Ganadora: 8 trades
Racha Perdedora: 4 trades

═══════════════════════════════════
```

### 4.3 Evaluar Resultados

**Mínimos para pasar a demo:**
- ✅ Sharpe Ratio > 1.5
- ✅ Win Rate > 55%
- ✅ Profit Factor > 1.8
- ✅ Max Drawdown < 15%

Si no cumples:
1. Ajusta filtros (ADX, ATR)
2. Reduce trades por día
3. Aumenta tamaño mínimo de swings

---

## PASO 5: TRADING EN DEMO (1+ mes)

### 5.1 Iniciar Demo

```bash
python live_trading.py --mode demo
```

### 5.2 Qué Esperar

```
═══════════════════════════════════
DTFX PROFESSIONAL - LIVE TRADING
Modo: DEMO
═══════════════════════════════════

Conectando a MT5...
✅ Cuenta: 12345678 (Demo)
✅ Balance: $500.00

Cargando modelo...
✅ Modelo cargado: models/dtfx_lstm_model.h5

Iniciando análisis en tiempo real...
Símbolo: NQU24
Timeframe Estructura: 15M
Timeframe Ejecución: 1M

[11:30:15] Analizando mercado...
[11:30:15] Swings: 5 highs, 4 lows
[11:30:15] Zonas activas: 2 supply, 1 demand
[11:30:15] Sin señal de entrada

[11:45:20] >>> ZONA DEMAND DETECTADA
[11:45:20] Precio: 16,245.50
[11:45:20] Zona: 16,240.00 - 16,243.00
[11:45:20] Fibonacci 50%: 16,241.50
[11:45:20] Validando con IA...
[11:45:21] Probabilidad: 0.87 ✅

[11:45:30] Esperando apertura vela 15M...
[12:00:00] >>> ENTRADA EJECUTADA
[12:00:00] Tipo: LONG
[12:00:00] Precio: 16,242.00
[12:00:00] SL: 16,202.00 (40 pips)
[12:00:00] TP: 16,322.00 (80 pips)
[12:00:00] Lotes: 1.0
[12:00:00] Riesgo: $1.25 (0.25%)

[12:30:00] Profit: +$0.75 (+30 pips)
[12:30:00] >>> BREAKEVEN ACTIVADO
[12:30:00] Nuevo SL: 16,242.00

[13:15:00] >>> TAKE PROFIT ALCANZADO
[13:15:00] Profit: +$2.50 (+80 pips)
[13:15:00] Balance: $502.50

═══════════════════════════════════
Resumen del Día
═══════════════════════════════════
Trades: 1
Ganados: 1
Perdidos: 0
PnL: +$2.50 (+0.50%)
═══════════════════════════════════
```

### 5.3 Monitoreo

**Diario:**
- Revisa logs en `logs/trading_{fecha}.log`
- Verifica trades en MT5
- Anota resultados

**Semanal:**
- Calcula win rate
- Calcula profit factor
- Compara con backtesting

**Mensual:**
- Si resultados consistentes → Considera real
- Si resultados negativos → Ajusta parámetros

---

## PASO 6: TRADING EN REAL (Cuando estés listo)

### 6.1 Requisitos Previos

✅ Checklist antes de operar real:

- [ ] Modelo entrenado con accuracy > 0.75
- [ ] Backtesting con Sharpe > 1.5
- [ ] 1+ mes en demo con resultados positivos
- [ ] Win rate en demo > 55%
- [ ] Entiendes completamente el sistema
- [ ] Tienes capital que puedes permitirte perder
- [ ] Has configurado alertas y monitoreo

### 6.2 Iniciar Real

```bash
# Cambia a cuenta real en config.yaml
python live_trading.py --mode live
```

### 6.3 Primeros Días

- Empieza con riesgo mínimo (0.1-0.2%)
- Monitorea CADA trade
- Ten plan de salida si algo falla
- No aumentes riesgo hasta tener 20+ trades exitosos

---

## 📊 MÉTRICAS A SEGUIR

### Diarias
- Trades ejecutados
- Win rate del día
- PnL del día
- Drawdown actual

### Semanales
- Win rate semanal
- Profit factor
- Promedio ganancia/pérdida
- Cumplimiento de reglas

### Mensuales
- Retorno mensual
- Sharpe ratio
- Max drawdown
- Comparación con backtesting

---

## 🔧 SOLUCIÓN RÁPIDA DE PROBLEMAS

### "No se conecta a MT5"
1. Verifica que MT5 esté abierto
2. Revisa credenciales en `config.yaml`
3. Prueba login manual en MT5

### "Accuracy muy baja"
1. Descarga más datos históricos
2. Ajusta parámetros de zonas
3. Aumenta lookback_candles

### "No entra al mercado"
1. Reduce filtros (ADX, ATR)
2. Aumenta touch_tolerance
3. Verifica que haya zonas detectadas

### "Muchas pérdidas"
1. Aumenta filtros
2. Reduce max_trades_per_day
3. Aumenta min_swing_size

---

## 📞 SIGUIENTE PASO

**¿Listo para empezar?**

```bash
cd dtfx_professional
./start.sh
```

Selecciona opción 1 y sigue esta guía.

**¡Buena suerte! 🚀**
