"""
DTFX Professional Trading System
MetaTrader 5 Connector

Maneja:
- Conexión con MT5
- Descarga de datos históricos
- Ejecución de órdenes
- Gestión de posiciones
"""

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    print("⚠️  MetaTrader5 no disponible (solo Windows)")
    print("   Se usará yfinance para datos")

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
from loguru import logger


@dataclass
class Position:
    """Estructura de una posición"""
    ticket: int
    symbol: str
    type: str
    volume: float
    price_open: float
    sl: float
    tp: float
    profit: float
    time_open: datetime


class MT5Connector:
    """
    Conector profesional con MetaTrader 5
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.mt5_config = config['MT5']
        self.connected = False
        self.symbol = config['TRADING']['symbol']
        
    def connect(self) -> bool:
        """
        Conecta con MetaTrader 5
        
        Returns:
            True si conexión exitosa
        """
        # Verificar si MT5 está disponible
        if not MT5_AVAILABLE:
            logger.error("MetaTrader5 no está disponible en este sistema")
            logger.info("El trading en vivo requiere Windows con MT5 instalado")
            logger.info("Usa backtesting (opción 3) para probar el sistema")
            return False
        
        # Inicializar MT5
        if not mt5.initialize():
            logger.error(f"MT5 initialize() failed, error code = {mt5.last_error()}")
            return False
        
        # Login si se proporcionan credenciales
        if self.mt5_config['account'] > 0:
            authorized = mt5.login(
                login=self.mt5_config['account'],
                password=self.mt5_config['password'],
                server=self.mt5_config['server']
            )
            
            if not authorized:
                logger.error(f"MT5 login failed, error code = {mt5.last_error()}")
                mt5.shutdown()
                return False
        
        self.connected = True
        logger.info(f"Conectado a MT5: {mt5.account_info()}")
        
        # Verificar símbolo
        if not mt5.symbol_select(self.symbol, True):
            logger.error(f"Símbolo {self.symbol} no disponible")
            return False
        
        logger.info(f"Símbolo {self.symbol} seleccionado")
        return True
    
    def disconnect(self):
        """Desconecta de MT5"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
            logger.info("Desconectado de MT5")
    
    def get_historical_data(
        self,
        symbol: str,
        timeframe: str,
        start_date: datetime = None,
        end_date: datetime = None,
        bars: int = None
    ) -> pd.DataFrame:
        """
        Descarga datos históricos
        
        Args:
            symbol: Símbolo a descargar
            timeframe: Timeframe (1M, 5M, 15M, 1H, 4H, 1D)
            start_date: Fecha de inicio
            end_date: Fecha de fin (None = ahora)
            
        Returns:
            DataFrame con OHLCV
        """
        if not self.connected:
            logger.error("No conectado a MT5")
            return pd.DataFrame()
        
        # Convertir timeframe
        tf_map = {
            '1M': mt5.TIMEFRAME_M1,
            '5M': mt5.TIMEFRAME_M5,
            '15M': mt5.TIMEFRAME_M15,
            '1H': mt5.TIMEFRAME_H1,
            '4H': mt5.TIMEFRAME_H4,
            '1D': mt5.TIMEFRAME_D1
        }
        
        mt5_timeframe = tf_map.get(timeframe, mt5.TIMEFRAME_M15)
        
        # Si se especifica bars, usar copy_rates_from_pos (más rápido para datos recientes)
        if bars is not None:
            rates = mt5.copy_rates_from_pos(symbol, mt5_timeframe, 0, bars)
            
            if rates is None or len(rates) == 0:
                logger.error(f"No se pudieron descargar {bars} barras de {symbol}")
                logger.error(f"Error MT5: {mt5.last_error()}")
                return pd.DataFrame()
            
            # Convertir a DataFrame
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            
            logger.info(f"✅ Descargados {len(df)} registros de {symbol} {timeframe}")
            return df
        
        # Si se especifican fechas, usar copy_rates_range
        if end_date is None:
            end_date = datetime.now()
        
        if start_date is None:
            start_date = end_date - timedelta(days=365 * 3)
        
        # Intentar descargar datos con períodos progresivamente más cortos
        periods_to_try = [
            (start_date, "período completo"),
            (end_date - timedelta(days=365), "1 año"),
            (end_date - timedelta(days=90), "90 días"),
            (end_date - timedelta(days=30), "30 días")
        ]
        
        rates = None
        for try_start, period_name in periods_to_try:
            logger.info(f"Intentando descargar {period_name}: {try_start.date()} a {end_date.date()}")
            rates = mt5.copy_rates_range(symbol, mt5_timeframe, try_start, end_date)
            
            if rates is not None and len(rates) > 0:
                logger.info(f"✅ Descargados {len(rates)} registros ({period_name})")
                break
            else:
                error = mt5.last_error()
                logger.warning(f"Falló {period_name}: {error}")
        
        if rates is None or len(rates) == 0:
            logger.error(f"No se pudieron descargar datos para {symbol}")
            logger.error(f"Último error MT5: {mt5.last_error()}")
            logger.warning(f"💡 Sugerencia: El contrato {symbol} puede ser muy nuevo")
            logger.warning(f"💡 Intenta con un símbolo continuo (MNQ, MES) en lugar de {symbol}")
            return pd.DataFrame()
        
        # Convertir a DataFrame
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        
        logger.info(f"✅ Descargados {len(df)} registros de {symbol} {timeframe}")
        
        return df
    
    def get_multitimeframe_data(
        self,
        symbol: str,
        timeframes: List[str],
        start_date: datetime,
        end_date: datetime = None
    ) -> Dict[str, pd.DataFrame]:
        """
        Descarga datos de múltiples timeframes
        
        Args:
            symbol: Símbolo
            timeframes: Lista de timeframes
            start_date: Fecha de inicio
            end_date: Fecha de fin
            
        Returns:
            Dict con DataFrames por timeframe
        """
        data = {}
        
        for tf in timeframes:
            df = self.get_historical_data(symbol, tf, start_date, end_date)
            if not df.empty:
                data[tf] = df
        
        return data
    
    def place_order(
        self,
        symbol: str,
        order_type: str,
        volume: float,
        price: float = None,
        sl: float = None,
        tp: float = None,
        comment: str = ""
    ) -> Optional[int]:
        """
        Coloca una orden
        
        Args:
            symbol: Símbolo
            order_type: 'buy' o 'sell'
            volume: Volumen en lotes
            price: Precio (None = market)
            sl: Stop loss
            tp: Take profit
            comment: Comentario
            
        Returns:
            Ticket de la orden o None si falla
        """
        if not self.connected:
            logger.error("No conectado a MT5")
            return None
        
        # Obtener información del símbolo
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            logger.error(f"Símbolo {symbol} no encontrado")
            return None
        
        if not symbol_info.visible:
            if not mt5.symbol_select(symbol, True):
                logger.error(f"No se pudo seleccionar {symbol}")
                return None
        
        # Tipo de orden
        if order_type.lower() == 'buy':
            trade_type = mt5.ORDER_TYPE_BUY
            if price is None:
                price = mt5.symbol_info_tick(symbol).ask
        else:
            trade_type = mt5.ORDER_TYPE_SELL
            if price is None:
                price = mt5.symbol_info_tick(symbol).bid
        
        # Normalizar volumen
        volume = self._normalize_volume(symbol, volume)
        
        # Normalizar precios
        price = self._normalize_price(symbol, price)
        if sl:
            sl = self._normalize_price(symbol, sl)
        if tp:
            tp = self._normalize_price(symbol, tp)
        
        # Preparar request
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": trade_type,
            "price": price,
            "sl": sl if sl else 0.0,
            "tp": tp if tp else 0.0,
            "deviation": 50,
            "magic": 234000,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        # Enviar orden
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Error al enviar orden: {result.retcode}, {result.comment}")
            return None
        
        logger.info(f"Orden ejecutada: {order_type} {volume} {symbol} @ {price}")
        logger.info(f"Ticket: {result.order}, SL: {sl}, TP: {tp}")
        
        return result.order
    
    def modify_position(
        self,
        ticket: int,
        sl: float = None,
        tp: float = None
    ) -> bool:
        """
        Modifica una posición existente
        
        Args:
            ticket: Ticket de la posición
            sl: Nuevo stop loss
            tp: Nuevo take profit
            
        Returns:
            True si modificación exitosa
        """
        if not self.connected:
            return False
        
        position = mt5.positions_get(ticket=ticket)
        if not position:
            logger.error(f"Posición {ticket} no encontrada")
            return False
        
        position = position[0]
        symbol = position.symbol
        
        # Normalizar precios
        if sl:
            sl = self._normalize_price(symbol, sl)
        else:
            sl = position.sl
        
        if tp:
            tp = self._normalize_price(symbol, tp)
        else:
            tp = position.tp
        
        # Preparar request
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "symbol": symbol,
            "sl": sl,
            "tp": tp,
            "position": ticket
        }
        
        # Enviar modificación
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Error al modificar posición: {result.comment}")
            return False
        
        logger.info(f"Posición {ticket} modificada: SL={sl}, TP={tp}")
        return True
    
    def close_position(self, ticket: int) -> bool:
        """
        Cierra una posición
        
        Args:
            ticket: Ticket de la posición
            
        Returns:
            True si cierre exitoso
        """
        if not self.connected:
            return False
        
        position = mt5.positions_get(ticket=ticket)
        if not position:
            logger.error(f"Posición {ticket} no encontrada")
            return False
        
        position = position[0]
        
        # Tipo de orden opuesto
        if position.type == mt5.ORDER_TYPE_BUY:
            trade_type = mt5.ORDER_TYPE_SELL
            price = mt5.symbol_info_tick(position.symbol).bid
        else:
            trade_type = mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(position.symbol).ask
        
        # Preparar request
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": trade_type,
            "position": ticket,
            "price": price,
            "deviation": 50,
            "magic": 234000,
            "comment": "Close position",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        # Enviar cierre
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Error al cerrar posición: {result.comment}")
            return False
        
        logger.info(f"Posición {ticket} cerrada")
        return True
    
    def get_positions(self, symbol: str = None) -> List[Position]:
        """
        Obtiene posiciones abiertas
        
        Args:
            symbol: Filtrar por símbolo (None = todas)
            
        Returns:
            Lista de posiciones
        """
        if not self.connected:
            return []
        
        if symbol:
            positions = mt5.positions_get(symbol=symbol)
        else:
            positions = mt5.positions_get()
        
        if positions is None:
            return []
        
        result = []
        for pos in positions:
            result.append(Position(
                ticket=pos.ticket,
                symbol=pos.symbol,
                type='buy' if pos.type == mt5.ORDER_TYPE_BUY else 'sell',
                volume=pos.volume,
                price_open=pos.price_open,
                sl=pos.sl,
                tp=pos.tp,
                profit=pos.profit,
                time_open=datetime.fromtimestamp(pos.time)
            ))
        
        return result
    
    def get_account_info(self) -> Dict:
        """
        Obtiene información de la cuenta
        
        Returns:
            Dict con información de la cuenta
        """
        if not self.connected:
            return {}
        
        account = mt5.account_info()
        if account is None:
            return {}
        
        return {
            'balance': account.balance,
            'equity': account.equity,
            'profit': account.profit,
            'margin': account.margin,
            'margin_free': account.margin_free,
            'margin_level': account.margin_level
        }
    
    def _normalize_volume(self, symbol: str, volume: float) -> float:
        """Normaliza el volumen según las especificaciones del símbolo"""
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            return volume
        
        volume_min = symbol_info.volume_min
        volume_max = symbol_info.volume_max
        volume_step = symbol_info.volume_step
        
        volume = max(volume_min, min(volume_max, volume))
        volume = round(volume / volume_step) * volume_step
        
        return volume
    
    def _normalize_price(self, symbol: str, price: float) -> float:
        """Normaliza el precio según los dígitos del símbolo"""
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            return price
        
        return round(price, symbol_info.digits)
    
    def calculate_position_size(
        self,
        symbol: str,
        risk_percent: float,
        sl_pips: float
    ) -> float:
        """
        Calcula el tamaño de posición basado en el riesgo
        
        Args:
            symbol: Símbolo
            risk_percent: Porcentaje de riesgo
            sl_pips: Stop loss en pips
            
        Returns:
            Volumen en lotes
        """
        account = mt5.account_info()
        if account is None:
            return 0.0
        
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            return 0.0
        
        # Riesgo en dinero
        risk_amount = account.balance * (risk_percent / 100.0)
        
        # Valor del pip
        tick_value = symbol_info.trade_tick_value
        tick_size = symbol_info.trade_tick_size
        point = symbol_info.point
        
        # Calcular volumen
        sl_value = sl_pips * point * (tick_value / tick_size)
        volume = risk_amount / sl_value if sl_value > 0 else 0.0
        
        # Normalizar
        volume = self._normalize_volume(symbol, volume)
        
        logger.info(f"Tamaño calculado: {volume} lotes (Riesgo: ${risk_amount:.2f})")
        
        return volume
