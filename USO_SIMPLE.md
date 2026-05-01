# 🎯 DTFX PROFESSIONAL - GUÍA DE USO SIMPLE

## ✅ TODO EN UN SOLO COMANDO

Ya no necesitas ejecutar múltiples comandos ni recordar scripts complicados.

**TODO el sistema se ejecuta desde:**

```bash
./start.sh
```

---

## 🚀 INICIO RÁPIDO (3 PASOS)

### 1. Abre la terminal y navega:

```bash
cd dtfx_professional
```

### 2. Ejecuta el script:

```bash
./start.sh
```

### 3. Sigue el menú interactivo

El sistema te guiará paso a paso.

---

## 📋 MENÚ PRINCIPAL

Cuando ejecutas `./start.sh` verás:

```
════════════════════════════════════════════════════════
DTFX PROFESSIONAL TRADING SYSTEM
════════════════════════════════════════════════════════

Símbolo actual: MNQ
Timeframe: 15M

═══ CONFIGURACIÓN ═══
1) Configurar símbolo y timeframe

═══ DESARROLLO ═══
2) Entrenar red neuronal (30-60 min)
3) Ejecutar backtesting

═══ TRADING ═══
4) Trading en DEMO
5) Trading en REAL ⚠️

═══ UTILIDADES ═══
6) Ver configuración
7) Ver resultados y logs
8) Ayuda
9) Salir

Selecciona una opción (1-9):
```

---

## 🎓 FLUJO RECOMENDADO

### **PRIMERA VEZ:**

#### Paso 1: Configurar (Opción 1)

```
Selecciona: 1

Selecciona el símbolo a operar:
1) MNQ - Micro Nasdaq 100 Futures
2) MES - Micro E-mini S&P 500 Futures
3) NQ  - Nasdaq 100 Futures (estándar)
4) ES  - E-mini S&P 500 Futures (estándar)

Selecciona (1-4) [1]: 1

✅ Símbolo seleccionado: MNQ

Selecciona el timeframe para análisis:
1) 15M - 15 minutos (Recomendado)
2) 1H  - 1 hora
3) 4H  - 4 horas
4) 1D  - Diario

Selecciona (1-4) [1]: 1

✅ Timeframe seleccionado: 15M
```

#### Paso 2: Entrenar (Opción 2)

```
Selecciona: 2

════════════════════════════════════════════════════════
ENTRENAMIENTO DE RED NEURONAL
════════════════════════════════════════════════════════

ℹ️  Símbolo: MNQ
ℹ️  Timeframe: 15M
⚠️  Esto puede tomar 30-60 minutos

¿Continuar con entrenamiento? (s/n) [s]: s

ℹ️  Descargando datos históricos y entrenando...

[El sistema descarga automáticamente y entrena]

✅ Entrenamiento completado exitosamente
ℹ️  Modelo guardado en: models/dtfx_lstm_model.h5
```

#### Paso 3: Backtesting (Opción 3)

```
Selecciona: 3

════════════════════════════════════════════════════════
BACKTESTING
════════════════════════════════════════════════════════

Opciones de backtesting:
1) Backtest rápido (1 año)
2) Backtest completo (2 años)
3) Backtest extenso (3 años)
4) Personalizado

Selecciona (1-4) [2]: 2

ℹ️  Ejecutando backtesting con 2 años de datos...

[Resultados del backtesting]

Capital Final: $750.00
Retorno Total: +50.00%
Sharpe Ratio: 1.87
Win Rate: 58.26%

✅ Backtesting completado
```

#### Paso 4: Demo (Opción 4)

```
Selecciona: 4

════════════════════════════════════════════════════════
TRADING EN DEMO
════════════════════════════════════════════════════════

⚠️  Asegúrate de tener MetaTrader 5 abierto
⚠️  Y configurado en config/config.yaml

ℹ️  Símbolo: MNQ
ℹ️  Riesgo: 0.20% por trade
ℹ️  Max trades/día: 2

¿Iniciar trading en DEMO? (s/n) [s]: s

✅ Iniciando trading en modo DEMO...
ℹ️  Presiona Ctrl+C para detener

[Sistema operando en tiempo real]
```

---

## 🔄 USO DIARIO

Una vez configurado y entrenado:

```bash
./start.sh
```

**Selecciona:**

- **Opción 4** - Para operar en demo
- **Opción 7** - Para ver resultados del día
- **Opción 3** - Para re-testear con nuevos datos

---

## 📊 VER RESULTADOS (Opción 7)

```
════════════════════════════════════════════════════════
RESULTADOS Y LOGS
════════════════════════════════════════════════════════

1) Ver logs de entrenamiento
2) Ver logs de backtesting
3) Ver logs de trading
4) Ver modelo guardado
5) Volver

Selecciona (1-5):
```

---

## ⚙️ CAMBIAR CONFIGURACIÓN (Opción 6)

```
════════════════════════════════════════════════════════
CONFIGURACIÓN ACTUAL
════════════════════════════════════════════════════════

Símbolo: MNQ
Timeframe: 15M

TRADING:
  symbol: "MNQ"
  use_yfinance: true
  use_mt5: true

  risk:
    percent_per_trade: 0.20
    max_daily_loss: 0.80
    max_trades_per_day: 2
```

---

## 🎯 CARACTERÍSTICAS DEL SCRIPT

### ✅ Instalación Automática

- Crea entorno virtual
- Instala todas las dependencias
- Configura todo automáticamente

### ✅ Configuración Interactiva

- Selecciona símbolo (MNQ, MES, NQ, ES)
- Selecciona timeframe (15M, 1H, 4H, 1D)
- Actualiza config.yaml automáticamente

### ✅ Entrenamiento Guiado

- Descarga datos de yfinance
- Muestra progreso en tiempo real
- Valida resultados automáticamente

### ✅ Backtesting Flexible

- Opciones de 1, 2 o 3 años
- Muestra resultados completos
- Guarda logs automáticamente

### ✅ Trading Seguro

- Modo demo primero
- Confirmaciones múltiples para real
- Detección automática de errores

### ✅ Monitoreo Fácil

- Ver logs en cualquier momento
- Revisar configuración actual
- Ayuda integrada

---

## 🔥 VENTAJAS

### Antes (Complicado):

```bash
# Instalar
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configurar
nano config/config.yaml
# Editar manualmente...

# Entrenar
python train.py

# Backtest
python backtest.py

# Trading
python live_trading.py --mode demo
```

### Ahora (Simple):

```bash
./start.sh
# Selecciona opciones del menú
# ¡Listo!
```

---

## 💡 TIPS

### 1. Primera Ejecución

La primera vez tarda más porque instala dependencias.
Ejecuciones posteriores son instantáneas.

### 2. Cambiar Símbolo

Puedes cambiar de MNQ a MES en cualquier momento:

- Ejecuta `./start.sh`
- Selecciona opción 1
- Elige nuevo símbolo
- Re-entrena (opción 2)

### 3. Ver Progreso

Mientras entrena o hace backtest, verás el progreso en tiempo real.

### 4. Detener Trading

Si estás en modo demo/real, presiona `Ctrl+C` para detener.

### 5. Logs Persistentes

Todos los logs se guardan en `logs/` para revisión posterior.

---

## ⚠️ IMPORTANTE

### Antes de Trading Real:

1. ✅ Entrena con accuracy > 0.75
2. ✅ Backtest con Sharpe > 1.5
3. ✅ 1+ mes en demo positivo
4. ✅ Win rate > 55%

El script te recordará esto antes de permitir modo real.

---

## 🚀 EMPIEZA AHORA

```bash
cd dtfx_professional
./start.sh
```

**Selecciona opción 1 para configurar**
**Luego opción 2 para entrenar**

---

## 📞 AYUDA INTEGRADA

Si tienes dudas, dentro del script:

- Selecciona **opción 8** para ver ayuda completa
- Muestra orden recomendado
- Explica cada opción
- Lista archivos importantes

---

## 🎉 CONCLUSIÓN

**Ya no necesitas recordar comandos complicados.**

**TODO está en un solo lugar:**

```bash
./start.sh
```

**El sistema te guía paso a paso.**

**¡Así de simple! 🚀**

---

*Sistema profesional simplificado para máxima facilidad de uso*
