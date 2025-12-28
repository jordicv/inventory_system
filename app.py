"""
Inventory Management System - Flask Application
Sistema de inventario modular con Flask y Firebase
"""
import os
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename

# Importar módulos del proyecto
from firebase_config import (
    initialize_firebase,
    add_product,
    get_all_products,
    update_product,
    delete_product,
    get_inventory_stats,
    upload_file,
    upload_product_image
)
from services.ai_handler import AIHandler

# Configuración de la aplicación
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
app.config['UPLOAD_FOLDER'] = 'uploads'

# Extensiones permitidas
ALLOWED_EXTENSIONS = {'csv', 'json', 'txt', 'png', 'jpg', 'jpeg', 'gif'}

# Configuración de Mercado Pago
MERCADOPAGO_ACCESS_TOKEN = os.environ.get('MERCADOPAGO_ACCESS_TOKEN', '')

# Inicializar Firebase al arrancar
try:
    initialize_firebase()
except Exception as e:
    print(f"Advertencia: Firebase no inicializado - {e}")

# Instancia del handler de IA
ai_handler = AIHandler()


def allowed_file(filename):
    """Verifica si la extensión del archivo está permitida."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# =============================================================================
# RUTAS PRINCIPALES
# =============================================================================

@app.route('/')
def index():
    """Página principal con dashboard e interfaz de chat."""
    return render_template('index.html')


@app.route('/api/stats')
def api_stats():
    """API endpoint para obtener estadísticas del inventario."""
    try:
        stats = get_inventory_stats()
        return jsonify({
            'success': True,
            'data': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/products')
def api_products():
    """API endpoint para obtener todos los productos."""
    try:
        products = get_all_products()
        return jsonify({
            'success': True,
            'data': products
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/products', methods=['POST'])
def api_add_product():
    """API endpoint para agregar un producto."""
    try:
        # Soporta JSON o FormData (para incluir imagen)
        if request.content_type and 'multipart/form-data' in request.content_type:
            data = request.form.to_dict()
            image_file = request.files.get('image')
        else:
            data = request.get_json() or {}
            image_file = None
        
        if not data or 'name' not in data:
            return jsonify({
                'success': False,
                'error': 'El nombre del producto es requerido'
            }), 400
        
        product_data = {
            'name': data['name'],
            'stock': int(data.get('stock', 0)),
            'price': float(data.get('price', 0)),
            'category': data.get('category', 'General'),
            'sku': data.get('sku', ''),
            'description': data.get('description', ''),
            'image_url': '',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        # Subir imagen si existe
        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)
            image_data = image_file.read()
            image_url = upload_product_image(image_data, filename, image_file.content_type)
            product_data['image_url'] = image_url
        
        product_id = add_product(product_data)
        product_data['id'] = product_id
        
        return jsonify({
            'success': True,
            'message': 'Producto agregado correctamente',
            'data': product_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/products/<product_id>/image', methods=['POST'])
def api_upload_product_image(product_id):
    """API endpoint para subir/actualizar imagen de un producto."""
    try:
        if 'image' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No se encontró imagen'
            }), 400
        
        image_file = request.files['image']
        if image_file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Nombre de archivo vacío'
            }), 400
        
        filename = secure_filename(image_file.filename)
        image_data = image_file.read()
        image_url = upload_product_image(image_data, filename, image_file.content_type)
        
        # Actualizar producto con la nueva URL
        update_product(product_id, {
            'image_url': image_url,
            'updated_at': datetime.now().isoformat()
        })
        
        return jsonify({
            'success': True,
            'message': 'Imagen actualizada correctamente',
            'image_url': image_url
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/products/<product_id>', methods=['PUT'])
def api_update_product(product_id):
    """API endpoint para actualizar un producto."""
    try:
        data = request.get_json()
        data['updated_at'] = datetime.now().isoformat()
        
        success = update_product(product_id, data)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Producto actualizado correctamente'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'No se pudo actualizar el producto'
            }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/products/<product_id>', methods=['DELETE'])
def api_delete_product(product_id):
    """API endpoint para eliminar un producto."""
    try:
        success = delete_product(product_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Producto eliminado correctamente'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'No se pudo eliminar el producto'
            }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# CHAT Y PROCESAMIENTO DE IA
# =============================================================================

@app.route('/chat', methods=['POST'])
def chat():
    """Endpoint para procesar mensajes del chat."""
    try:
        data = request.get_json()
        message = data.get('message', '')
        
        if not message:
            return jsonify({
                'success': False,
                'error': 'Mensaje vacío'
            }), 400
        
        # Procesar con el handler de IA
        response = ai_handler.process_text(message)
        
        # Ejecutar acción si es necesario
        if response.get('success') and response.get('data'):
            action = response.get('action')
            action_data = response.get('data')
            
            if action == 'add' and action_data:
                product_id = add_product(action_data)
                response['product_id'] = product_id
            
            elif action == 'sell' and action_data:
                # Buscar producto y actualizar stock
                products = get_all_products()
                for p in products:
                    if p['name'].lower() == action_data['name'].lower():
                        new_stock = max(0, p['stock'] - action_data['quantity'])
                        update_product(p['id'], {'stock': new_stock})
                        response['message'] += f" Stock actualizado: {new_stock} unidades."
                        break
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/upload', methods=['POST'])
def upload_file_route():
    """Endpoint para subir y procesar archivos."""
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No se encontró archivo'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Nombre de archivo vacío'
            }), 400
        
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': 'Tipo de archivo no permitido'
            }), 400
        
        # Leer contenido del archivo
        filename = secure_filename(file.filename)
        content = file.read()
        content_type = file.content_type
        
        # Procesar con el handler de IA
        response = ai_handler.process_file(content, filename, content_type)
        
        # Si se identificaron productos, agregarlos a Firebase
        if response.get('success') and response.get('products'):
            added_count = 0
            for product in response['products']:
                try:
                    add_product(product)
                    added_count += 1
                except Exception as e:
                    response.setdefault('errors', []).append(f"Error agregando {product['name']}: {e}")
            
            response['message'] = f"Se importaron {added_count} productos correctamente."
        
        # Subir archivo a Storage (opcional)
        try:
            unique_filename = f"{uuid.uuid4()}_{filename}"
            file_url = upload_file(content, unique_filename, content_type)
            response['file_url'] = file_url
        except Exception as e:
            # Continuar sin subir a Storage si falla
            print(f"No se pudo subir a Storage: {e}")
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# MERCADO PAGO - INTEGRACIÓN DE PAGOS
# =============================================================================

@app.route('/api/payment/create', methods=['POST'])
def create_payment_preference():
    """Crea una preferencia de pago en Mercado Pago."""
    try:
        if not MERCADOPAGO_ACCESS_TOKEN:
            return jsonify({
                'success': False,
                'error': 'Mercado Pago no configurado'
            }), 500
        
        import mercadopago
        sdk = mercadopago.SDK(MERCADOPAGO_ACCESS_TOKEN)
        
        data = request.get_json()
        
        # Datos del pago
        preference_data = {
            "items": [
                {
                    "title": data.get('title', 'Pago de inventario'),
                    "quantity": int(data.get('quantity', 1)),
                    "unit_price": float(data.get('price', 0)),
                    "currency_id": "MXN"
                }
            ],
            "back_urls": {
                "success": request.host_url + "payment/success",
                "failure": request.host_url + "payment/failure",
                "pending": request.host_url + "payment/pending"
            },
            "auto_return": "approved",
            "external_reference": data.get('reference', str(uuid.uuid4()))
        }
        
        preference_response = sdk.preference().create(preference_data)
        preference = preference_response["response"]
        
        return jsonify({
            'success': True,
            'preference_id': preference['id'],
            'init_point': preference['init_point'],
            'sandbox_init_point': preference['sandbox_init_point']
        })
        
    except ImportError:
        return jsonify({
            'success': False,
            'error': 'SDK de Mercado Pago no instalado. Ejecuta: pip install mercadopago'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/payment/success')
def payment_success():
    """Callback de pago exitoso."""
    return render_template('payment_result.html', status='success')


@app.route('/payment/failure')
def payment_failure():
    """Callback de pago fallido."""
    return render_template('payment_result.html', status='failure')


@app.route('/payment/pending')
def payment_pending():
    """Callback de pago pendiente."""
    return render_template('payment_result.html', status='pending')


# =============================================================================
# DATOS DE PRUEBA
# =============================================================================

@app.route('/api/seed', methods=['POST'])
def seed_data():
    """Agrega datos de prueba al inventario."""
    try:
        sample_products = [
            {'name': 'Laptop HP Pavilion', 'stock': 15, 'price': 18999.00, 'category': 'Electrónicos', 'sku': 'HP-PAV-001'},
            {'name': 'Mouse Logitech MX', 'stock': 45, 'price': 1299.00, 'category': 'Accesorios', 'sku': 'LOG-MX-002'},
            {'name': 'Teclado Mecánico RGB', 'stock': 30, 'price': 2499.00, 'category': 'Accesorios', 'sku': 'TEC-RGB-003'},
            {'name': 'Monitor Dell 27"', 'stock': 8, 'price': 6999.00, 'category': 'Electrónicos', 'sku': 'DEL-27-004'},
            {'name': 'Webcam Logitech C920', 'stock': 22, 'price': 1899.00, 'category': 'Accesorios', 'sku': 'LOG-C920-005'},
            {'name': 'Audífonos Sony WH-1000', 'stock': 12, 'price': 5999.00, 'category': 'Audio', 'sku': 'SON-WH-006'},
            {'name': 'SSD Samsung 1TB', 'stock': 35, 'price': 2199.00, 'category': 'Almacenamiento', 'sku': 'SAM-SSD-007'},
            {'name': 'Memoria RAM 16GB', 'stock': 50, 'price': 1499.00, 'category': 'Componentes', 'sku': 'RAM-16-008'},
        ]
        
        for product in sample_products:
            product['created_at'] = datetime.now().isoformat()
            product['updated_at'] = datetime.now().isoformat()
            add_product(product)
        
        return jsonify({
            'success': True,
            'message': f'Se agregaron {len(sample_products)} productos de prueba'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# MANEJO DE ERRORES
# =============================================================================

@app.errorhandler(404)
def not_found(error):
    """Maneja errores 404."""
    return jsonify({
        'success': False,
        'error': 'Recurso no encontrado'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Maneja errores 500."""
    return jsonify({
        'success': False,
        'error': 'Error interno del servidor'
    }), 500


# =============================================================================
# PUNTO DE ENTRADA
# =============================================================================

if __name__ == '__main__':
    # Crear directorio de uploads si no existe
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Variables de entorno para desarrollo
    debug_mode = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    port = int(os.environ.get('PORT', 5001))
    
    print(f"""
    ╔══════════════════════════════════════════════════════════╗
    ║     Sistema de Inventario - Flask + Firebase             ║
    ║     Servidor corriendo en http://localhost:{port}         ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug_mode
    )
