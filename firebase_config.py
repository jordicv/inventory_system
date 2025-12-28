"""
Firebase Configuration Module
Inicializa firebase-admin para Firestore y Cloud Storage
"""
import os
import firebase_admin
from firebase_admin import credentials, firestore, storage

# Ruta al archivo de credenciales de servicio de Firebase
SERVICE_ACCOUNT_PATH = os.environ.get(
    'FIREBASE_SERVICE_ACCOUNT',
    'serviceAccountKey.json'
)

# Nombre del bucket de Storage (sin gs://)
STORAGE_BUCKET = os.environ.get(
    'FIREBASE_STORAGE_BUCKET',
    'ventor-6cba4.firebasestorage.app'
)

_app = None
_db = None
_bucket = None


def initialize_firebase():
    """Inicializa la aplicación de Firebase si no está inicializada."""
    global _app, _db, _bucket
    
    if _app is not None:
        return _app
    
    try:
        cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
        _app = firebase_admin.initialize_app(cred, {
            'storageBucket': STORAGE_BUCKET
        })
        _db = firestore.client()
        _bucket = storage.bucket()
        print("Firebase inicializado correctamente")
        return _app
    except Exception as e:
        print(f"Error al inicializar Firebase: {e}")
        raise


def get_firestore_client():
    """Retorna el cliente de Firestore."""
    global _db
    if _db is None:
        initialize_firebase()
    return _db


def get_storage_bucket():
    """Retorna el bucket de Cloud Storage."""
    global _bucket
    if _bucket is None:
        initialize_firebase()
    return _bucket


# Funciones de utilidad para Firestore
def add_product(product_data: dict) -> str:
    """Agrega un producto a Firestore."""
    db = get_firestore_client()
    doc_ref = db.collection('products').add(product_data)
    return doc_ref[1].id


def upload_product_image(file_data: bytes, filename: str, content_type: str) -> str:
    """Sube una imagen de producto a Cloud Storage y retorna la URL."""
    import uuid
    bucket = get_storage_bucket()
    unique_filename = f"products/{uuid.uuid4()}_{filename}"
    blob = bucket.blob(unique_filename)
    blob.upload_from_string(file_data, content_type=content_type)
    blob.make_public()
    return blob.public_url


def get_all_products() -> list:
    """Obtiene todos los productos."""
    db = get_firestore_client()
    products = []
    docs = db.collection('products').stream()
    for doc in docs:
        product = doc.to_dict()
        product['id'] = doc.id
        products.append(product)
    return products


def update_product(product_id: str, data: dict) -> bool:
    """Actualiza un producto existente."""
    db = get_firestore_client()
    try:
        db.collection('products').document(product_id).update(data)
        return True
    except Exception as e:
        print(f"Error actualizando producto: {e}")
        return False


def delete_product(product_id: str) -> bool:
    """Elimina un producto."""
    db = get_firestore_client()
    try:
        db.collection('products').document(product_id).delete()
        return True
    except Exception as e:
        print(f"Error eliminando producto: {e}")
        return False


def get_inventory_stats() -> dict:
    """Obtiene estadísticas del inventario."""
    products = get_all_products()
    total_products = len(products)
    total_stock = sum(p.get('stock', 0) for p in products)
    total_value = sum(p.get('price', 0) * p.get('stock', 0) for p in products)
    low_stock = len([p for p in products if p.get('stock', 0) < 10])
    
    return {
        'total_products': total_products,
        'total_stock': total_stock,
        'total_value': round(total_value, 2),
        'low_stock_alerts': low_stock
    }


# Funciones de utilidad para Storage
def upload_file(file_data, filename: str, content_type: str = None) -> str:
    """Sube un archivo a Cloud Storage y retorna la URL pública."""
    bucket = get_storage_bucket()
    blob = bucket.blob(f"uploads/{filename}")
    
    if content_type:
        blob.upload_from_string(file_data, content_type=content_type)
    else:
        blob.upload_from_string(file_data)
    
    blob.make_public()
    return blob.public_url


def delete_file(filename: str) -> bool:
    """Elimina un archivo de Cloud Storage."""
    bucket = get_storage_bucket()
    try:
        blob = bucket.blob(f"uploads/{filename}")
        blob.delete()
        return True
    except Exception as e:
        print(f"Error eliminando archivo: {e}")
        return False
