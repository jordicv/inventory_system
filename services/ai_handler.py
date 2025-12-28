"""
AI Handler Service
Procesa texto y archivos para identificar productos en el inventario
"""
import re
import json
import csv
import io
from typing import Optional, List, Dict, Any
from datetime import datetime


class AIHandler:
    """
    Clase para procesar texto y archivos, identificando productos
    y extrayendo información relevante para el inventario.
    """
    
    # Palabras clave para identificar acciones de inventario
    ACTION_KEYWORDS = {
        'agregar': ['agregar', 'añadir', 'nuevo', 'crear', 'registrar', 'add'],
        'actualizar': ['actualizar', 'modificar', 'cambiar', 'editar', 'update'],
        'eliminar': ['eliminar', 'borrar', 'quitar', 'remover', 'delete'],
        'consultar': ['consultar', 'buscar', 'ver', 'mostrar', 'listar', 'stock', 'inventario'],
        'vender': ['vender', 'venta', 'vendido', 'sale', 'sell']
    }
    
    # Patrones para extraer cantidades y precios
    QUANTITY_PATTERN = r'(\d+)\s*(unidades?|piezas?|items?|u\.?|pzas?\.?)?'
    PRICE_PATTERN = r'\$?\s*(\d+(?:[.,]\d{2})?)\s*(pesos?|mxn|usd|dlls?)?'
    
    def __init__(self):
        self.conversation_history = []
        self.current_context = {}
    
    def process_text(self, text: str) -> Dict[str, Any]:
        """
        Procesa un mensaje de texto y extrae información de productos.
        """
        text_lower = text.lower().strip()
        
        # Guardar en historial
        self.conversation_history.append({
            'type': 'user',
            'content': text,
            'timestamp': datetime.now().isoformat()
        })
        
        # Detectar intención
        action = self._detect_action(text_lower)
        
        # Extraer entidades
        entities = self._extract_entities(text)
        
        # Generar respuesta basada en la acción
        response = self._generate_response(action, entities, text)
        
        # Guardar respuesta en historial
        self.conversation_history.append({
            'type': 'assistant',
            'content': response['message'],
            'timestamp': datetime.now().isoformat()
        })
        
        return response
    
    def process_file(self, file_content: bytes, filename: str, content_type: str) -> Dict[str, Any]:
        """
        Procesa un archivo y extrae productos.
        Soporta CSV, JSON y archivos de texto.
        """
        products = []
        errors = []
        
        try:
            if content_type == 'text/csv' or filename.endswith('.csv'):
                products, errors = self._parse_csv(file_content)
            elif content_type == 'application/json' or filename.endswith('.json'):
                products, errors = self._parse_json(file_content)
            elif content_type.startswith('text/') or filename.endswith('.txt'):
                products, errors = self._parse_text(file_content)
            elif content_type.startswith('image/'):
                # Para imágenes, retornar mensaje de procesamiento futuro
                return {
                    'success': True,
                    'message': f'Imagen "{filename}" recibida. El reconocimiento de productos por imagen estará disponible próximamente.',
                    'products': [],
                    'action': 'image_received'
                }
            else:
                return {
                    'success': False,
                    'message': f'Tipo de archivo no soportado: {content_type}',
                    'products': [],
                    'errors': ['Formatos soportados: CSV, JSON, TXT, imágenes']
                }
            
            return {
                'success': len(products) > 0,
                'message': f'Se identificaron {len(products)} productos en "{filename}"',
                'products': products,
                'errors': errors,
                'action': 'import'
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Error procesando archivo: {str(e)}',
                'products': [],
                'errors': [str(e)]
            }
    
    def _detect_action(self, text: str) -> str:
        """Detecta la acción solicitada en el texto."""
        for action, keywords in self.ACTION_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    return action
        return 'consultar'
    
    def _extract_entities(self, text: str) -> Dict[str, Any]:
        """Extrae entidades del texto (productos, cantidades, precios)."""
        entities = {
            'products': [],
            'quantities': [],
            'prices': []
        }
        
        # Extraer cantidades
        qty_matches = re.findall(self.QUANTITY_PATTERN, text, re.IGNORECASE)
        entities['quantities'] = [int(m[0]) for m in qty_matches]
        
        # Extraer precios
        price_matches = re.findall(self.PRICE_PATTERN, text, re.IGNORECASE)
        for match in price_matches:
            price = float(match[0].replace(',', '.'))
            entities['prices'].append(price)
        
        # Extraer nombres de productos (palabras entre comillas o después de "producto")
        quoted = re.findall(r'"([^"]+)"', text)
        entities['products'].extend(quoted)
        
        product_pattern = r'producto\s+(\w+)'
        product_matches = re.findall(product_pattern, text, re.IGNORECASE)
        entities['products'].extend(product_matches)
        
        return entities
    
    def _generate_response(self, action: str, entities: Dict, original_text: str) -> Dict[str, Any]:
        """Genera una respuesta basada en la acción y entidades detectadas."""
        
        if action == 'agregar':
            if entities['products']:
                product_data = {
                    'name': entities['products'][0],
                    'stock': entities['quantities'][0] if entities['quantities'] else 1,
                    'price': entities['prices'][0] if entities['prices'] else 0,
                    'created_at': datetime.now().isoformat()
                }
                return {
                    'success': True,
                    'action': 'add',
                    'message': f"Entendido. Agregaré el producto '{product_data['name']}' con stock de {product_data['stock']} unidades.",
                    'data': product_data
                }
            return {
                'success': False,
                'action': 'add',
                'message': 'Por favor indica el nombre del producto que deseas agregar. Ejemplo: Agregar producto "Laptop HP" con 10 unidades a $15000',
                'data': None
            }
        
        elif action == 'actualizar':
            if entities['products']:
                update_data = {}
                if entities['quantities']:
                    update_data['stock'] = entities['quantities'][0]
                if entities['prices']:
                    update_data['price'] = entities['prices'][0]
                return {
                    'success': True,
                    'action': 'update',
                    'message': f"Actualizaré el producto '{entities['products'][0]}' con los nuevos datos.",
                    'data': {'name': entities['products'][0], 'updates': update_data}
                }
            return {
                'success': False,
                'action': 'update',
                'message': 'Indica qué producto deseas actualizar. Ejemplo: Actualizar "Laptop HP" stock 25 unidades',
                'data': None
            }
        
        elif action == 'eliminar':
            if entities['products']:
                return {
                    'success': True,
                    'action': 'delete',
                    'message': f"¿Confirmas que deseas eliminar el producto '{entities['products'][0]}'?",
                    'data': {'name': entities['products'][0]}
                }
            return {
                'success': False,
                'action': 'delete',
                'message': 'Indica qué producto deseas eliminar. Ejemplo: Eliminar "Laptop HP"',
                'data': None
            }
        
        elif action == 'vender':
            if entities['products'] and entities['quantities']:
                return {
                    'success': True,
                    'action': 'sell',
                    'message': f"Registraré la venta de {entities['quantities'][0]} unidades de '{entities['products'][0]}'.",
                    'data': {
                        'name': entities['products'][0],
                        'quantity': entities['quantities'][0]
                    }
                }
            return {
                'success': False,
                'action': 'sell',
                'message': 'Indica el producto y cantidad vendida. Ejemplo: Vender 5 unidades de "Laptop HP"',
                'data': None
            }
        
        else:  # consultar
            return {
                'success': True,
                'action': 'query',
                'message': 'Mostrando el inventario actual. Puedes preguntarme por productos específicos o estadísticas.',
                'data': {'query': original_text}
            }
    
    def _parse_csv(self, content: bytes) -> tuple:
        """Parsea un archivo CSV y extrae productos."""
        products = []
        errors = []
        
        try:
            decoded = content.decode('utf-8')
            reader = csv.DictReader(io.StringIO(decoded))
            
            for i, row in enumerate(reader, 1):
                try:
                    product = {
                        'name': row.get('name', row.get('nombre', row.get('producto', ''))),
                        'stock': int(row.get('stock', row.get('cantidad', row.get('qty', 0)))),
                        'price': float(row.get('price', row.get('precio', row.get('cost', 0)))),
                        'category': row.get('category', row.get('categoria', 'General')),
                        'sku': row.get('sku', row.get('codigo', '')),
                        'created_at': datetime.now().isoformat()
                    }
                    if product['name']:
                        products.append(product)
                except (ValueError, KeyError) as e:
                    errors.append(f"Fila {i}: {str(e)}")
                    
        except Exception as e:
            errors.append(f"Error leyendo CSV: {str(e)}")
        
        return products, errors
    
    def _parse_json(self, content: bytes) -> tuple:
        """Parsea un archivo JSON y extrae productos."""
        products = []
        errors = []
        
        try:
            data = json.loads(content.decode('utf-8'))
            
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict) and 'products' in data:
                items = data['products']
            else:
                items = [data]
            
            for i, item in enumerate(items):
                try:
                    product = {
                        'name': item.get('name', item.get('nombre', '')),
                        'stock': int(item.get('stock', item.get('cantidad', 0))),
                        'price': float(item.get('price', item.get('precio', 0))),
                        'category': item.get('category', item.get('categoria', 'General')),
                        'sku': item.get('sku', item.get('codigo', '')),
                        'created_at': datetime.now().isoformat()
                    }
                    if product['name']:
                        products.append(product)
                except (ValueError, KeyError) as e:
                    errors.append(f"Item {i}: {str(e)}")
                    
        except json.JSONDecodeError as e:
            errors.append(f"Error parseando JSON: {str(e)}")
        
        return products, errors
    
    def _parse_text(self, content: bytes) -> tuple:
        """Parsea un archivo de texto y extrae productos."""
        products = []
        errors = []
        
        try:
            lines = content.decode('utf-8').strip().split('\n')
            
            for i, line in enumerate(lines, 1):
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                # Intentar parsear formato: nombre, cantidad, precio
                parts = [p.strip() for p in line.split(',')]
                
                if len(parts) >= 1:
                    product = {
                        'name': parts[0],
                        'stock': int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0,
                        'price': float(parts[2]) if len(parts) > 2 else 0,
                        'category': parts[3] if len(parts) > 3 else 'General',
                        'created_at': datetime.now().isoformat()
                    }
                    products.append(product)
                    
        except Exception as e:
            errors.append(f"Error leyendo texto: {str(e)}")
        
        return products, errors
    
    def get_help(self) -> str:
        """Retorna mensaje de ayuda."""
        return """
        🤖 **Asistente de Inventario**
        
        Puedo ayudarte con:
        
        📦 **Agregar productos:**
        "Agregar producto 'Laptop HP' con 10 unidades a $15000"
        
        ✏️ **Actualizar stock:**
        "Actualizar 'Laptop HP' a 25 unidades"
        
        🗑️ **Eliminar productos:**
        "Eliminar producto 'Laptop HP'"
        
        💰 **Registrar ventas:**
        "Vender 5 unidades de 'Laptop HP'"
        
        📊 **Consultar inventario:**
        "Mostrar inventario" o "¿Cuántas laptops tengo?"
        
        📁 **Importar desde archivo:**
        Adjunta un CSV, JSON o TXT con tus productos
        """
    
    def clear_history(self):
        """Limpia el historial de conversación."""
        self.conversation_history = []
        self.current_context = {}
