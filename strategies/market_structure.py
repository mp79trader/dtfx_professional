"""
DTFX Professional Trading System
Market Structure Detection Module

Detects:
- Swing Highs/Lows
- BOS (Break of Structure)
- CHoCH (Change of Character)
- Supply/Demand Zones
- Fibonacci Levels
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class StructureType(Enum):
    """Tipos de estructura de mercado"""
    BOS_BULLISH = "BOS_Bullish"
    BOS_BEARISH = "BOS_Bearish"
    CHOCH_BULLISH = "CHoCH_Bullish"
    CHOCH_BEARISH = "CHoCH_Bearish"
    SWING_HIGH = "Swing_High"
    SWING_LOW = "Swing_Low"


class ZoneType(Enum):
    """Tipos de zonas"""
    SUPPLY = "Supply"
    DEMAND = "Demand"
    FLIP = "Flip"


@dataclass
class Swing:
    """Estructura de un swing"""
    index: int
    price: float
    time: pd.Timestamp
    type: str  # 'high' or 'low'
    strength: float
    broken: bool = False


@dataclass
class SupplyDemandZone:
    """Zona de Supply/Demand"""
    type: ZoneType
    top: float
    bottom: float
    origin_index: int
    origin_time: pd.Timestamp
    strength: float
    touched: int = 0
    broken: bool = False
    caused_bos: bool = False


@dataclass
class FibonacciLevels:
    """Niveles de Fibonacci"""
    high: float
    low: float
    level_30: float
    level_50: float
    level_70: float
    extension_127: float
    extension_162: float
    extension_200: float


class MarketStructure:
    """
    Detector de estructura de mercado profesional
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.lookback = config['STRUCTURE']['swing_detection']['lookback_period']
        self.min_swing_size = config['STRUCTURE']['swing_detection']['min_swing_size']
        self.min_break_pips = config['STRUCTURE']['bos_choch']['min_break_pips']
        
        self.swings_high: List[Swing] = []
        self.swings_low: List[Swing] = []
        self.supply_zones: List[SupplyDemandZone] = []
        self.demand_zones: List[SupplyDemandZone] = []
        
    def detect_swings(self, df: pd.DataFrame) -> Tuple[List[Swing], List[Swing]]:
        """
        Detecta swing highs y swing lows
        
        Args:
            df: DataFrame con OHLCV
            
        Returns:
            Tuple de (swing_highs, swing_lows)
        """
        swing_highs = []
        swing_lows = []
        
        for i in range(self.lookback, len(df) - self.lookback):
            # Swing High
            if self._is_swing_high(df, i):
                strength = self._calculate_swing_strength(df, i, 'high')
                swing = Swing(
                    index=i,
                    price=df.iloc[i]['high'],
                    time=df.iloc[i]['time'],
                    type='high',
                    strength=strength
                )
                swing_highs.append(swing)
            
            # Swing Low
            if self._is_swing_low(df, i):
                strength = self._calculate_swing_strength(df, i, 'low')
                swing = Swing(
                    index=i,
                    price=df.iloc[i]['low'],
                    time=df.iloc[i]['time'],
                    type='low',
                    strength=strength
                )
                swing_lows.append(swing)
        
        self.swings_high = swing_highs
        self.swings_low = swing_lows
        
        return swing_highs, swing_lows
    
    def _is_swing_high(self, df: pd.DataFrame, i: int) -> bool:
        """Verifica si es un swing high"""
        current_high = df.iloc[i]['high']
        
        # Verificar velas anteriores
        left_highs = df.iloc[i-self.lookback:i]['high'].values
        if not all(current_high > h for h in left_highs):
            return False
        
        # Verificar velas posteriores
        right_highs = df.iloc[i+1:i+self.lookback+1]['high'].values
        if not all(current_high > h for h in right_highs):
            return False
        
        return True
    
    def _is_swing_low(self, df: pd.DataFrame, i: int) -> bool:
        """Verifica si es un swing low"""
        current_low = df.iloc[i]['low']
        
        # Verificar velas anteriores
        left_lows = df.iloc[i-self.lookback:i]['low'].values
        if not all(current_low < l for l in left_lows):
            return False
        
        # Verificar velas posteriores
        right_lows = df.iloc[i+1:i+self.lookback+1]['low'].values
        if not all(current_low < l for l in right_lows):
            return False
        
        return True
    
    def _calculate_swing_strength(self, df: pd.DataFrame, i: int, swing_type: str) -> float:
        """
        Calcula la fuerza de un swing basado en:
        - Tamaño del movimiento
        - Volumen
        - Número de velas que respeta
        """
        if swing_type == 'high':
            price = df.iloc[i]['high']
            prev_price = df.iloc[i-self.lookback]['low']
        else:
            price = df.iloc[i]['low']
            prev_price = df.iloc[i-self.lookback]['high']
        
        # Tamaño del movimiento
        move_size = abs(price - prev_price)
        
        # Volumen relativo
        avg_volume = df.iloc[i-20:i]['tick_volume'].mean()
        current_volume = df.iloc[i]['tick_volume']
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
        
        # Fuerza combinada
        strength = move_size * volume_ratio
        
        return strength
    
    def detect_bos_choch(self, df: pd.DataFrame) -> List[Dict]:
        """
        Detecta BOS (Break of Structure) y CHoCH (Change of Character)
        
        Returns:
            Lista de estructuras detectadas
        """
        structures = []
        
        if len(self.swings_high) < 2 or len(self.swings_low) < 2:
            return structures
        
        # Detectar BOS alcista (rompe swing high previo)
        for i in range(1, len(self.swings_high)):
            prev_swing = self.swings_high[i-1]
            current_price = df.iloc[-1]['close']
            
            if current_price > prev_swing.price + self.min_break_pips:
                structures.append({
                    'type': StructureType.BOS_BULLISH,
                    'price': prev_swing.price,
                    'time': df.iloc[-1]['time'],
                    'broken_swing': prev_swing
                })
                prev_swing.broken = True
        
        # Detectar BOS bajista (rompe swing low previo)
        for i in range(1, len(self.swings_low)):
            prev_swing = self.swings_low[i-1]
            current_price = df.iloc[-1]['close']
            
            if current_price < prev_swing.price - self.min_break_pips:
                structures.append({
                    'type': StructureType.BOS_BEARISH,
                    'price': prev_swing.price,
                    'time': df.iloc[-1]['time'],
                    'broken_swing': prev_swing
                })
                prev_swing.broken = True
        
        return structures
    
    def detect_supply_demand_zones(self, df: pd.DataFrame) -> Tuple[List[SupplyDemandZone], List[SupplyDemandZone]]:
        """
        Detecta zonas de Supply y Demand
        
        Lógica:
        - Supply: Zona donde el precio rechazó y cayó
        - Demand: Zona donde el precio rechazó y subió
        - Priorizar zonas que causaron BOS
        """
        supply_zones = []
        demand_zones = []
        
        for i in range(self.lookback, len(df) - 1):
            # Detectar zona de Demand (rechazo alcista)
            if self._is_demand_zone(df, i):
                zone = self._create_demand_zone(df, i)
                if zone:
                    demand_zones.append(zone)
            
            # Detectar zona de Supply (rechazo bajista)
            if self._is_supply_zone(df, i):
                zone = self._create_supply_zone(df, i)
                if zone:
                    supply_zones.append(zone)
        
        self.supply_zones = supply_zones
        self.demand_zones = demand_zones
        
        return supply_zones, demand_zones
    
    def _is_demand_zone(self, df: pd.DataFrame, i: int) -> bool:
        """Verifica si es una zona de demand"""
        # Vela actual tiene mecha inferior significativa
        candle = df.iloc[i]
        body = abs(candle['close'] - candle['open'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        
        if lower_wick < body * 1.5:
            return False
        
        # Siguiente vela es alcista
        next_candle = df.iloc[i+1]
        if next_candle['close'] <= next_candle['open']:
            return False
        
        return True
    
    def _is_supply_zone(self, df: pd.DataFrame, i: int) -> bool:
        """Verifica si es una zona de supply"""
        # Vela actual tiene mecha superior significativa
        candle = df.iloc[i]
        body = abs(candle['close'] - candle['open'])
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        
        if upper_wick < body * 1.5:
            return False
        
        # Siguiente vela es bajista
        next_candle = df.iloc[i+1]
        if next_candle['close'] >= next_candle['open']:
            return False
        
        return True
    
    def _create_demand_zone(self, df: pd.DataFrame, i: int) -> Optional[SupplyDemandZone]:
        """Crea una zona de demand"""
        candle = df.iloc[i]
        
        # Zona desde el low hasta el cuerpo
        bottom = candle['low']
        top = min(candle['open'], candle['close'])
        
        zone_size = top - bottom
        min_size = self.config['STRUCTURE']['supply_demand']['min_zone_size']
        max_size = self.config['STRUCTURE']['supply_demand']['max_zone_size']
        
        if zone_size < min_size or zone_size > max_size:
            return None
        
        # Calcular fuerza basada en volumen
        avg_volume = df.iloc[i-20:i]['tick_volume'].mean()
        strength = candle['tick_volume'] / avg_volume if avg_volume > 0 else 1.0
        
        return SupplyDemandZone(
            type=ZoneType.DEMAND,
            top=top,
            bottom=bottom,
            origin_index=i,
            origin_time=candle['time'],
            strength=strength
        )
    
    def _create_supply_zone(self, df: pd.DataFrame, i: int) -> Optional[SupplyDemandZone]:
        """Crea una zona de supply"""
        candle = df.iloc[i]
        
        # Zona desde el cuerpo hasta el high
        bottom = max(candle['open'], candle['close'])
        top = candle['high']
        
        zone_size = top - bottom
        min_size = self.config['STRUCTURE']['supply_demand']['min_zone_size']
        max_size = self.config['STRUCTURE']['supply_demand']['max_zone_size']
        
        if zone_size < min_size or zone_size > max_size:
            return None
        
        # Calcular fuerza basada en volumen
        avg_volume = df.iloc[i-20:i]['tick_volume'].mean()
        strength = candle['tick_volume'] / avg_volume if avg_volume > 0 else 1.0
        
        return SupplyDemandZone(
            type=ZoneType.SUPPLY,
            top=top,
            bottom=bottom,
            origin_index=i,
            origin_time=candle['time'],
            strength=strength
        )
    
    def calculate_fibonacci(self, swing_high: Swing, swing_low: Swing) -> FibonacciLevels:
        """
        Calcula niveles de Fibonacci entre dos swings
        
        Args:
            swing_high: Swing high
            swing_low: Swing low
            
        Returns:
            FibonacciLevels con todos los niveles calculados
        """
        high = swing_high.price
        low = swing_low.price
        diff = high - low
        
        return FibonacciLevels(
            high=high,
            low=low,
            level_30=low + (diff * 0.3),
            level_50=low + (diff * 0.5),
            level_70=low + (diff * 0.7),
            extension_127=high + (diff * 0.272),
            extension_162=high + (diff * 0.618),
            extension_200=high + (diff * 1.0)
        )
    
    def get_active_zones(self, current_price: float, tolerance: float = 5.0) -> Dict[str, List[SupplyDemandZone]]:
        """
        Obtiene zonas activas (no rotas) cerca del precio actual
        
        Args:
            current_price: Precio actual
            tolerance: Tolerancia en pips
            
        Returns:
            Dict con zonas de supply y demand activas
        """
        active_supply = []
        active_demand = []
        
        for zone in self.supply_zones:
            if not zone.broken and abs(current_price - zone.bottom) <= tolerance:
                active_supply.append(zone)
        
        for zone in self.demand_zones:
            if not zone.broken and abs(current_price - zone.top) <= tolerance:
                active_demand.append(zone)
        
        return {
            'supply': sorted(active_supply, key=lambda z: z.strength, reverse=True),
            'demand': sorted(active_demand, key=lambda z: z.strength, reverse=True)
        }
    
    def calculate_zone_score(self, zone: SupplyDemandZone, df: pd.DataFrame, current_idx: int) -> float:
        """
        Calcula score de calidad de zona (0-100) basado en reglas SMC
        
        Criterios:
        - Fuerza del swing que la creó (30 puntos)
        - Número de veces respetada (25 puntos)
        - Volumen en origen (20 puntos)
        - Frescura/tiempo desde creación (15 puntos)
        - Distancia desde precio actual (10 puntos)
        
        Args:
            zone: Zona a evaluar
            df: DataFrame con datos de precio
            current_idx: Índice actual en el DataFrame
            
        Returns:
            Score de 0-100
        """
        score = 0.0
        
        # 1. Fuerza del swing que creó la zona (0-30 puntos)
        # Normalizar strength (asumiendo rango típico 0-10)
        swing_score = min(zone.strength / 10.0, 1.0) * 30
        score += swing_score
        
        # 2. Número de toques (0-25 puntos)
        # Contar cuántas veces el precio respetó la zona
        touches = self._count_zone_touches(zone, df, current_idx)
        zone.touched = touches
        # 2-3 toques es ideal, más de 5 debilita la zona
        if touches == 2 or touches == 3:
            touch_score = 25
        elif touches == 1:
            touch_score = 15
        elif touches == 4:
            touch_score = 20
        else:
            touch_score = max(5, 25 - (touches - 3) * 5)
        score += touch_score
        
        # 3. Volumen en origen (0-20 puntos)
        # zone.strength ya incluye volumen relativo
        if zone.strength > 2.0:  # Volumen muy alto
            volume_score = 20
        elif zone.strength > 1.5:
            volume_score = 15
        elif zone.strength > 1.0:
            volume_score = 10
        else:
            volume_score = 5
        score += volume_score
        
        # 4. Frescura (0-15 puntos)
        # Zonas más recientes son más confiables
        bars_since_creation = current_idx - zone.origin_index
        if bars_since_creation < 20:
            freshness_score = 15
        elif bars_since_creation < 50:
            freshness_score = 10
        elif bars_since_creation < 100:
            freshness_score = 5
        else:
            freshness_score = max(0, 15 - (bars_since_creation - 100) / 20)
        score += freshness_score
        
        # 5. Distancia desde precio actual (0-10 puntos)
        if current_idx < len(df):
            current_price = df.iloc[current_idx]['close']
            zone_mid = (zone.top + zone.bottom) / 2
            distance = abs(current_price - zone_mid)
            zone_size = zone.top - zone.bottom
            
            # Precio dentro de la zona = máximo score
            if zone.bottom <= current_price <= zone.top:
                distance_score = 10
            # Cerca de la zona (< 2x el tamaño)
            elif distance < zone_size * 2:
                distance_score = 5
            else:
                distance_score = 2
            score += distance_score
        
        return min(score, 100.0)
    
    def _count_zone_touches(self, zone: SupplyDemandZone, df: pd.DataFrame, current_idx: int) -> int:
        """
        Cuenta cuántas veces el precio ha tocado una zona sin romperla
        
        Args:
            zone: Zona a evaluar
            df: DataFrame con datos
            current_idx: Índice actual
            
        Returns:
            Número de toques
        """
        touches = 0
        start_idx = zone.origin_index + 1
        
        for i in range(start_idx, min(current_idx, len(df))):
            candle = df.iloc[i]
            
            # Para zona de demand: verificar si el low tocó la zona
            if zone.type == ZoneType.DEMAND:
                if candle['low'] <= zone.top and candle['low'] >= zone.bottom:
                    # Verificar si hubo rechazo (close por encima de la zona)
                    if candle['close'] > zone.top:
                        touches += 1
            
            # Para zona de supply: verificar si el high tocó la zona
            elif zone.type == ZoneType.SUPPLY:
                if candle['high'] >= zone.bottom and candle['high'] <= zone.top:
                    # Verificar si hubo rechazo (close por debajo de la zona)
                    if candle['close'] < zone.bottom:
                        touches += 1
        
        return touches
    
    def is_zone_broken(self, zone: SupplyDemandZone, df: pd.DataFrame, current_idx: int) -> bool:
        """
        Verifica si una zona ha sido rota (mitigated)
        
        Args:
            zone: Zona a verificar
            df: DataFrame con datos
            current_idx: Índice actual
            
        Returns:
            True si la zona fue rota
        """
        start_idx = zone.origin_index + 1
        
        for i in range(start_idx, min(current_idx, len(df))):
            candle = df.iloc[i]
            
            # Zona de demand se rompe si close cierra por debajo del bottom
            if zone.type == ZoneType.DEMAND:
                if candle['close'] < zone.bottom:
                    return True
            
            # Zona de supply se rompe si close cierra por encima del top
            elif zone.type == ZoneType.SUPPLY:
                if candle['close'] > zone.top:
                    return True
        
        return False
    
    def has_rejection_candle(self, zone: SupplyDemandZone, df: pd.DataFrame, lookback: int = 3) -> bool:
        """
        Verifica si hay una vela de rechazo reciente en la zona
        
        Args:
            zone: Zona a verificar
            df: DataFrame con datos
            lookback: Número de velas a revisar
            
        Returns:
            True si hay vela de rechazo
        """
        start_idx = max(0, len(df) - lookback)
        
        for i in range(start_idx, len(df)):
            candle = df.iloc[i]
            
            # Para demand: buscar hammer/pin bar alcista
            if zone.type == ZoneType.DEMAND:
                body = abs(candle['close'] - candle['open'])
                lower_wick = min(candle['open'], candle['close']) - candle['low']
                
                # Vela de rechazo: mecha inferior > 2x el cuerpo
                if lower_wick > body * 2.0 and candle['low'] <= zone.top:
                    if candle['close'] > candle['open']:  # Vela alcista
                        return True
            
            # Para supply: buscar shooting star/pin bar bajista
            elif zone.type == ZoneType.SUPPLY:
                body = abs(candle['close'] - candle['open'])
                upper_wick = candle['high'] - max(candle['open'], candle['close'])
                
                # Vela de rechazo: mecha superior > 2x el cuerpo
                if upper_wick > body * 2.0 and candle['high'] >= zone.bottom:
                    if candle['close'] < candle['open']:  # Vela bajista
                        return True
        
        return False
    
    def validate_zone_for_entry(self, zone: SupplyDemandZone, df: pd.DataFrame, min_score: float = 60.0) -> Tuple[bool, float, str]:
        """
        Valida si una zona es adecuada para entrada usando reglas SMC
        
        Args:
            zone: Zona a validar
            df: DataFrame con datos
            min_score: Score mínimo requerido (default 60/100)
            
        Returns:
            Tuple de (es_valida, score, razon)
        """
        current_idx = len(df) - 1
        
        # 1. Verificar que la zona no esté rota
        if self.is_zone_broken(zone, df, current_idx):
            return False, 0.0, "Zona rota (mitigated)"
        
        # 2. Calcular score de la zona
        score = self.calculate_zone_score(zone, df, current_idx)
        
        # 3. Verificar score mínimo
        if score < min_score:
            return False, score, f"Score insuficiente ({score:.1f} < {min_score})"
        
        # 4. Verificar que hay vela de rechazo reciente
        if not self.has_rejection_candle(zone, df, lookback=5):
            return False, score, "Sin vela de rechazo confirmada"
        
        # 5. Verificar que el precio está en la zona o cerca
        current_price = df.iloc[-1]['close']
        if zone.type == ZoneType.DEMAND:
            if current_price > zone.top * 1.02:  # Más del 2% por encima
                return False, score, "Precio demasiado lejos de la zona"
        elif zone.type == ZoneType.SUPPLY:
            if current_price < zone.bottom * 0.98:  # Más del 2% por debajo
                return False, score, "Precio demasiado lejos de la zona"
        
        # Todas las validaciones pasaron
        return True, score, "Zona válida para entrada"

