# Sistema de Inventario - Flask + Firebase

Sistema de inventario modular con chat IA, integración con Mercado Pago y visualización de datos.

## Requisitos

- Python 3.9+
- Cuenta de Firebase con Firestore y Storage habilitados
- Cuenta de Mercado Pago (opcional)

## Instalación

```bash
# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales
```

## Configuración de Firebase

1. Ir a [Firebase Console](https://console.firebase.google.com)
2. Crear proyecto o usar uno existente
3. Ir a Configuración > Cuentas de servicio
4. Generar nueva clave privada
5. Guardar como `serviceAccountKey.json` en la raíz del proyecto
6. Habilitar Firestore y Storage

## Configuración de Mercado Pago

1. Ir a [Mercado Pago Developers](https://www.mercadopago.com.mx/developers)
2. Crear aplicación
3. Copiar Access Token y Public Key
4. Agregar al archivo `.env`
5. Reemplazar `YOUR_PUBLIC_KEY` en `index.html`

## Ejecución

```bash
# Desarrollo
python app.py

# Producción
gunicorn app:app -b 0.0.0.0:5000
```

## Estructura

```
inventory_system/
├── app.py                 # Aplicación Flask principal
├── firebase_config.py     # Configuración de Firebase
├── services/
│   └── ai_handler.py      # Procesador de IA para productos
├── templates/
│   ├── index.html         # Dashboard principal
│   └── payment_result.html
├── requirements.txt
└── .env.example
```

## API Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/` | Dashboard principal |
| GET | `/api/stats` | Estadísticas del inventario |
| GET | `/api/products` | Lista de productos |
| POST | `/api/products` | Agregar producto |
| PUT | `/api/products/<id>` | Actualizar producto |
| DELETE | `/api/products/<id>` | Eliminar producto |
| POST | `/chat` | Enviar mensaje al chat IA |
| POST | `/upload` | Subir archivo (CSV/JSON) |
| POST | `/api/payment/create` | Crear preferencia de pago |
