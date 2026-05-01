"""
DTFX Professional Trading System
Backtest Engine - Backtesting con Backtrader

Ejecuta backtesting completo del sistema DTFX
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

import yaml
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import backtrader as bt
from loguru import logger

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False

from strategies.market_structure import MarketStructure
from models.neural_network import DTFXNeuralNetwork
from utils.data_downloader import DataDownloader


class DTFXStrategy(bt.Strategy):
    """
    Estrategia DTFX para Backtrader
    """
    
    params = (
        ('config', None),
        ('market_structure', None),
        ('neural_network', None),
        ('risk_percent', 0.20),
        ('sl_pips', 30),
        ('tp_pips', 60),
        ('be_pips', 20),
        ('max_trades_day', 2),
    )
    
    def __init__(self):
        self.config = self.params.config
        self.market_structure = self.params.market_structure
        self.nn = self.params.neural_network
        
        self.trades_today = 0
        self.last_trade_date = None
        
        self.order = None
        self.entry_price = 0
        self.be_applied = False
        
        # Indicadores
        self.ema21 = bt.indicators.EMA(self.data.close, period=21)
        
        logger.info("Estrategia DTFX inicializada")
    
    def next(self):
        """Lógica principal en cada barra"""
        
        # Reset diario
        current_date = self.data.datetime.date()
        if current_date != self.last_trade_date:
            self.trades_today = 0
            self.last_trade_date = current_date
        
        # Si ya hay orden pendiente, no hacer nada
        if self.order:
            return
        
        # Si ya hay posición, gestionar
        if self.position:
            self.manage_position()
            return
        
        # Si alcanzamos máximo de trades, no entrar
        if self.trades_today >= self.params.max_trades_day:
            return
        
        # Buscar señal de entrada
        self.check_entry_signal()
    
    def check_entry_signal(self):
        """Busca señales de entrada"""
        
        # Necesitamos suficientes datos
        if len(self) < 100:
            return
        
        # Convertir datos a DataFrame
        df = self.get_dataframe(100)
        
        # Detectar estructura
        swing_highs, swing_lows = self.market_structure.detect_swings(df)
        
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return
        
        # Detectar zonas
        supply_zones, demand_zones = self.market_structure.detect_supply_demand_zones(df)
        
        current_price = self.data.close[0]
        
        # Verificar si estamos en zona de demand (señal LONG)
        for zone in demand_zones:
            if not zone.broken and zone.bottom <= current_price <= zone.top:
                # Validar con sistema SMC (reemplaza NN)
                is_valid, score, reason = self.market_structure.validate_zone_for_entry(
                    zone, 
                    df, 
                    min_score=self.params.config.get('SMC_SCORING', {}).get('min_zone_score', 60.0)
                )
                
                if is_valid:
                    print(f"✅ Zona DEMAND válida - Score: {score:.1f}/100")
                    self.enter_long(zone)
                    return
                else:
                    print(f"❌ Zona rechazada: {reason}")
        
        # Verificar si estamos en zona de supply (señal SHORT)
        for zone in supply_zones:
            if not zone.broken and zone.bottom <= current_price <= zone.top:
                # Validar con sistema SMC (reemplaza NN)
                is_valid, score, reason = self.market_structure.validate_zone_for_entry(
                    zone, 
                    df, 
                    min_score=self.params.config.get('SMC_SCORING', {}).get('min_zone_score', 60.0)
                )
                
                if is_valid:
                    print(f"✅ Zona SUPPLY válida - Score: {score:.1f}/100")
                    self.enter_short(zone)
                    return
                else:
                    print(f"❌ Zona rechazada: {reason}")
    
    def enter_long(self, zone):
        """Entrada en LONG"""
        current_price = self.data.close[0]
        
        # Calcular SL y TP
        sl = current_price - (self.params.sl_pips * 0.25)  # Ajustar para futuros
        tp = current_price + (self.params.tp_pips * 0.25)
        
        # Calcular tamaño de posición
        size = self.calculate_position_size(abs(current_price - sl))
        
        # Colocar orden
        self.order = self.buy(size=size, exectype=bt.Order.Market)
        self.entry_price = current_price
        self.be_applied = False
        
        logger.info(f"LONG: Precio={current_price:.2f}, SL={sl:.2f}, TP={tp:.2f}, Size={size}")
    
    def enter_short(self, zone):
        """Entrada en SHORT"""
        current_price = self.data.close[0]
        
        # Calcular SL y TP
        sl = current_price + (self.params.sl_pips * 0.25)
        tp = current_price - (self.params.tp_pips * 0.25)
        
        # Calcular tamaño de posición
        size = self.calculate_position_size(abs(current_price - sl))
        
        # Colocar orden
        self.order = self.sell(size=size, exectype=bt.Order.Market)
        self.entry_price = current_price
        self.be_applied = False
        
        logger.info(f"SHORT: Precio={current_price:.2f}, SL={sl:.2f}, TP={tp:.2f}, Size={size}")
    
    def manage_position(self):
        """Gestiona posición abierta"""
        current_price = self.data.close[0]
        
        # Breakeven
        if not self.be_applied:
            profit = abs(current_price - self.entry_price)
            be_distance = self.params.be_pips * 0.25
            
            if profit >= be_distance:
                self.be_applied = True
                logger.info(f"Breakeven aplicado en {current_price:.2f}")
        
        # Trailing stop con EMA21
        if self.position.size > 0:  # LONG
            if current_price < self.ema21[0]:
                self.close()
                logger.info(f"Trailing stop (EMA21) - Cerrado en {current_price:.2f}")
        else:  # SHORT
            if current_price > self.ema21[0]:
                self.close()
                logger.info(f"Trailing stop (EMA21) - Cerrado en {current_price:.2f}")
    
    def calculate_position_size(self, sl_distance):
        """Calcula tamaño de posición basado en riesgo"""
        account_value = self.broker.getvalue()
        risk_amount = account_value * (self.params.risk_percent / 100.0)
        
        # Para futuros, ajustar según el valor del punto
        point_value = 0.25  # Micro futuros NQ/ES
        
        if sl_distance > 0:
            size = risk_amount / (sl_distance * point_value)
            size = max(1, int(size))  # Mínimo 1 contrato
        else:
            size = 1
        
        return size
    
    def get_dataframe(self, bars):
        """Convierte datos de Backtrader a DataFrame"""
        data = {
            'time': [],
            'open': [],
            'high': [],
            'low': [],
            'close': [],
            'tick_volume': []
        }
        
        for i in range(-bars, 0):
            data['time'].append(self.data.datetime.datetime(i))
            data['open'].append(self.data.open[i])
            data['high'].append(self.data.high[i])
            data['low'].append(self.data.low[i])
            data['close'].append(self.data.close[i])
            data['tick_volume'].append(self.data.volume[i])
        
        return pd.DataFrame(data)
    
    def notify_order(self, order):
        """Notificación de órdenes"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        
        if order.status in [order.Completed]:
            if order.isbuy():
                logger.info(f"COMPRA EJECUTADA: Precio={order.executed.price:.2f}")
            else:
                logger.info(f"VENTA EJECUTADA: Precio={order.executed.price:.2f}")
            
            self.trades_today += 1
        
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            logger.warning("Orden cancelada/rechazada")
        
        self.order = None
    
    def notify_trade(self, trade):
        """Notificación de trades cerrados"""
        if trade.isclosed:
            logger.info(f"TRADE CERRADO: PnL={trade.pnl:.2f}, PnL Neto={trade.pnlcomm:.2f}")


def load_config():
    """Carga configuración"""
    with open('config/config.yaml', 'r') as f:
        return yaml.safe_load(f)


def run_backtest():
    """Ejecuta backtesting"""
    
    logger.add("logs/backtest_{time}.log")
    
    logger.info("="*60)
    logger.info("DTFX PROFESSIONAL - BACKTESTING")
    logger.info("="*60)
    
    # Cargar configuración
    config = load_config()
    
    # Parámetros
    symbol = config['TRADING']['symbol']
    initial_capital = config['BACKTESTING']['initial_capital']
    
    # Descargar datos
    logger.info("Descargando datos históricos...")
    downloader = DataDownloader(config)
    
    # Calcular período de backtesting
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365 * 2)  # 2 años
    
    # Variable para rastrear fuente de datos
    df = pd.DataFrame()
    data_source = "desconocida"
    
    # 1. INTENTAR MT5 PRIMERO (datos reales)
    if MT5_AVAILABLE:
        from utils.mt5_connector import MT5Connector
        logger.info("🔍 Intentando conectar con MT5 para datos reales...")
        
        mt5_conn = MT5Connector(config)
        
        if mt5_conn.connect():
            logger.info("✅ MT5 conectado, descargando datos reales...")
            df = mt5_conn.get_historical_data(
                symbol=symbol,
                timeframe='15M',
                start_date=start_date,
                end_date=end_date
            )
            
            if not df.empty:
                data_source = "MT5 (datos reales)"
                logger.info(f"✅ Datos obtenidos de MT5: {len(df)} registros")
            else:
                logger.warning("⚠️ MT5 conectado pero sin datos para el símbolo")
            
            mt5_conn.disconnect()
        else:
            logger.warning("⚠️ No se pudo conectar con MT5")
    else:
        logger.info("ℹ️ MT5 no disponible en este sistema")
    
    # 2. SI MT5 FALLÓ, INTENTAR YFINANCE
    if df.empty:
        logger.info("🔍 Intentando yfinance como alternativa...")
        df = downloader.download_yfinance_data(symbol, start_date, end_date, '15m')
        
        if not df.empty:
            data_source = "yfinance (datos históricos)"
            logger.info(f"✅ Datos obtenidos de yfinance: {len(df)} registros")
        else:
            logger.warning("⚠️ yfinance no pudo obtener datos")
    
    # 3. ÚLTIMO RECURSO: DATOS SINTÉTICOS
    if df.empty:
        logger.warning("⚠️ Ni MT5 ni yfinance disponibles, generando datos sintéticos...")
        from utils.synthetic_data import generate_synthetic_data
        df = generate_synthetic_data(symbol, days=730)  # 2 años
        data_source = "sintéticos (simulación)"
        logger.warning(f"⚠️ Usando datos sintéticos: {len(df)} registros")
    
    if df.empty:
        logger.error("❌ No se pudieron obtener datos de ninguna fuente")
        return
    
    logger.info(f"📊 Datos listos: {len(df)} registros de {data_source}")
    
    # Cargar modelo
    logger.info("Cargando modelo de IA...")
    nn = DTFXNeuralNetwork(config)
    nn.load_model()
    
    # Inicializar market structure
    market_structure = MarketStructure(config)
    
    # Crear cerebro de Backtrader
    cerebro = bt.Cerebro()
    
    # Agregar datos
    data = bt.feeds.PandasData(
        dataname=df.set_index('time'),
        datetime=None,
        open='open',
        high='high',
        low='low',
        close='close',
        volume='tick_volume',
        openinterest=-1
    )
    
    cerebro.adddata(data)
    
    # Agregar estrategia
    cerebro.addstrategy(
        DTFXStrategy,
        config=config,
        market_structure=market_structure,
        neural_network=nn,
        risk_percent=config['TRADING']['risk']['percent_per_trade'],
        sl_pips=config['TRADING']['position']['stop_loss_pips'],
        tp_pips=config['TRADING']['position']['take_profit_pips'],
        be_pips=config['TRADING']['position']['breakeven_pips'],
        max_trades_day=config['TRADING']['risk']['max_trades_per_day']
    )
    
    # Configurar broker
    cerebro.broker.setcash(initial_capital)
    cerebro.broker.setcommission(commission=config['BACKTESTING']['commission'])
    
    # Agregar analizadores
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    
    # Ejecutar
    logger.info(f"Capital inicial: ${initial_capital:.2f}")
    logger.info("Ejecutando backtesting...")
    
    results = cerebro.run()
    strat = results[0]
    
    # Resultados
    final_value = cerebro.broker.getvalue()
    total_return = ((final_value - initial_capital) / initial_capital * 100)
    
    logger.info("="*60)
    logger.info("RESULTADOS DEL BACKTESTING")
    logger.info("="*60)
    
    logger.info(f"Capital Inicial: ${initial_capital:.2f}")
    logger.info(f"Capital Final: ${final_value:.2f}")
    logger.info(f"Retorno Total: {total_return:.2f}%")
    
    # Sharpe Ratio
    sharpe = strat.analyzers.sharpe.get_analysis()
    sharpe_ratio = sharpe.get('sharperatio', None)
    if sharpe_ratio is not None:
        logger.info(f"Sharpe Ratio: {sharpe_ratio:.2f}")
    else:
        logger.info("Sharpe Ratio: N/A (sin trades suficientes)")
        sharpe_ratio = 0
    
    # Drawdown
    drawdown = strat.analyzers.drawdown.get_analysis()
    max_dd = drawdown.get('max', {}).get('drawdown', 0)
    logger.info(f"Max Drawdown: {max_dd:.2f}%")
    
    # Trades
    trades = strat.analyzers.trades.get_analysis()
    total_trades = trades.get('total', {}).get('total', 0)
    won_trades = trades.get('won', {}).get('total', 0)
    lost_trades = trades.get('lost', {}).get('total', 0)
    
    logger.info(f"Trades Totales: {total_trades}")
    logger.info(f"Trades Ganadores: {won_trades}")
    logger.info(f"Trades Perdedores: {lost_trades}")
    
    win_rate = 0
    if total_trades > 0:
        win_rate = (won_trades / total_trades) * 100
        logger.info(f"Win Rate: {win_rate:.2f}%")
    
    profit_factor = 0
    avg_win = 0
    avg_loss = 0
    if won_trades > 0 and lost_trades > 0:
        avg_win = trades.get('won', {}).get('pnl', {}).get('average', 0)
        avg_loss = abs(trades.get('lost', {}).get('pnl', {}).get('average', 0))
        
        logger.info(f"Ganancia Promedio: ${avg_win:.2f}")
        logger.info(f"Pérdida Promedio: ${avg_loss:.2f}")
        
        if avg_loss > 0:
            profit_factor = (won_trades * avg_win) / (lost_trades * avg_loss)
            logger.info(f"Profit Factor: {profit_factor:.2f}")
    
    logger.info("="*60)
    
    # Reporte detallado
    print("\n" + "="*70)
    print("📊 REPORTE DE BACKTESTING - DTFX PROFESSIONAL")
    print("="*70)
    
    # Para expertos
    print("\n🔬 ANÁLISIS TÉCNICO (Para Expertos):")
    print("-" * 70)
    print(f"  • Período: {len(df)} registros de {data_source}")
    print(f"  • Capital inicial: ${initial_capital:.2f}")
    print(f"  • Capital final: ${final_value:.2f}")
    print(f"  • Retorno total: {total_return:.2f}%")
    sharpe_str = f"{sharpe_ratio:.2f}" if sharpe_ratio else "N/A"
    print(f"  • Sharpe Ratio: {sharpe_str}")
    print(f"  • Max Drawdown: {max_dd:.2f}%")
    print(f"  • Total trades: {total_trades}")
    print(f"  • Win Rate: {win_rate:.2f}%")
    pf_str = f"{profit_factor:.2f}" if profit_factor else "N/A"
    print(f"  • Profit Factor: {pf_str}")
    
    # Interpretación para principiantes
    print("\n📖 INTERPRETACIÓN (Para Principiantes):")
    print("-" * 70)
    
    if total_trades == 0:
        print("\n  ⚠️  NO SE EJECUTARON TRADES")
        print("      El sistema no encontró señales válidas durante el período")
        print("\n  Posibles causas:")
        print("      • Datos sintéticos no tienen patrones reales")
        print("      • Modelo requiere más entrenamiento")
        print("      • Parámetros de detección muy estrictos")
        print("\n  Recomendaciones:")
        print("      • Usar datos reales de MT5 en Windows")
        print("      • Ajustar parámetros en config.yaml")
        print("      • Re-entrenar con más datos")
    else:
        # Evaluar rendimiento
        if total_return > 20:
            perf_status = "✅ EXCELENTE"
            perf_msg = f"Ganaste ${final_value - initial_capital:.2f} ({total_return:.1f}%)"
        elif total_return > 10:
            perf_status = "✅ BUENO"
            perf_msg = f"Ganaste ${final_value - initial_capital:.2f} ({total_return:.1f}%)"
        elif total_return > 0:
            perf_status = "⚠️  POSITIVO"
            perf_msg = f"Ganaste ${final_value - initial_capital:.2f} ({total_return:.1f}%)"
        elif total_return > -10:
            perf_status = "⚠️  PÉRDIDA MENOR"
            perf_msg = f"Perdiste ${abs(final_value - initial_capital):.2f} ({abs(total_return):.1f}%)"
        else:
            perf_status = "❌ PÉRDIDA SIGNIFICATIVA"
            perf_msg = f"Perdiste ${abs(final_value - initial_capital):.2f} ({abs(total_return):.1f}%)"
        
        print(f"\n  1️⃣  RENDIMIENTO: {perf_status}")
        print(f"      {perf_msg}")
        
        if win_rate > 60:
            wr_status = "✅ EXCELENTE"
            wr_msg = "Ganas más de 6 de cada 10 trades"
        elif win_rate > 50:
            wr_status = "✅ BUENO"
            wr_msg = "Ganas más de la mitad de los trades"
        elif win_rate > 40:
            wr_status = "⚠️  ACEPTABLE"
            wr_msg = "Win rate bajo, pero puede ser rentable con buen R:R"
        else:
            wr_status = "❌ BAJO"
            wr_msg = "Pierdes más trades de los que ganas"
        
        print(f"\n  2️⃣  TASA DE ACIERTO: {wr_status}")
        print(f"      {wr_msg}")
        print(f"      Valor: {win_rate:.1f}% ({won_trades} ganados de {total_trades})")
        
        if sharpe_ratio and sharpe_ratio > 2:
            sharpe_status = "✅ EXCELENTE"
            sharpe_msg = "Retorno muy bueno vs riesgo tomado"
        elif sharpe_ratio and sharpe_ratio > 1.5:
            sharpe_status = "✅ BUENO"
            sharpe_msg = "Buen balance entre retorno y riesgo"
        elif sharpe_ratio and sharpe_ratio > 1:
            sharpe_status = "⚠️  ACEPTABLE"
            sharpe_msg = "Retorno aceptable para el riesgo"
        else:
            sharpe_status = "❌ BAJO"
            sharpe_msg = "Mucho riesgo para el retorno obtenido"
        
        print(f"\n  3️⃣  CALIDAD DEL RETORNO (Sharpe): {sharpe_status}")
        print(f"      {sharpe_msg}")
        print(f"      Valor: {sharpe_ratio:.2f if sharpe_ratio else 'N/A'}")
    
    # Recomendaciones
    print("\n💡 RECOMENDACIONES:")
    print("-" * 70)
    
    if total_trades == 0:
        print("  ❌ NO LISTO para trading:")
        print("     • Sistema no genera señales")
        print("     • Necesita datos reales de MT5")
        print("     • Revisar configuración de detección")
    elif total_return < 0:
        print("  ❌ NO LISTO para trading:")
        print("     • Resultados negativos")
        print("     • Re-entrenar con datos reales")
        print("     • Ajustar parámetros de riesgo")
    elif total_return < 10 or (sharpe_ratio and sharpe_ratio < 1.5):
        print("  ⚠️  PRECAUCIÓN:")
        print("     • Resultados marginales")
        print("     • Probar con datos reales primero")
        print("     • Optimizar parámetros")
        print("     • Validar en demo antes de real")
    else:
        print("  ✅ Resultados prometedores:")
        print("     • Listo para prueba en demo")
        print("     • Usar datos reales para confirmar")
        print("     • Monitorear en demo 1+ mes")
        print("     • Validar métricas antes de real")
    
    print("\n" + "="*70)
    print("ℹ️  FUENTE DE DATOS:")
    print(f"   {data_source}")
    if data_source.startswith("sintéticos"):
        print("   ⚠️ Para resultados reales, asegúrate de tener MT5 conectado")
        print("   ⚠️ Estos resultados son solo para pruebas y simulación")
    elif data_source.startswith("yfinance"):
        print("   ℹ️ Datos históricos de mercado (limitados a 60 días para 15m)")
        print("   💡 Para datos más extensos, usa MT5 en Windows")
    else:  # MT5
        print("   ✅ Datos reales del broker - resultados confiables")
    print("="*70 + "\n")
    
    # Graficar (opcional)
    try:
        cerebro.plot(style='candlestick')
    except:
        logger.warning("No se pudo generar gráfico")


if __name__ == "__main__":
    run_backtest()
