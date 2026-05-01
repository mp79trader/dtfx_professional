"""
DTFX Professional Trading System
Training Script - Entrena la Red Neuronal

Este script:
1. Descarga datos históricos de MT5
2. Detecta estructura de mercado y zonas
3. Crea labels de entrenamiento
4. Entrena la red neuronal LSTM
5. Evalúa el modelo
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

import yaml
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from loguru import logger

from utils.mt5_connector import MT5Connector
from strategies.market_structure import MarketStructure
from models.neural_network import DTFXNeuralNetwork, create_training_labels


def load_config():
    """Carga configuración"""
    with open('config/config.yaml', 'r') as f:
        return yaml.safe_load(f)


def main():
    """Función principal de entrenamiento"""
    
    # Configurar logging
    logger.add(
        "logs/training_{time}.log",
        rotation="1 day",
        retention="30 days",
        level="INFO"
    )
    
    logger.info("="*60)
    logger.info("DTFX PROFESSIONAL - ENTRENAMIENTO DE RED NEURONAL")
    logger.info("="*60)
    
    # Cargar configuración
    config = load_config()
    logger.info("Configuración cargada")
    
    # Parámetros
    symbol = config['TRADING']['symbol']
    timeframe = config['TRADING']['timeframes']['structure']
    use_yfinance = config['TRADING'].get('use_yfinance', True)
    
    # Rango de fechas para entrenamiento
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365 * 3)  # 3 años de datos
    
    logger.info(f"Descargando datos de {symbol} {timeframe}")
    logger.info(f"Desde: {start_date.strftime('%Y-%m-%d')}")
    logger.info(f"Hasta: {end_date.strftime('%Y-%m-%d')}")
    
    # Descargar datos
    from utils.data_downloader import DataDownloader
    from utils.mt5_connector import MT5_AVAILABLE
    
    downloader = DataDownloader(config)
    df = pd.DataFrame()
    
    # PRIORIDAD 1: MT5 (datos reales intradía)
    if MT5_AVAILABLE:
        logger.info("🔌 Intentando MT5 (datos reales)...")
        mt5 = MT5Connector(config)
        
        if mt5.connect():
            logger.info("✅ Conectado a MT5")
            try:
                df = mt5.get_historical_data(symbol, timeframe, start_date, end_date)
                if not df.empty:
                    logger.info(f"✅ Descargados {len(df)} registros de MT5")
                    logger.info("📊 Usando DATOS REALES de MT5")
                mt5.disconnect()
            except Exception as e:
                logger.error(f"Error descargando de MT5: {e}")
                mt5.disconnect()
    
    # PRIORIDAD 2: yfinance (históricos, solo si MT5 falló)
    if df.empty and use_yfinance:
        logger.warning("MT5 no disponible, intentando yfinance...")
        
        # yfinance no tiene datos intraday históricos de futuros
        # Usar datos diarios en su lugar
        interval_map = {'15M': '1d', '1H': '1d', '4H': '1d', '1D': '1d'}
        interval = interval_map.get(timeframe, '1d')
        
        logger.warning("⚠️  yfinance no tiene datos intraday de futuros")
        logger.info(f"Usando datos diarios (1d) para entrenamiento")
        
        # Para datos diarios, podemos usar más historia
        start_date = end_date - timedelta(days=365 * 5)  # 5 años
        
        df = downloader.download_yfinance_data(symbol, start_date, end_date, interval)
        
        if not df.empty:
            logger.info(f"✅ Descargados {len(df)} registros de yfinance")
            logger.warning("⚠️  Usando datos DIARIOS (menos precisión)")
    
    # PRIORIDAD 3: Datos sintéticos (ÚLTIMO RECURSO)
    if df.empty:
        logger.error("❌ Todas las fuentes de datos fallaron")
        logger.warning("🔄 Generando datos sintéticos (SOLO PARA PRUEBAS)...")
        from utils.synthetic_data import generate_synthetic_data
        df = generate_synthetic_data(symbol, days=1260)  # ~5 años
        logger.warning("⚠️  ADVERTENCIA: Usando datos SINTÉTICOS")
        logger.warning("⚠️  El modelo NO será confiable para trading real")
    
    if df.empty:
        logger.error("No se pudieron descargar datos")
        return
    
    logger.info(f"Datos descargados: {len(df)} registros")
    
    # Detectar estructura de mercado
    logger.info("Detectando estructura de mercado...")
    market_structure = MarketStructure(config)
    
    # Detectar swings
    swing_highs, swing_lows = market_structure.detect_swings(df)
    logger.info(f"Swings detectados: {len(swing_highs)} highs, {len(swing_lows)} lows")
    
    # Detectar zonas Supply/Demand
    supply_zones, demand_zones = market_structure.detect_supply_demand_zones(df)
    logger.info(f"Zonas detectadas: {len(supply_zones)} supply, {len(demand_zones)} demand")
    
    # Crear labels de entrenamiento
    logger.info("Creando labels de entrenamiento...")
    
    all_zones = supply_zones + demand_zones
    labels = create_training_labels(df, all_zones, future_bars=10)
    
    positive_labels = np.sum(labels == 1)
    negative_labels = np.sum(labels == 0)
    
    logger.info(f"Labels creados: {positive_labels} positivos, {negative_labels} negativos")
    logger.info(f"Ratio positivos/negativos: {positive_labels/len(labels)*100:.2f}%")
    
    # Verificar que hay suficientes datos
    if positive_labels < 100:
        logger.warning("Pocos ejemplos positivos. Considera ajustar parámetros de detección.")
    
    # Inicializar red neuronal
    logger.info("Inicializando red neuronal...")
    nn = DTFXNeuralNetwork(config)
    
    # Entrenar
    logger.info("Iniciando entrenamiento...")
    logger.info(f"Épocas: {config['NEURAL_NETWORK']['training']['epochs']}")
    logger.info(f"Batch size: {config['NEURAL_NETWORK']['training']['batch_size']}")
    
    history = nn.train(df, labels, validation_split=0.2)
    
    # Evaluar
    logger.info("\nEvaluando modelo...")
    
    # Split para evaluación
    split_idx = int(len(df) * 0.8)
    df_test = df.iloc[split_idx:]
    labels_test = labels[split_idx:]
    
    metrics = nn.evaluate(df_test, labels_test)
    
    logger.info("\nMétricas finales:")
    logger.info(f"Loss: {metrics['loss']:.4f}")
    logger.info(f"Accuracy: {metrics['accuracy']:.4f}")
    logger.info(f"AUC: {metrics['auc']:.4f}")
    
    # Guardar resultados
    logger.info("\nModelo guardado en: models/dtfx_lstm_model.h5")
    logger.info("Scaler guardado en: models/scaler.pkl")
    
    # Desconectar
    
    logger.info("="*60)
    logger.info("ENTRENAMIENTO COMPLETADO")
    logger.info("="*60)
    
    # Reporte detallado
    print("\n" + "="*70)
    print("📊 REPORTE DE ENTRENAMIENTO - DTFX PROFESSIONAL")
    print("="*70)
    
    # Para expertos
    print("\n🔬 ANÁLISIS TÉCNICO (Para Expertos):")
    print("-" * 70)
    print(f"  • Dataset: {len(df)} registros ({df['time'].min().date()} a {df['time'].max().date()})")
    print(f"  • Swings detectados: {len(swing_highs)} highs, {len(swing_lows)} lows")
    print(f"  • Zonas S/D: {len(supply_zones)} supply, {len(demand_zones)} demand")
    print(f"  • Labels: {positive_labels} positivos ({positive_labels/len(labels)*100:.2f}%), {negative_labels} negativos")
    print(f"  • Arquitectura: LSTM(128→64) + Dense(32→16) = 124,737 parámetros")
    print(f"  • Métricas finales:")
    print(f"    - Loss: {metrics['loss']:.4f}")
    print(f"    - Accuracy: {metrics['accuracy']:.4f} ({metrics['accuracy']*100:.2f}%)")
    print(f"    - AUC-ROC: {metrics['auc']:.4f}")
    
    # Interpretación para principiantes
    print("\n📖 INTERPRETACIÓN (Para Principiantes):")
    print("-" * 70)
    
    # Evaluar calidad del modelo
    if metrics['accuracy'] > 0.85:
        acc_status = "✅ EXCELENTE"
        acc_msg = "El modelo predice correctamente más del 85% de las veces"
    elif metrics['accuracy'] > 0.75:
        acc_status = "✅ BUENO"
        acc_msg = "El modelo tiene buena precisión, predice bien en la mayoría de casos"
    elif metrics['accuracy'] > 0.65:
        acc_status = "⚠️  ACEPTABLE"
        acc_msg = "El modelo funciona pero podría mejorar con más datos"
    else:
        acc_status = "❌ NECESITA MEJORA"
        acc_msg = "El modelo necesita más entrenamiento o mejores datos"
    
    if metrics['auc'] > 0.80:
        auc_status = "✅ EXCELENTE"
        auc_msg = "El modelo distingue muy bien entre señales buenas y malas"
    elif metrics['auc'] > 0.70:
        auc_status = "✅ BUENO"
        auc_msg = "El modelo puede diferenciar señales con buena confiabilidad"
    elif metrics['auc'] > 0.60:
        auc_status = "⚠️  ACEPTABLE"
        auc_msg = "El modelo tiene capacidad de discriminación básica"
    else:
        auc_status = "❌ NECESITA MEJORA"
        auc_msg = "El modelo tiene dificultad para diferenciar señales"
    
    print(f"\n  1️⃣  PRECISIÓN GENERAL: {acc_status}")
    print(f"      {acc_msg}")
    print(f"      Valor: {metrics['accuracy']*100:.1f}%")
    
    print(f"\n  2️⃣  CAPACIDAD DE DISCRIMINACIÓN: {auc_status}")
    print(f"      {auc_msg}")
    print(f"      Valor AUC: {metrics['auc']:.2f} (0.5=azar, 1.0=perfecto)")
    
    print(f"\n  3️⃣  DATOS DE ENTRENAMIENTO:")
    if positive_labels < 100:
        print(f"      ⚠️  ADVERTENCIA: Solo {positive_labels} ejemplos positivos")
        print(f"      Recomendación: Usar datos reales de MT5 para mejorar")
    else:
        print(f"      ✅ Suficientes ejemplos para entrenamiento ({positive_labels} positivos)")
    
    # Recomendaciones
    print("\n💡 RECOMENDACIONES:")
    print("-" * 70)
    
    if metrics['accuracy'] < 0.75 or metrics['auc'] < 0.70:
        print("  ⚠️  El modelo necesita mejoras:")
        print("     • Usar datos reales de MT5 en lugar de sintéticos")
        print("     • Ajustar parámetros de detección de zonas en config.yaml")
        print("     • Aumentar período de entrenamiento (más años de datos)")
        print("\n  ❌ NO RECOMENDADO para trading en vivo todavía")
    elif metrics['accuracy'] < 0.85 or metrics['auc'] < 0.80:
        print("  ✅ El modelo es funcional pero puede mejorar:")
        print("     • Probar en backtesting primero")
        print("     • Considerar usar datos reales de MT5")
        print("     • Validar en demo antes de real")
        print("\n  ⚠️  Proceder con PRECAUCIÓN en demo")
    else:
        print("  ✅ El modelo tiene buen rendimiento:")
        print("     • Listo para backtesting")
        print("     • Puede probarse en demo")
        print("     • Monitorear resultados antes de real")
        print("\n  ✅ LISTO para siguiente fase (backtesting)")
    
    print("\n" + "="*70)
    print("📁 Archivos guardados:")
    print("   • Modelo: models/dtfx_lstm_model.h5")
    print("   • Scaler: models/scaler.pkl")
    print("   • Logs: logs/training_*.log")
    print("="*70 + "\n")
    
    # Mostrar gráfico de entrenamiento
    try:
        import matplotlib.pyplot as plt
        
        plt.figure(figsize=(12, 4))
        
        plt.subplot(1, 2, 1)
        plt.plot(history.history['loss'], label='Train Loss')
        plt.plot(history.history['val_loss'], label='Val Loss')
        plt.title('Model Loss')
        plt.xlabel('Epoch')
        plt.ylabel('Loss')
        plt.legend()
        plt.grid(True)
        
        plt.subplot(1, 2, 2)
        plt.plot(history.history['accuracy'], label='Train Accuracy')
        plt.plot(history.history['val_accuracy'], label='Val Accuracy')
        plt.title('Model Accuracy')
        plt.xlabel('Epoch')
        plt.ylabel('Accuracy')
        plt.legend()
        plt.grid(True)
        
        plt.tight_layout()
        plt.savefig('logs/training_history.png')
        logger.info("Gráfico guardado en: logs/training_history.png")
        
    except Exception as e:
        logger.warning(f"No se pudo generar gráfico: {e}")


if __name__ == "__main__":
    main()
