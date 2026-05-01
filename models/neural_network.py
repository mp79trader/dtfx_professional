"""
DTFX Professional Trading System
Neural Network Module - LSTM for Zone Validation

Entrena y usa una red neuronal LSTM para:
- Validar zonas Supply/Demand
- Predecir probabilidad de éxito de entrada
- Analizar patrones de velas multitemporales
"""

import numpy as np
import pandas as pd
from typing import Tuple, List, Dict
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models, callbacks
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import joblib
from pathlib import Path


class DTFXNeuralNetwork:
    """
    Red Neuronal LSTM para validación de zonas y predicción
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.nn_config = config['NEURAL_NETWORK']
        
        self.lookback = self.nn_config['features']['lookback_candles']
        self.model = None
        self.scaler = MinMaxScaler()
        self.feature_scaler = MinMaxScaler()
        
        self.model_path = Path("models/dtfx_lstm_model.h5")
        self.scaler_path = Path("models/scaler.pkl")
        
    def build_model(self, input_shape: Tuple[int, int]) -> keras.Model:
        """
        Construye la arquitectura de la red neuronal LSTM
        
        Args:
            input_shape: (timesteps, features)
            
        Returns:
            Modelo Keras compilado
        """
        lstm_layers = self.nn_config['architecture']['lstm_layers']
        dense_layers = self.nn_config['architecture']['dense_layers']
        dropout = self.nn_config['architecture']['dropout']
        
        # L2 Regularization
        l2_reg = self.nn_config['architecture'].get('l2_regularization', 0.0)
        kernel_regularizer = keras.regularizers.l2(l2_reg) if l2_reg > 0 else None
        
        model = models.Sequential(name="DTFX_LSTM")
        
        # Primera capa LSTM
        model.add(layers.LSTM(
            lstm_layers[0],
            input_shape=input_shape,
            return_sequences=True,
            name="LSTM_1",
            kernel_regularizer=kernel_regularizer
        ))
        model.add(layers.Dropout(dropout))
        
        # Segunda capa LSTM
        model.add(layers.LSTM(
            lstm_layers[1],
            return_sequences=False,
            name="LSTM_2",
            kernel_regularizer=kernel_regularizer
        ))
        model.add(layers.Dropout(dropout))
        
        # Capas densas
        for i, units in enumerate(dense_layers):
            model.add(layers.Dense(
                units,
                activation=self.nn_config['architecture']['activation'],
                name=f"Dense_{i+1}",
                kernel_regularizer=kernel_regularizer
            ))
            model.add(layers.Dropout(dropout / 2))
        
        # Capa de salida
        model.add(layers.Dense(
            1,
            activation=self.nn_config['architecture']['output_activation'],
            name="Output"
        ))
        
        # Compilar
        model.compile(
            optimizer=keras.optimizers.Adam(
                learning_rate=self.nn_config['training']['learning_rate']
            ),
            loss='binary_crossentropy',
            metrics=['accuracy', 'AUC']
        )
        
        self.model = model
        return model
    
    def prepare_features(self, df: pd.DataFrame) -> np.ndarray:
        """
        Prepara features para la red neuronal
        
        Features incluyen:
        - OHLC normalizado
        - Volumen relativo
        - Rangos y extensiones
        - Indicadores técnicos
        
        Args:
            df: DataFrame con datos OHLCV
            
        Returns:
            Array de features normalizadas
        """
        features = []
        
        # OHLC básico
        features.append(df['open'].values)
        features.append(df['high'].values)
        features.append(df['low'].values)
        features.append(df['close'].values)
        
        # Volumen
        if self.nn_config['features']['include_volume']:
            features.append(df['tick_volume'].values)
            
            # Volumen relativo
            rvol = self._calculate_rvol(df)
            features.append(rvol)
        
        # Rangos y extensiones
        ranges = df['high'] - df['low']
        features.append(ranges.values)
        
        higher_ext = df['high'] - df[['open', 'close']].max(axis=1)
        lower_ext = df[['open', 'close']].min(axis=1) - df['low']
        features.append(higher_ext.values)
        features.append(lower_ext.values)
        
        # Indicadores técnicos
        if self.nn_config['features']['include_indicators']:
            # EMA
            ema_9 = df['close'].ewm(span=9).mean()
            ema_21 = df['close'].ewm(span=21).mean()
            features.append(ema_9.values)
            features.append(ema_21.values)
            
            # ATR
            atr = self._calculate_atr(df, period=14)
            features.append(atr)
            
            # RSI
            rsi = self._calculate_rsi(df, period=14)
            features.append(rsi)
        
        # Combinar features
        feature_matrix = np.column_stack(features)
        
        # Normalizar
        if self.nn_config['features']['normalize']:
            feature_matrix = self.feature_scaler.fit_transform(feature_matrix)
        
        return feature_matrix
    
    def create_sequences(self, features: np.ndarray, labels: np.ndarray = None) -> Tuple:
        """
        Crea secuencias para LSTM
        
        Args:
            features: Array de features
            labels: Array de labels (opcional)
            
        Returns:
            (X, y) si labels proporcionados, sino solo X
        """
        X = []
        y = [] if labels is not None else None
        
        for i in range(self.lookback, len(features)):
            X.append(features[i-self.lookback:i])
            if labels is not None:
                y.append(labels[i])
        
        X = np.array(X)
        
        if labels is not None:
            y = np.array(y)
            return X, y
        
        return X
    
    def train(self, df: pd.DataFrame, labels: np.ndarray, validation_split: float = 0.2):
        """
        Entrena la red neuronal
        
        Args:
            df: DataFrame con datos históricos
            labels: Array de labels (1 = zona válida, 0 = zona inválida)
            validation_split: Porcentaje de datos para validación
        """
        print("Preparando features...")
        features = self.prepare_features(df)
        
        print("Creando secuencias...")
        X, y = self.create_sequences(features, labels)
        
        print(f"Shape de datos: X={X.shape}, y={y.shape}")
        
        # Mostrar distribución de clases original
        unique, counts = np.unique(y, return_counts=True)
        print(f"\nDistribución original de clases:")
        for label, count in zip(unique, counts):
            print(f"  Clase {int(label)}: {count} ({count/len(y)*100:.2f}%)")
        
        # Manual Validation Split (Fix 2: Strict temporal split)
        val_size = int(len(X) * validation_split)
        train_size = len(X) - val_size
        
        X_train = X[:train_size]
        X_val = X[train_size:]
        y_train = y[:train_size]
        y_val = y[train_size:]
        
        print(f"\nSplit temporal manual:")
        print(f"  Train: {len(X_train)} muestras")
        print(f"  Val:   {len(X_val)} muestras")
        
        # Calcular class weights si está habilitado
        class_weight_dict = None
        use_class_weights = self.nn_config['training'].get('use_class_weights', False)
        if use_class_weights:
            from sklearn.utils.class_weight import compute_class_weight
            
            classes = np.unique(y_train)
            class_weights = compute_class_weight('balanced', classes=classes, y=y_train)
            class_weight_dict = dict(zip(classes, class_weights))
            
            print(f"\n⚖️  Class weights calculados:")
            for cls, weight in class_weight_dict.items():
                print(f"  Clase {int(cls)}: {weight:.2f}")
        
        # Construir modelo si no existe
        if self.model is None:
            print("\nConstruyendo modelo...")
            self.build_model(input_shape=(X_train.shape[1], X_train.shape[2]))
        
        print(self.model.summary())
        
        # Callbacks
        early_stop = callbacks.EarlyStopping(
            monitor='val_auc',
            patience=self.nn_config['training']['early_stopping_patience'],
            restore_best_weights=True,
            mode='max'
        )
        
        reduce_lr = callbacks.ReduceLROnPlateau(
            monitor='val_auc',
            factor=0.5,
            patience=5,
            min_lr=1e-7,
            mode='max'
        )
        
        checkpoint = callbacks.ModelCheckpoint(
            self.model_path,
            monitor='val_auc',
            save_best_only=True,
            mode='max'
        )
        
        # Entrenar
        print("\nEntrenando modelo...")
        history = self.model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=self.nn_config['training']['epochs'],
            batch_size=self.nn_config['training']['batch_size'],
            class_weight=class_weight_dict,
            callbacks=[early_stop, reduce_lr, checkpoint],
            verbose=1
        )
        
        # Guardar scaler
        joblib.dump(self.feature_scaler, self.scaler_path)
        
        print("Entrenamiento completado!")
        return history
    
    def predict(self, df: pd.DataFrame) -> float:
        """
        Predice la probabilidad de que una zona sea válida
        
        Args:
            df: DataFrame con datos recientes
            
        Returns:
            Probabilidad (0-1) o decisión binaria según threshold
        """
        if self.model is None:
            self.load_model()
        
        # Preparar features
        features = self.prepare_features(df)
        X = self.create_sequences(features)
        
        # Predecir probabilidad
        prediction = self.model.predict(X[-1:], verbose=0)[0][0]
        
        return float(prediction)
    
    def predict_binary(self, df: pd.DataFrame) -> bool:
        """
        Predice si una zona es válida (decisión binaria con threshold)
        
        Args:
            df: DataFrame con datos recientes
            
        Returns:
            True si zona válida, False si no
        """
        probability = self.predict(df)
        threshold = self.nn_config['training'].get('prediction_threshold', 0.75)
        return probability > threshold
    
    def load_model(self):
        """Carga modelo y scaler guardados"""
        if self.model_path.exists():
            print(f"Cargando modelo desde {self.model_path}")
            self.model = keras.models.load_model(self.model_path)
            
        if self.scaler_path.exists():
            print(f"Cargando scaler desde {self.scaler_path}")
            self.feature_scaler = joblib.load(self.scaler_path)
    
    def _calculate_rvol(self, df: pd.DataFrame, period: int = 20) -> np.ndarray:
        """Calcula volumen relativo"""
        avg_volume = df['tick_volume'].rolling(window=period).mean()
        rvol = df['tick_volume'] / avg_volume
        return rvol.fillna(1.0).values
    
    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> np.ndarray:
        """Calcula ATR"""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        return atr.fillna(0).values
    
    def _calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> np.ndarray:
        """Calcula RSI"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi.fillna(50).values
    
    def evaluate(self, df: pd.DataFrame, labels: np.ndarray) -> Dict:
        """
        Evalúa el modelo en datos de prueba
        
        Args:
            df: DataFrame de prueba
            labels: Labels verdaderos
            
        Returns:
            Dict con métricas de evaluación
        """
        features = self.prepare_features(df)
        X, y = self.create_sequences(features, labels)
        
        # Evaluar
        results = self.model.evaluate(X, y, verbose=0)
        
        # Predicciones con umbral configurable
        predictions = self.model.predict(X, verbose=0)
        
        # Obtener threshold de config (default 0.75 para reducir falsos positivos)
        threshold = self.nn_config['training'].get('prediction_threshold', 0.75)
        predictions_binary = (predictions > threshold).astype(int)
        
        # Métricas adicionales
        from sklearn.metrics import classification_report, confusion_matrix
        
        print(f"\n📊 Classification Report (threshold={threshold}):")
        print(classification_report(y, predictions_binary))
        
        print("\n📊 Confusion Matrix:")
        print(confusion_matrix(y, predictions_binary))
        
        return {
            'loss': results[0],
            'accuracy': results[1],
            'auc': results[2]
        }


def create_training_labels(df: pd.DataFrame, zones: List, future_bars: int = 10) -> np.ndarray:
    """
    Crea labels para entrenamiento basados en el resultado de las zonas
    
    Args:
        df: DataFrame con datos
        zones: Lista de zonas detectadas
        future_bars: Número de barras futuras para evaluar
        
    Returns:
        Array de labels (1 = zona válida, 0 = zona inválida)
    """
    labels = np.zeros(len(df))
    
    for zone in zones:
        idx = zone.origin_index
        
        if idx + future_bars >= len(df):
            continue
        
        # Verificar si la zona fue respetada
        future_data = df.iloc[idx:idx+future_bars]
        
        if zone.type.value == "Demand":
            # Zona de demand: precio debe subir
            max_price = future_data['high'].max()
            # Reducido de 1% a 0.5% para generar más ejemplos positivos
            if max_price > zone.top * 1.005:  # 0.5% de ganancia mínima
                labels[idx] = 1
        else:
            # Zona de supply: precio debe bajar
            min_price = future_data['low'].min()
            # Reducido de 1% a 0.5% para generar más ejemplos positivos
            if min_price < zone.bottom * 0.995:  # 0.5% de ganancia mínima
                labels[idx] = 1
    
    return labels
