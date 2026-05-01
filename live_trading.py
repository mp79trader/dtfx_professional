"""
DTFX Professional Trading System
Live Trading - Trading en Vivo con MT5

Ejecuta el sistema en tiempo real conectado a MT5
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

import yaml
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import argparse
from loguru import logger

from strategies.market_structure import MarketStructure, FibonacciLevels
from models.neural_network import DTFXNeuralNetwork
from utils.mt5_connector import MT5Connector
from utils.data_downloader import DataDownloader


class LiveTrader:
    """
    Sistema de trading en vivo
    """
    
    def __init__(self, config: dict, mode: str = 'demo'):
        self.config = config
        self.mode = mode
        
        # Componentes
        self.mt5 = MT5Connector(config)
        self.downloader = DataDownloader(config)
        self.market_structure = MarketStructure(config)
        self.nn = DTFXNeuralNetwork(config)
        
        # Estado
        self.symbol = config['TRADING']['symbol']
        self.trades_today = 0
        self.daily_pnl = 0
        self.last_reset_date = None
        self.position_ticket = None
        self.entry_price = 0
        self.be_applied = False
        
        # Parámetros
        self.risk_percent = config['TRADING']['risk']['percent_per_trade']
        self.max_trades_day = config['TRADING']['risk']['max_trades_per_day']
        self.max_daily_loss = config['TRADING']['risk']['max_daily_loss']
        self.sl_pips = config['TRADING']['position']['stop_loss_pips']
        self.tp_pips = config['TRADING']['position']['take_profit_pips']
        self.be_pips = config['TRADING']['position']['breakeven_pips']
        
        logger.info(f"LiveTrader inicializado en modo {mode.upper()}")
    
    def start(self):
        """Inicia el sistema de trading"""
        
        logger.info("="*60)
        logger.info("DTFX PROFESSIONAL - LIVE TRADING")
        logger.info(f"Modo: {self.mode.upper()}")
        logger.info("="*60)
        
        # Conectar a MT5
        logger.info("Conectando a MetaTrader 5...")
        if not self.mt5.connect():
            logger.warning("No se pudo conectar a MT5")
            logger.info("⚠️  Activando modo PAPER TRADING (Simulación)")
            self.mode = 'paper'
            
            # Inicializar simulación
            self.paper_balance = 10000.0
            self.paper_equity = 10000.0
            self.paper_positions = []
        
        # Cargar modelo
        logger.info("Cargando modelo de IA...")
        try:
            self.nn.load_model()
            logger.info("✅ Modelo cargado correctamente")
        except Exception as e:
            logger.error(f"Error cargando modelo: {e}")
            logger.error("Ejecuta 'python train.py' primero")
            return
        
        # Información de cuenta
        if self.mode == 'paper':
            logger.info(f"Cuenta (Simulada): ${self.paper_balance:.2f}")
        else:
            account_info = self.mt5.get_account_info()
            logger.info(f"Cuenta: {account_info.get('balance', 0):.2f}")
            logger.info(f"Equity: {account_info.get('equity', 0):.2f}")
            
            # Verificar balance mínimo
            min_balance = self.config['TRADING']['risk']['min_account_balance']
            if account_info.get('balance', 0) < min_balance:
                logger.error(f"Balance insuficiente. Mínimo: ${min_balance}")
                return
        
        logger.info(f"Símbolo: {self.symbol}")
        logger.info(f"Riesgo por trade: {self.risk_percent}%")
        logger.info(f"Max trades/día: {self.max_trades_day}")
        logger.info("="*60)
        
        # Loop principal
        logger.info("Iniciando análisis en tiempo real...")
        logger.info("Presiona Ctrl+C para detener")
        
        try:
            while True:
                self.trading_loop()
                time.sleep(60)  # Esperar 1 minuto
                
        except KeyboardInterrupt:
            logger.info("\nDeteniendo sistema...")
            self.cleanup()
    
    def trading_loop(self):
        """Loop principal de trading"""
        
        # Reset diario
        self.check_daily_reset()
        
        # Verificar condiciones de trading
        if not self.check_trading_conditions():
            return
        
        # Actualizar datos
        df = self.get_latest_data()
        if df.empty:
            logger.warning("No se pudieron obtener datos")
            return
        
        # Si hay posición, gestionar
        if self.has_position():
            self.manage_position(df)
            return
        
        # Buscar señal de entrada
        self.check_entry_signal(df)
    
    def check_daily_reset(self):
        """Reset diario de contadores"""
        current_date = datetime.now().date()
        
        if current_date != self.last_reset_date:
            logger.info("═══ RESET DIARIO ═══")
            logger.info(f"PnL día anterior: ${self.daily_pnl:.2f}")
            
            self.trades_today = 0
            self.daily_pnl = 0
            self.last_reset_date = current_date
            
            logger.info(f"Nueva fecha: {current_date}")
    
    def check_trading_conditions(self):
        """Verifica si se puede operar"""
        
        # Máximo de trades alcanzado
        if self.trades_today >= self.max_trades_day:
            return False
        
        # Pérdida diaria máxima
        if self.mode != 'paper':
            account_info = self.mt5.get_account_info()
            balance = account_info.get('balance', 0)
        else:
            balance = self.paper_balance
            
        max_loss = balance * (self.max_daily_loss / 100.0)
        
        if self.daily_pnl <= -max_loss:
            logger.warning(f"Límite de pérdida diaria alcanzado: ${self.daily_pnl:.2f}")
            return False
        
        return True
    
    def get_latest_data(self) -> pd.DataFrame:
        """Obtiene datos más recientes"""
        
        # Si estamos en modo paper, usar yfinance/sintéticos
        if self.mode == 'paper':
            df = self.downloader.get_latest_data(
                self.symbol,
                self.config['TRADING']['timeframes']['structure'],
                bars=200,
                source='yfinance'
            )
            return df
        
        # Si MT5 está conectado, usarlo primero (datos en tiempo real)
        if self.mt5.connected:
            df = self.mt5.get_historical_data(
                self.symbol,
                self.config['TRADING']['timeframes']['structure'],
                bars=200
            )
            
            if not df.empty:
                return df
            else:
                logger.warning("MT5 no pudo obtener datos, intentando yfinance...")
        
        # Fallback a yfinance
        if self.config['TRADING'].get('use_yfinance', True):
            df = self.downloader.get_latest_data(
                self.symbol,
                self.config['TRADING']['timeframes']['structure'],
                bars=200,
                source='yfinance'
            )
            
            if not df.empty:
                return df
        
        return pd.DataFrame()
    
    def check_entry_signal(self, df: pd.DataFrame):
        """Busca señales de entrada"""
        
        current_time = datetime.now()
        logger.info(f"[{current_time.strftime('%H:%M:%S')}] Analizando mercado...")
        
        # Detectar estructura
        swing_highs, swing_lows = self.market_structure.detect_swings(df)
        logger.info(f"Swings: {len(swing_highs)} highs, {len(swing_lows)} lows")
        
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            logger.info("Insuficientes swings detectados")
            return
        
        # Detectar zonas
        supply_zones, demand_zones = self.market_structure.detect_supply_demand_zones(df)
        logger.info(f"Zonas: {len(supply_zones)} supply, {len(demand_zones)} demand")
        
        # Obtener precio actual
        current_price = df.iloc[-1]['close']
        
        # Obtener min_score de config
        min_score = self.config.get('SMC_SCORING', {}).get('min_zone_score', 60.0)
        
        # Verificar zonas activas
        active_zones = self.market_structure.get_active_zones(
            current_price,
            tolerance=self.config['STRUCTURE']['supply_demand']['touch_tolerance']
        )
        
        # Señal LONG (zona demand)
        for zone in active_zones['demand']:
            logger.info(f">>> ZONA DEMAND DETECTADA")
            logger.info(f"Precio: {current_price:.2f}")
            logger.info(f"Zona: {zone.bottom:.2f} - {zone.top:.2f}")
            
            # Calcular Fibonacci
            if swing_lows and swing_highs:
                fib = self.market_structure.calculate_fibonacci(
                    swing_highs[-1],
                    swing_lows[-1]
                )
                
                logger.info(f"Fibonacci 50%: {fib.level_50:.2f}")
                
                # Verificar si está en nivel de entrada
                if abs(current_price - fib.level_50) <= 5:
                    # Validar con SMC (reemplaza IA)
                    logger.info("Validando con sistema SMC...")
                    is_valid, score, reason = self.market_structure.validate_zone_for_entry(
                        zone, 
                        df, 
                        min_score=min_score
                    )
                    logger.info(f"Score: {score:.1f}/100 | Razón: {reason}")
                    
                    if is_valid:
                        logger.info("✅ SEÑAL VALIDADA POR SMC")
                        self.wait_for_candle_open()
                        self.enter_long(current_price, fib)
                        return
                    else:
                        logger.info(f"❌ Señal rechazada: {reason}")
        
        # Señal SHORT (zona supply)
        for zone in active_zones['supply']:
            logger.info(f">>> ZONA SUPPLY DETECTADA")
            logger.info(f"Precio: {current_price:.2f}")
            logger.info(f"Zona: {zone.bottom:.2f} - {zone.top:.2f}")
            
            # Calcular Fibonacci
            if swing_lows and swing_highs:
                fib = self.market_structure.calculate_fibonacci(
                    swing_highs[-1],
                    swing_lows[-1]
                )
                
                logger.info(f"Fibonacci 50%: {fib.level_50:.2f}")
                
                # Verificar si está en nivel de entrada
                if abs(current_price - fib.level_50) <= 5:
                    # Validar con SMC (reemplaza IA)
                    logger.info("Validando con sistema SMC...")
                    is_valid, score, reason = self.market_structure.validate_zone_for_entry(
                        zone, 
                        df, 
                        min_score=min_score
                    )
                    logger.info(f"Score: {score:.1f}/100 | Razón: {reason}")
                    
                    if is_valid:
                        logger.info("✅ SEÑAL VALIDADA POR SMC")
                        self.wait_for_candle_open()
                        self.enter_short(current_price, fib)
                        return
                    else:
                        logger.info(f"❌ Señal rechazada: {reason}")
        
        if not active_zones['demand'] and not active_zones['supply']:
            logger.info("Sin zonas activas cerca del precio")
    
    def wait_for_candle_open(self):
        """Espera la apertura de la siguiente vela de 15M"""
        logger.info("Esperando apertura de vela 15M...")
        
        now = datetime.now()
        minutes = now.minute
        
        # Calcular minutos hasta próxima vela de 15M
        next_15m = ((minutes // 15) + 1) * 15
        if next_15m >= 60:
            next_15m = 0
        
        wait_minutes = next_15m - minutes if next_15m > minutes else 60 - minutes
        
        logger.info(f"Esperando {wait_minutes} minutos...")
        time.sleep(wait_minutes * 60)

    def enter_long(self, current_price: float, fib: FibonacciLevels):
        """Entrada en LONG"""
        
        logger.info(">>> EJECUTANDO ENTRADA LONG")
        
        point = 0.25
        sl = current_price - (self.sl_pips * point)
        tp = current_price + (self.tp_pips * point)
        
        # Calcular tamaño
        if self.mode == 'paper':
            risk_amount = self.paper_balance * (self.risk_percent / 100.0)
            sl_value = self.sl_pips * point * 20  # Aprox $20 por punto en NQ
            lots = max(1, int(risk_amount / sl_value)) if sl_value > 0 else 1
        else:
            lots = self.mt5.calculate_position_size(self.symbol, self.risk_percent, self.sl_pips)
        
        if self.mode == 'paper':
            # Simular orden
            ticket = int(time.time())
            self.paper_positions.append({
                'ticket': ticket,
                'type': 'buy',
                'price': current_price,
                'sl': sl,
                'tp': tp,
                'lots': lots,
                'time': datetime.now()
            })
            logger.info("✅ ORDEN SIMULADA EJECUTADA")
        else:
            ticket = self.mt5.place_order(
                symbol=self.symbol,
                order_type='buy',
                volume=lots,
                sl=sl,
                tp=tp,
                comment="DTFX_LONG"
            )
        
        if ticket:
            self.position_ticket = ticket
            self.entry_price = current_price
            self.be_applied = False
            self.trades_today += 1
            
            logger.info("═══ TRADE EJECUTADO ═══")
            logger.info(f"Tipo: LONG")
            logger.info(f"Precio: {current_price:.2f}")
            logger.info(f"SL: {sl:.2f} ({self.sl_pips} pips)")
            logger.info(f"TP: {tp:.2f} ({self.tp_pips} pips)")
            logger.info(f"Lotes: {lots}")

    def enter_short(self, current_price: float, fib: FibonacciLevels):
        """Entrada en SHORT"""
        
        logger.info(">>> EJECUTANDO ENTRADA SHORT")
        
        point = 0.25
        sl = current_price + (self.sl_pips * point)
        tp = current_price - (self.tp_pips * point)
        
        if self.mode == 'paper':
            risk_amount = self.paper_balance * (self.risk_percent / 100.0)
            sl_value = self.sl_pips * point * 20
            lots = max(1, int(risk_amount / sl_value)) if sl_value > 0 else 1
        else:
            lots = self.mt5.calculate_position_size(self.symbol, self.risk_percent, self.sl_pips)
        
        if self.mode == 'paper':
            ticket = int(time.time())
            self.paper_positions.append({
                'ticket': ticket,
                'type': 'sell',
                'price': current_price,
                'sl': sl,
                'tp': tp,
                'lots': lots,
                'time': datetime.now()
            })
            logger.info("✅ ORDEN SIMULADA EJECUTADA")
        else:
            ticket = self.mt5.place_order(
                symbol=self.symbol,
                order_type='sell',
                volume=lots,
                sl=sl,
                tp=tp,
                comment="DTFX_SHORT"
            )
        
        if ticket:
            self.position_ticket = ticket
            self.entry_price = current_price
            self.be_applied = False
            self.trades_today += 1
            
            logger.info("═══ TRADE EJECUTADO ═══")
            logger.info(f"Tipo: SHORT")
            logger.info(f"Precio: {current_price:.2f}")
            logger.info(f"SL: {sl:.2f} ({self.sl_pips} pips)")
            logger.info(f"TP: {tp:.2f} ({self.tp_pips} pips)")
            logger.info(f"Lotes: {lots}")

    def has_position(self) -> bool:
        """Verifica si hay posición abierta"""
        if self.mode == 'paper':
            return len(self.paper_positions) > 0
        
        positions = self.mt5.get_positions(self.symbol)
        return len(positions) > 0

    def manage_position(self, df: pd.DataFrame):
        """Gestiona posición abierta"""
        current_price = df.iloc[-1]['close']
        
        if self.mode == 'paper':
            # Gestión simulada
            for pos in list(self.paper_positions):
                profit = 0
                if pos['type'] == 'buy':
                    profit = (current_price - pos['price']) * 20 * pos['lots'] # Aprox $20/pt
                    
                    # Check TP/SL
                    if current_price >= pos['tp']:
                        logger.info(f"✅ TAKE PROFIT ALCANZADO: ${profit:.2f}")
                        self.paper_balance += profit
                        self.paper_positions.remove(pos)
                    elif current_price <= pos['sl']:
                        logger.info(f"❌ STOP LOSS ALCANZADO: ${profit:.2f}")
                        self.paper_balance += profit
                        self.paper_positions.remove(pos)
                        
                else: # Sell
                    profit = (pos['price'] - current_price) * 20 * pos['lots']
                    
                    if current_price <= pos['tp']:
                        logger.info(f"✅ TAKE PROFIT ALCANZADO: ${profit:.2f}")
                        self.paper_balance += profit
                        self.paper_positions.remove(pos)
                    elif current_price >= pos['sl']:
                        logger.info(f"❌ STOP LOSS ALCANZADO: ${profit:.2f}")
                        self.paper_balance += profit
                        self.paper_positions.remove(pos)
                
                if pos in self.paper_positions:
                    logger.info(f"Posición SIMULADA: {pos['type'].upper()}, PnL: ${profit:.2f}")
            return

        # Gestión real MT5
        positions = self.mt5.get_positions(self.symbol)
        if not positions:
            return
        
        position = positions[0]
        
        # Calcular profit
        if position.type == 'buy':
            profit_pips = (current_price - position.price_open) / 0.25
        else:
            profit_pips = (position.price_open - current_price) / 0.25
        
        logger.info(f"Posición abierta: {position.type.upper()}, Profit: {profit_pips:.1f} pips")
        
        # Breakeven
        if not self.be_applied and profit_pips >= self.be_pips:
            new_sl = position.price_open + (0.25 if position.type == 'buy' else -0.25)
            
            if self.mt5.modify_position(position.ticket, sl=new_sl):
                self.be_applied = True
                logger.info(f"✅ BREAKEVEN APLICADO: {new_sl:.2f}")
        
        self.daily_pnl = position.profit

    def cleanup(self):
        """Limpieza al cerrar"""
        if self.mode == 'paper':
            logger.info("Cerrando sesión de Paper Trading...")
            logger.info(f"Balance Final: ${self.paper_balance:.2f}")
            return

        logger.info("Cerrando posiciones abiertas...")
        positions = self.mt5.get_positions(self.symbol)
        for pos in positions:
            self.mt5.close_position(pos.ticket)
        
        self.mt5.disconnect()


def load_config():
    """Carga configuración"""
    with open('config/config.yaml', 'r') as f:
        return yaml.safe_load(f)


def main():
    """Función principal"""
    
    # Argumentos
    parser = argparse.ArgumentParser(description='DTFX Live Trading')
    parser.add_argument(
        '--mode',
        type=str,
        choices=['demo', 'live'],
        default='demo',
        help='Modo de trading (demo o live)'
    )
    
    args = parser.parse_args()
    
    # Configurar logging
    logger.add(
        f"logs/live_trading_{args.mode}_{{time}}.log",
        rotation="1 day",
        retention="30 days",
        level="INFO"
    )
    
    # Advertencia para modo live
    if args.mode == 'live':
        logger.warning("⚠️  MODO REAL ACTIVADO ⚠️")
        logger.warning("Asegúrate de haber probado en demo primero")
        
        response = input("¿Continuar con modo REAL? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("Operación cancelada")
            return
    
    # Cargar configuración
    config = load_config()
    
    # Iniciar trader
    trader = LiveTrader(config, mode=args.mode)
    trader.start()


if __name__ == "__main__":
    main()
