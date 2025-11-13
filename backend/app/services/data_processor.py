"""
Servicio para procesamiento y validación de datos
"""
import pandas as pd
import numpy as np
from datetime import datetime
import io


class DataProcessor:
    """Procesador de datos de ventas"""
    
    def __init__(self):
        self.required_columns = ['fecha', 'producto', 'cantidad']
        self.optional_columns = ['precio_unitario', 'temperatura', 'precipitacion', 'es_evento', 'ubicacion']
    
    def validate_dataframe(self, df):
        """
        Validar que el DataFrame tenga las columnas requeridas
        
        Args:
            df: DataFrame a validar
            
        Returns:
            tuple: (bool, mensaje)
        """
        # Verificar columnas requeridas
        missing_cols = [col for col in self.required_columns if col not in df.columns]
        
        if missing_cols:
            return False, f"Faltan columnas requeridas: {', '.join(missing_cols)}"
        
        # Verificar que no esté vacío
        if len(df) == 0:
            return False, "El archivo está vacío"
        
        # Verificar tipos de datos
        try:
            df['fecha'] = pd.to_datetime(df['fecha'])
        except:
            return False, "La columna 'fecha' no tiene un formato válido. Use YYYY-MM-DD o DD/MM/YYYY"
        
        try:
            df['cantidad'] = pd.to_numeric(df['cantidad'])
        except:
            return False, "La columna 'cantidad' debe contener valores numéricos"
        
        # Verificar valores negativos
        if (df['cantidad'] < 0).any():
            return False, "La columna 'cantidad' no puede tener valores negativos"
        
        return True, "Datos válidos"
    
    def read_file(self, file_content, filename):
        """
        Leer archivo CSV o Excel
        
        Args:
            file_content: Contenido del archivo (bytes)
            filename: Nombre del archivo
            
        Returns:
            DataFrame o None si hay error
        """
        try:
            if filename.endswith('.csv'):
                # Intentar diferentes encodings
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1']:
                    try:
                        df = pd.read_csv(io.BytesIO(file_content), encoding=encoding)
                        break
                    except:
                        continue
                else:
                    return None, "No se pudo leer el archivo CSV. Verifique el encoding."
            
            elif filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(io.BytesIO(file_content))
            
            else:
                return None, "Formato de archivo no soportado. Use CSV o Excel (.xlsx, .xls)"
            
            # Normalizar nombres de columnas (minúsculas, sin espacios)
            df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')
            
            return df, None
            
        except Exception as e:
            return None, f"Error leyendo archivo: {str(e)}"
    
    def clean_data(self, df):
        """
        Limpiar y preparar datos
        
        Args:
            df: DataFrame a limpiar
            
        Returns:
            DataFrame limpio
        """
        df = df.copy()
        
        # Convertir fecha
        df['fecha'] = pd.to_datetime(df['fecha'])
        
        # Convertir cantidad a numérico
        df['cantidad'] = pd.to_numeric(df['cantidad'], errors='coerce')
        
        # Eliminar filas con valores nulos en columnas críticas
        df = df.dropna(subset=['fecha', 'producto', 'cantidad'])
        
        # Limpiar nombres de productos (trim, capitalizar)
        df['producto'] = df['producto'].str.strip().str.title()
        
        # Convertir columnas opcionales si existen
        if 'precio_unitario' in df.columns:
            df['precio_unitario'] = pd.to_numeric(df['precio_unitario'], errors='coerce')
        
        if 'temperatura' in df.columns:
            df['temperatura'] = pd.to_numeric(df['temperatura'], errors='coerce')
        
        if 'precipitacion' in df.columns:
            df['precipitacion'] = pd.to_numeric(df['precipitacion'], errors='coerce')
        
        if 'es_evento' in df.columns:
            df['es_evento'] = pd.to_numeric(df['es_evento'], errors='coerce').fillna(0).astype(int)
        
        # Ordenar por fecha
        df = df.sort_values('fecha')
        
        return df
    
    def get_data_summary(self, df):
        """
        Obtener resumen de los datos
        
        Args:
            df: DataFrame
            
        Returns:
            dict: Resumen estadístico
        """
        summary = {
            'total_registros': len(df),
            'fecha_inicio': df['fecha'].min().strftime('%Y-%m-%d'),
            'fecha_fin': df['fecha'].max().strftime('%Y-%m-%d'),
            'dias_totales': (df['fecha'].max() - df['fecha'].min()).days + 1,
            'productos': df['producto'].nunique(),
            'lista_productos': sorted(df['producto'].unique().tolist()),
            'ventas_totales': int(df['cantidad'].sum()),
            'venta_promedio_diaria': float(df.groupby('fecha')['cantidad'].sum().mean()),
            'producto_mas_vendido': df.groupby('producto')['cantidad'].sum().idxmax(),
        }
        
        # Estadísticas por producto
        stats_productos = []
        for producto in df['producto'].unique():
            df_prod = df[df['producto'] == producto]
            stats_productos.append({
                'producto': producto,
                'ventas_totales': int(df_prod['cantidad'].sum()),
                'venta_promedio': float(df_prod['cantidad'].mean()),
                'venta_maxima': int(df_prod['cantidad'].max()),
                'venta_minima': int(df_prod['cantidad'].min()),
                'dias_con_ventas': len(df_prod)
            })
        
        summary['estadisticas_productos'] = sorted(
            stats_productos, 
            key=lambda x: x['ventas_totales'], 
            reverse=True
        )
        
        return summary
    
    def detect_anomalies(self, df, producto_nombre=None):
        """
        Detectar anomalías en los datos
        
        Args:
            df: DataFrame
            producto_nombre: Producto específico (opcional)
            
        Returns:
            list: Lista de anomalías detectadas
        """
        anomalies = []
        
        if producto_nombre:
            df = df[df['producto'] == producto_nombre]
        
        # Detectar valores atípicos usando IQR
        Q1 = df['cantidad'].quantile(0.25)
        Q3 = df['cantidad'].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        outliers = df[(df['cantidad'] < lower_bound) | (df['cantidad'] > upper_bound)]
        
        for _, row in outliers.iterrows():
            anomalies.append({
                'fecha': row['fecha'].strftime('%Y-%m-%d'),
                'producto': row['producto'],
                'cantidad': int(row['cantidad']),
                'tipo': 'valor_atipico',
                'descripcion': f"Venta inusual: {int(row['cantidad'])} unidades (rango normal: {int(lower_bound)}-{int(upper_bound)})"
            })
        
        # Detectar días sin ventas (gaps)
        df_sorted = df.sort_values('fecha')
        date_range = pd.date_range(start=df_sorted['fecha'].min(), end=df_sorted['fecha'].max(), freq='D')
        missing_dates = set(date_range) - set(df_sorted['fecha'])
        
        if len(missing_dates) > 0 and len(missing_dates) < 30:  # Solo reportar si hay pocos gaps
            for missing_date in sorted(missing_dates)[:5]:  # Máximo 5
                anomalies.append({
                    'fecha': missing_date.strftime('%Y-%m-%d'),
                    'producto': producto_nombre or 'Todos',
                    'tipo': 'sin_datos',
                    'descripcion': 'Día sin registros de ventas'
                })
        
        return anomalies
    
    def enrich_with_external_data(self, df, external_data):
        """
        Enriquecer datos con información externa (clima, eventos)
        
        Args:
            df: DataFrame de ventas
            external_data: Lista de diccionarios con datos externos
            
        Returns:
            DataFrame enriquecido
        """
        df = df.copy()
        
        # Convertir external_data a DataFrame
        external_df = pd.DataFrame(external_data)
        external_df['fecha'] = pd.to_datetime(external_df['fecha'])
        
        # Merge con datos de ventas
        df = df.merge(
            external_df[['fecha', 'temperatura', 'precipitacion', 'es_evento']], 
            on='fecha', 
            how='left',
            suffixes=('', '_external')
        )
        
        # Usar datos externos si no existen en el DataFrame original
        if 'temperatura_external' in df.columns:
            df['temperatura'] = df['temperatura'].fillna(df['temperatura_external'])
            df = df.drop('temperatura_external', axis=1)
        
        if 'precipitacion_external' in df.columns:
            df['precipitacion'] = df['precipitacion'].fillna(df['precipitacion_external'])
            df = df.drop('precipitacion_external', axis=1)
        
        if 'es_evento_external' in df.columns:
            df['es_evento'] = df['es_evento'].fillna(df['es_evento_external'])
            df = df.drop('es_evento_external', axis=1)
        
        return df


def process_uploaded_file(file_content, filename):
    """
    Procesar archivo subido
    
    Args:
        file_content: Contenido del archivo
        filename: Nombre del archivo
        
    Returns:
        tuple: (DataFrame, resumen, errores)
    """
    processor = DataProcessor()
    
    # Leer archivo
    df, error = processor.read_file(file_content, filename)
    if error:
        return None, None, error
    
    # Validar
    is_valid, message = processor.validate_dataframe(df)
    if not is_valid:
        return None, None, message
    
    # Limpiar
    df = processor.clean_data(df)
    
    # Obtener resumen
    summary = processor.get_data_summary(df)
    
    return df, summary, None
