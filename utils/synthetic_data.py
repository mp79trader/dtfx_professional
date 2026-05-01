"""
Generador de datos sintéticos para entrenamiento
Crea datos realistas cuando yfinance no está disponible
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class SyntheticDataGenerator:
    """Generador de datos sintéticos profesional"""
    
    def __init__(self):
        pass
        
    def generate_data(self, symbol: str, days: int = 5, interval: str = '15m') -> pd.DataFrame:
        """
        Genera datos sintéticos realistas
        
        Args:
            symbol: Símbolo
            days: Días de historia
            interval: Intervalo (1m, 5m, 15m, 1h, 1d)
            
        Returns:
            DataFrame OHLCV
        """
        print(f"Generando {days} días de datos sintéticos ({interval}) para {symbol}...")
        
        # Configuración base
        if symbol in ['MNQ', 'NQ', '^NDX']:
            base_price = 18000
            volatility = 50  # Volatilidad por barra
        elif symbol in ['MES', 'ES', '^GSPC']:
            base_price = 5000
            volatility = 15
        else:
            base_price = 10000
            volatility = 30
            
        # Determinar frecuencia
        freq_map = {
            '1m': '1min',
            '5m': '5min',
            '15m': '15min',
            '1h': '1h',
            '1d': 'D'
        }
        freq = freq_map.get(interval.lower(), '15min')
        
        # Generar rango de fechas
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Solo días laborales (aprox)
        dates = pd.date_range(start=start_date, end=end_date, freq=freq)
        # Filtrar fines de semana
        dates = dates[dates.dayofweek < 5]
        
        n = len(dates)
        if n == 0:
            return pd.DataFrame()
            
        # Generar precios usando Random Walk con tendencia
        np.random.seed(42)
        
        # Componentes del precio
        trend = np.linspace(0, base_price * 0.05, n)  # Tendencia leve
        
        # Ciclos diarios (seno)
        day_cycle = 10 * np.sin(np.linspace(0, days * 2 * np.pi, n))
        
        # Ruido aleatorio (Random Walk)
        returns = np.random.normal(0, volatility/base_price, n)
        price_path = base_price * np.exp(np.cumsum(returns))
        
        close_prices = price_path + trend + day_cycle
        
        # Generar OHLC
        data = []
        for i, date in enumerate(dates):
            close = close_prices[i]
            
            # Open
            if i == 0:
                open_p = close
            else:
                # Open cerca del close anterior con gap pequeño
                open_p = close_prices[i-1] + np.random.normal(0, volatility * 0.1)
            
            # High/Low basados en volatilidad de la barra
            bar_vol = abs(np.random.normal(volatility, volatility * 0.3))
            
            high = max(open_p, close) + bar_vol * 0.6
            low = min(open_p, close) - bar_vol * 0.4
            
            # Volumen
            volume = int(abs(np.random.normal(5000, 2000)))
            
            data.append({
                'time': date,
                'open': open_p,
                'high': high,
                'low': low,
                'close': close,
                'tick_volume': volume
            })
            
        df = pd.DataFrame(data)
        
        print(f"✅ Generados {len(df)} registros sintéticos")
        print(f"   Rango: {df['low'].min():.2f} - {df['high'].max():.2f}")
        
        return df

# Mantener función antigua por compatibilidad
def generate_synthetic_data(symbol: str, days: int = 1260) -> pd.DataFrame:
    gen = SyntheticDataGenerator()
    return gen.generate_data(symbol, days, interval='1d')


if __name__ == "__main__":
    # Test
    df = generate_synthetic_data('MNQ', 1260)
    print(df.head())
    print(df.tail())
