# 🔍 Generador de URLs de Perfiles - Infobae

Aplicación Streamlit para buscar perfiles de medios de comunicación y generar URLs de Google Profile usando la API de Knowledge Graph.

## ✨ Características

- **Búsqueda inteligente**: Encuentra perfiles de medios usando múltiples estrategias de búsqueda
- **Interfaz moderna**: Diseño limpio y profesional optimizado para Infobae
- **Historial de búsquedas**: Seguimiento de consultas realizadas
- **Múltiples formatos**: Soporte para diferentes tipos de entidades
- **Exportación de URLs**: Genera URLs de perfiles públicos de Google

## 🚀 Instalación y Configuración

### 1. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 2. Configurar API Key
La API Key de Google Knowledge Graph ya está configurada en `.streamlit/secrets.toml`

### 3. Ejecutar la aplicación
```bash
streamlit run app.py
```

La aplicación estará disponible en: `http://localhost:8501`

## 📱 Uso

1. **Ingresar URL**: Introduce la URL del medio de comunicación
2. **Configurar búsqueda**: Ajusta idioma, límites y tipos de entidad
3. **Buscar**: Presiona el botón "Buscar" para encontrar el perfil
4. **Obtener URL**: Copia la URL generada del perfil público

### Ejemplos de URLs válidas:
- `https://www.infobae.com`
- `https://www.clarin.com`
- `https://www.lanacion.com.ar`
- `cnn.com`
- `bbc.com`

## 🔧 Configuración Avanzada

### Tipos de entidad recomendados para medios:
- `NewsMediaOrganization`: Organizaciones de noticias
- `Organization`: Organizaciones generales
- `Corporation`: Corporaciones
- `Brand`: Marcas

### Idiomas soportados:
- `es`: Español
- `en`: Inglés
- `pt`: Portugués
- `fr`: Francés
- `de`: Alemán
- `it`: Italiano

## 🛠️ Estructura del Proyecto

```
search_profile_id/
├── app.py                 # Aplicación principal
├── requirements.txt       # Dependencias de Python
├── .streamlit/
│   └── secrets.toml      # Configuración de API Key
└── README.md             # Esta documentación
```

## 📊 API de Knowledge Graph

Esta aplicación utiliza la API de Google Knowledge Graph para:
- Buscar entidades relacionadas con medios
- Obtener información verificada de organizaciones
- Generar identificadores únicos para perfiles

## ⚡ Solución de Problemas

### No se encuentran resultados:
1. Cambiar idioma a "en" (inglés)
2. Agregar "WebSite" en tipos de entidad
3. Usar la URL principal del sitio
4. Verificar que el medio tenga presencia en Knowledge Graph

### Error de API:
- Verificar que la API Key sea válida
- Confirmar que la API esté habilitada en Google Cloud Console
- Revisar límites de cuota

## 📝 Créditos

Desarrollado para **Infobae** - Herramienta para búsqueda y generación de URLs de perfiles de medios.
