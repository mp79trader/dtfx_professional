"""
DTFX Professional Trading System
Data Downloader - yfinance + MT5

Descarga datos de:
- yfinance (datos históricos de futuros NQ/ES)
- MT5 (datos en tiempo real)
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from loguru import logger

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False


class DataDownloader:
    """
    Descargador de datos profesional para micro futuros
    """
    
    # Mapeo de símbolos para yfinance
    SYMBOL_MAP = {
        'NQ': 'NQ=F',      # Nasdaq 100 Futures
        'ES': 'ES=F',      # S&P 500 Futures
        'MNQ': 'MNQ=F',    # Micro E-mini Nasdaq-100
        'MES': 'MES=F',    # Micro E-mini S&P 500
        'YM': 'YM=F',      # Dow Futures
        'RTY': 'RTY=F'     # Russell 2000 Futures
    }
    
    def __init__(self, config: dict):
        self.config = config
        self.symbol = config['TRADING']['symbol']
    
    def _get_base_symbol(self, symbol: str) -> str:
        """
        Extrae el símbolo base de un contrato con fecha
        Ejemplo: MNQZ25 -> MNQ, MESZ25 -> MES
        """
        import re
        # Buscar patrón: letras seguidas de letra (mes) y números (año)
        # Ejemplos: MNQZ25, MESH25, MESZ25
        match = re.match(r'^([A-Z]+)[A-Z]\d+$', symbol)
        if match:
            return match.group(1)
        return symbol
        
    def download_yfinance_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime = None,
        interval: str = '15m'
    ) -> pd.DataFrame:
        """
        Descarga datos de yfinance
        
        Args:
            symbol: Símbolo (NQ, ES, MNQ, MES, MNQZ25, MESZ25, etc.)
            start_date: Fecha de inicio
            end_date: Fecha de fin (None = ahora)
            interval: Intervalo (1m, 5m, 15m, 1h, 1d)
            
        Returns:
            DataFrame con OHLCV
        """
        # Extraer símbolo base si tiene sufijo de fecha
        base_symbol = self._get_base_symbol(symbol)
        
        # Obtener ticker de yfinance
        yf_symbol = self.SYMBOL_MAP.get(base_symbol, base_symbol)
        
        if end_date is None:
            end_date = datetime.now()
        
        # yfinance tiene limitaciones para datos intraday
        # Máximo 60 días para intervalos < 1h
        if interval in ['1m', '5m', '15m', '30m']:
            max_days = 60
            days_requested = (end_date - start_date).days
            
            if days_requested > max_days:
                logger.warning(f"yfinance limita {interval} a {max_days} días")
                logger.info(f"Ajustando período de {days_requested} a {max_days} días")
                start_date = end_date - timedelta(days=max_days)
        
        logger.info(f"Descargando {yf_symbol} desde yfinance...")
        logger.info(f"Período: {start_date.date()} a {end_date.date()}")
        logger.info(f"Intervalo: {interval}")
        
        try:
            # Descargar datos
            ticker = yf.Ticker(yf_symbol)
            df = ticker.history(
                start=start_date,
                end=end_date,
                interval=interval,
                auto_adjust=True
            )
            
            if df.empty:
                logger.warning(f"No se encontraron datos para {yf_symbol}")
                return pd.DataFrame()
            
            # Renombrar columnas a formato estándar
            df = df.rename(columns={
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'tick_volume'
            })
            
            # Resetear índice para tener columna 'time'
            df = df.reset_index()
            df = df.rename(columns={'Date': 'time', 'Datetime': 'time'})
            
            # Asegurar que time es datetime
            df['time'] = pd.to_datetime(df['time'])
            
            # Seleccionar solo columnas necesarias
            df = df[['time', 'open', 'high', 'low', 'close', 'tick_volume']]
            
            # Eliminar NaN
            df = df.dropna()
            
            logger.info(f"✅ Descargados {len(df)} registros de yfinance")
            
            return df
            
        except Exception as e:
            logger.error(f"Error descargando de yfinance: {e}")
            return pd.DataFrame()
    
    def download_mt5_data(
        self,
        symbol: str,
        timeframe: str,
        start_date: datetime,
        end_date: datetime = None
    ) -> pd.DataFrame:
        """
        Descarga datos de MT5
        
        Args:
            symbol: Símbolo en MT5
            timeframe: Timeframe (1M, 5M, 15M, 1H, 4H, 1D)
            start_date: Fecha de inicio
            end_date: Fecha de fin
            
        Returns:
            DataFrame con OHLCV
        """
        # Mapeo de timeframes
        tf_map = {
            '1M': mt5.TIMEFRAME_M1,
            '5M': mt5.TIMEFRAME_M5,
            '15M': mt5.TIMEFRAME_M15,
            '1H': mt5.TIMEFRAME_H1,
            '4H': mt5.TIMEFRAME_H4,
            '1D': mt5.TIMEFRAME_D1
        }
        
        mt5_timeframe = tf_map.get(timeframe, mt5.TIMEFRAME_M15)
        
        if end_date is None:
            end_date = datetime.now()
        
        logger.info(f"Descargando {symbol} desde MT5...")
        
        try:
            # Descargar datos
            rates = mt5.copy_rates_range(symbol, mt5_timeframe, start_date, end_date)
            
            if rates is None or len(rates) == 0:
                logger.warning(f"No se encontraron datos en MT5 para {symbol}")
                return pd.DataFrame()
            
            # Convertir a DataFrame
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            
            logger.info(f"✅ Descargados {len(df)} registros de MT5")
            
            return df
            
        except Exception as e:
            logger.error(f"Error descargando de MT5: {e}")
            return pd.DataFrame()
    
    def get_latest_data(
        self,
        symbol: str,
        timeframe: str,
        bars: int = 1000,
        source: str = 'auto'
    ) -> pd.DataFrame:
        """
        Obtiene datos más recientes
        
        Args:
            symbol: Símbolo
            timeframe: Timeframe
            bars: Número de barras
            source: 'yfinance', 'mt5', o 'auto'
            
        Returns:
            DataFrame con datos
        """
        end_date = datetime.now()
        
        # Calcular fecha de inicio según timeframe
        if timeframe == '1M':
            start_date = end_date - timedelta(minutes=bars)
        elif timeframe == '5M':
            start_date = end_date - timedelta(minutes=bars * 5)
        elif timeframe == '15M':
            start_date = end_date - timedelta(minutes=bars * 15)
        elif timeframe == '1H':
            start_date = end_date - timedelta(hours=bars)
        elif timeframe == '4H':
            start_date = end_date - timedelta(hours=bars * 4)
        else:  # 1D
            start_date = end_date - timedelta(days=bars)
        
        # Intentar yfinance primero si es auto o yfinance
        if source in ['auto', 'yfinance']:
            # Mapear timeframe a intervalo yfinance
            interval_map = {
                '1M': '1m',
                '5M': '5m',
                '15M': '15m',
                '1H': '1h',
                '4H': '1h',  # yfinance no tiene 4H, usar 1H
                '1D': '1d'
            }
            
            interval = interval_map.get(timeframe, '15m')
            
            df = self.download_yfinance_data(symbol, start_date, end_date, interval)
            
            if not df.empty:
                return df
            
            logger.warning("yfinance falló, intentando MT5...")
        
        # Intentar MT5 si yfinance falló o source es mt5
        if source in ['auto', 'mt5']:
            if MT5_AVAILABLE:
                # Verificar conexión MT5
                if not mt5.initialize():
                    logger.error("MT5 no inicializado")
                else:
                    df = self.download_mt5_data(symbol, timeframe, start_date, end_date)
                    if not df.empty:
                        return df
            else:
                logger.warning("MT5 no está disponible en este sistema")
        
        # Si todo falla, generar datos sintéticos (Modo Simulación)
        logger.warning("⚠️  Generando datos sintéticos en tiempo real (Modo Simulación)")
        from utils.synthetic_data import SyntheticDataGenerator
        
        generator = SyntheticDataGenerator()
        # Generar suficientes datos para análisis
        df = generator.generate_data(
            symbol=symbol,
            days=5,  # 5 días de historia para indicadores
            interval=timeframe
        )
        
        # Ajustar última vela al tiempo actual para simulación real
        if not df.empty:
            current_time = datetime.now()
            # Ajustar índice de tiempo para que termine ahora
            time_diff = current_time - df.iloc[-1]['time']
            df['time'] = df['time'] + time_diff
            
            logger.info(f"✅ Generados {len(df)} registros sintéticos")
            return df
            
        return pd.DataFrame()
    
    def get_multitimeframe_data(
        self,
        symbol: str,
        timeframes: List[str],
        bars: int = 1000,
        source: str = 'auto'
    ) -> Dict[str, pd.DataFrame]:
        """
        Descarga datos de múltiples timeframes
        
        Args:
            symbol: Símbolo
            timeframes: Lista de timeframes
            bars: Número de barras
            source: Fuente de datos
            
        Returns:
            Dict con DataFrames por timeframe
        """
        data = {}
        
        for tf in timeframes:
            logger.info(f"Descargando {symbol} {tf}...")
            df = self.get_latest_data(symbol, tf, bars, source)
            
            if not df.empty:
                data[tf] = df
                logger.info(f"✅ {tf}: {len(df)} barras")
            else:
                logger.warning(f"❌ {tf}: Sin datos")
        
        return data
    
    def update_data(
        self,
        existing_df: pd.DataFrame,
        symbol: str,
        timeframe: str,
        source: str = 'auto'
    ) -> pd.DataFrame:
        """
        Actualiza DataFrame existente con datos nuevos
        
        Args:
            existing_df: DataFrame existente
            symbol: Símbolo
            timeframe: Timeframe
            source: Fuente de datos
            
        Returns:
            DataFrame actualizado
        """
        if existing_df.empty:
            return self.get_latest_data(symbol, timeframe, 1000, source)
        
        # Obtener última fecha
        last_time = existing_df['time'].max()
        
        # Descargar datos desde última fecha
        new_df = self.get_latest_data(symbol, timeframe, 100, source)
        
        if new_df.empty:
            return existing_df
        
        # Filtrar solo datos nuevos
        new_df = new_df[new_df['time'] > last_time]
        
        if new_df.empty:
            logger.info("No hay datos nuevos")
            return existing_df
        
        # Combinar
        updated_df = pd.concat([existing_df, new_df], ignore_index=True)
        updated_df = updated_df.drop_duplicates(subset=['time'], keep='last')
        updated_df = updated_df.sort_values('time').reset_index(drop=True)
        
        logger.info(f"✅ Agregadas {len(new_df)} barras nuevas")
        
        return updated_df
    
    def save_data(self, df: pd.DataFrame, filename: str):
        """Guarda datos en CSV"""
        filepath = f"data/historical/{filename}"
        df.to_csv(filepath, index=False)
        logger.info(f"Datos guardados en {filepath}")
    
    def load_data(self, filename: str) -> pd.DataFrame:
        """Carga datos desde CSV"""
        filepath = f"data/historical/{filename}"
        try:
            df = pd.read_csv(filepath)
            df['time'] = pd.to_datetime(df['time'])
            logger.info(f"Datos cargados desde {filepath}: {len(df)} registros")
            return df
        except FileNotFoundError:
            logger.warning(f"Archivo {filepath} no encontrado")
            return pd.DataFrame()


def download_training_data(symbol: str = 'MNQ', years: int = 3) -> Dict[str, pd.DataFrame]:
    """
    Descarga datos para entrenamiento
    
    Args:
        symbol: Símbolo (MNQ o MES)
        years: Años de datos históricos
        
    Returns:
        Dict con datos multitemporal
    """
    config = {
        'TRADING': {
            'symbol': symbol,
            'timeframes': {
                'structure': '15M',
                'execution': '1M',
                'higher': ['1D', '4H', '1H']
            }
        }
    }
    
    downloader = DataDownloader(config)
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365 * years)
    
    logger.info(f"Descargando {years} años de datos para {symbol}")
    
    # Descargar timeframes principales
    timeframes = ['15M', '1H', '4H', '1D']
    data = downloader.get_multitimeframe_data(
        symbol,
        timeframes,
        bars=10000,  # Suficiente para 3 años
        source='yfinance'
    )
    
    # Guardar datos
    for tf, df in data.items():
        filename = f"{symbol}_{tf}_{years}y.csv"
        downloader.save_data(df, filename)
    
    return data


if __name__ == "__main__":
    # Test de descarga
    logger.add("logs/data_download.log")
    
    print("Descargando datos de prueba...")
    data = download_training_data('MNQ', years=3)
    
    for tf, df in data.items():
        print(f"\n{tf}:")
        print(f"  Registros: {len(df)}")
        print(f"  Desde: {df['time'].min()}")
        print(f"  Hasta: {df['time'].max()}")
        print(f"  Primeras filas:")
        print(df.head())
