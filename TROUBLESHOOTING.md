# 🔧 SOLUCIÓN DE PROBLEMAS - DTFX PROFESSIONAL

## ⚠️ PROBLEMA: Python 3.13 No Compatible

### Error:

```
ERROR: Cannot import 'setuptools.build_meta'
```

### Causa:

Python 3.13 es muy nuevo y algunas librerías (TensorFlow, Keras) aún no son totalmente compatibles.

### ✅ SOLUCIÓN:

#### Opción 1: Instalar Python 3.11 o 3.12 (Recomendado)

**Ubuntu/Debian:**

```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev
```

**Luego usa Python 3.11:**

```bash
# Elimina el venv actual
rm -rf dtfx_professional/venv

# Crea nuevo venv con Python 3.11
cd dtfx_professional
python3.11 -m venv venv

# Ejecuta el script
./start.sh
```

#### Opción 2: Usar pyenv (Más flexible)

```bash
# Instalar pyenv
curl https://pyenv.run | bash

# Instalar Python 3.11
pyenv install 3.11.6

# Usar Python 3.11 en este proyecto
cd dtfx_professional
pyenv local 3.11.6

# Ejecutar script
./start.sh
```

#### Opción 3: Continuar con Python 3.13 (Experimental)

El script ahora tiene instalación alternativa que intenta resolver problemas:

```bash
cd dtfx_professional

# Elimina venv anterior
rm -rf venv

# Ejecuta de nuevo
./start.sh

# Cuando pregunte si continuar con Python 3.13, responde: s
```

El script instalará las dependencias una por una, saltando las que fallen.

---

## 🐛 OTROS PROBLEMAS COMUNES

### 1. Error: "ModuleNotFoundError: No module named 'tensorflow'"

**Solución:**

```bash
cd dtfx_professional
source venv/bin/activate
pip install tensorflow-cpu  # Versión CPU (más compatible)
```

### 2. Error: "No se pudo conectar a MT5"

**Solución:**

- Abre MetaTrader 5
- Verifica que estés logueado
- Edita `config/config.yaml` con tus credenciales:
  
  ```yaml
  MT5:
  account: TU_CUENTA
  password: "TU_PASSWORD"
  server: "TU_SERVIDOR"
  ```

### 3. Error: "yfinance no descarga datos"

**Solución:**

```bash
# Actualizar yfinance
source venv/bin/activate
pip install --upgrade yfinance

# O usar MT5 en su lugar
# Edita config/config.yaml:
use_yfinance: false
use_mt5: true
```

### 4. Error: "Modelo no encontrado"

**Solución:**

```bash
./start.sh
# Selecciona opción 2 para entrenar
```

### 5. Error: "Permission denied: ./start.sh"

**Solución:**

```bash
chmod +x start.sh
./start.sh
```

---

## 📋 VERIFICACIÓN DEL SISTEMA

### Verificar Python:

```bash
python3 --version
# Debe ser 3.10, 3.11 o 3.12
```

### Verificar dependencias instaladas:

```bash
cd dtfx_professional
source venv/bin/activate
pip list | grep -E "tensorflow|keras|yfinance|backtrader"
```

### Verificar modelo entrenado:

```bash
ls -lh dtfx_professional/models/
# Debe existir: dtfx_lstm_model.h5
```

---

## 🔄 REINSTALACIÓN COMPLETA

Si todo falla, reinstala desde cero:

```bash
cd dtfx_professional

# 1. Eliminar entorno virtual
rm -rf venv

# 2. Eliminar modelo (opcional)
rm -rf models/*.h5

# 3. Verificar Python
python3 --version

# 4. Si es 3.13, instalar 3.11:
sudo apt install python3.11 python3.11-venv

# 5. Crear venv con Python 3.11
python3.11 -m venv venv

# 6. Activar
source venv/bin/activate

# 7. Instalar setuptools primero
pip install --upgrade pip setuptools wheel

# 8. Instalar dependencias manualmente
pip install numpy pandas scipy
pip install tensorflow-cpu keras scikit-learn
pip install yfinance MetaTrader5 backtrader
pip install pyyaml loguru python-dotenv
pip install ta pandas-ta
pip install matplotlib plotly seaborn

# 9. Ejecutar script
./start.sh
```

---

## 💡 TIPS

### 1. Usar Python 3.11

Es la versión más estable para este proyecto.

### 2. Instalar tensorflow-cpu

Si tensorflow normal falla:

```bash
pip uninstall tensorflow
pip install tensorflow-cpu
```

### 3. Actualizar regularmente

```bash
source venv/bin/activate
pip install --upgrade pip
pip install --upgrade -r requirements.txt
```

### 4. Logs de errores

Revisa logs en `logs/` para más detalles de errores.

---

## 📞 AYUDA ADICIONAL

### Dentro del script:

```bash
./start.sh
# Selecciona opción 8 para ayuda
```

### Documentación:

- `README.md` - Guía completa
- `QUICK_START.md` - Inicio rápido
- `USO_SIMPLE.md` - Uso del script

---

## ✅ CHECKLIST DE VERIFICACIÓN

Antes de reportar un problema, verifica:

- [ ] Python 3.10, 3.11 o 3.12 instalado
- [ ] Entorno virtual creado correctamente
- [ ] Dependencias instaladas sin errores
- [ ] config/config.yaml configurado
- [ ] MT5 abierto (para trading)
- [ ] Modelo entrenado (para backtest/trading)

---

*Si el problema persiste después de seguir esta guía, revisa los logs en `logs/` para más detalles*
