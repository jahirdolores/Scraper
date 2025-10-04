# Farmacia San Pablo Scraper

Este script automatiza la extracción de información de productos y precios desde el sitio web de Farmacia San Pablo utilizando códigos UPC (Universal Product Code).

## 📋 Descripción

El scraper utiliza Playwright para simular un navegador web y acceder a la API de Farmacia San Pablo para obtener:
- Precios regulares de productos
- Precios con promociones (cuando apliquen)
- Nombres de productos
- Información de disponibilidad

## 🚀 Características

- **Búsqueda por UPC**: Busca productos utilizando códigos UPC específicos
- **Detección de promociones**: Identifica automáticamente cuando un producto tiene descuento
- **Exportación CSV**: Guarda los resultados en formato CSV para análisis posterior
- **Manejo de errores**: Continúa procesando aunque algunos productos fallen
- **Sesión persistente**: Mantiene el estado del carrito durante toda la ejecución

## 📦 Instalación

### Prerrequisitos

- Python 3.7 o superior
- pip (gestor de paquetes de Python)

### Pasos de instalación

1. **Clona o descarga el repositorio**:
   ```bash
   git clone <url-del-repositorio>
   cd fsp-scraper
   ```

2. **Instala las dependencias de Python**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Instala los navegadores de Playwright**:
   ```bash
   playwright install chromium
   ```

## 📁 Estructura del proyecto

```
fsp-scraper/
├── app.py                 # Script principal del scraper
├── requirements.txt       # Dependencias de Python
├── upc_list.json         # Lista de códigos UPC a procesar
├── salida.csv            # Archivo de salida con los resultados
├── user_data_cart/       # Datos de sesión del navegador
└── README.md             # Este archivo
```

## 🔧 Configuración

### Archivo de códigos UPC

Crea o modifica el archivo `upc_list.json` con los códigos UPC que deseas procesar:

```json
{
  "_comment": "Lista de códigos UPC para procesar",
  "upcs": [
    "354312425403",
    "7508006101699", 
    "7501098610193",
    "7508006102696",
    "7503003134084"
  ]
}
```

## 🎯 Uso

### Uso básico

```bash
python app.py
```

### Opciones avanzadas

```bash
# Ejecutar con interfaz gráfica del navegador (modo debug)
python app.py --headed

# Especificar archivo de UPCs personalizado
python app.py --upcs=mi_lista_upcs.json

# Especificar archivo de salida personalizado
python app.py --out=resultados.csv

# Combinar opciones
python app.py --headed --upcs=productos.json --out=precios_2024.csv
```

### Parámetros disponibles

- `--headed`: Ejecuta el navegador en modo visible (útil para debugging)
- `--upcs=<archivo>`: Especifica el archivo JSON con los códigos UPC
- `--out=<archivo>`: Especifica el nombre del archivo CSV de salida

## 📊 Formato de salida

El script genera un archivo CSV con las siguientes columnas:

| Columna | Descripción |
|---------|-------------|
| UPC | Código UPC del producto |
| Precio sin promoción | Precio regular del producto |
| Precio con promoción | Precio con descuento (si aplica) |
| Nombre del producto | Nombre completo del producto |
| Fecha Scrapping | Fecha y hora de la extracción |

### Ejemplo de salida

```csv
UPC,Precio sin promoción,Precio con promoción,Nombre del producto,Fecha Scrapping
354312425403,45.00,,Derman Talco Desodorante para Pies y Calzado,2025-10-03 21:54:41
7508006101699,165.00,,Gabapentina 300 MG,2025-10-03 21:54:43
7501098610193,415.00,311.00,Esomeprazol 40 MG,2025-10-03 21:54:44
```

## ⚙️ Funcionamiento técnico

1. **Inicialización**: El script crea un contexto de navegador persistente usando Playwright
2. **Búsqueda**: Para cada UPC, busca productos coincidentes en la API de Farmacia San Pablo
3. **Validación**: Verifica que el producto encontrado coincida con el UPC especificado
4. **Carrito**: Agrega el producto a un carrito anónimo para obtener precios actualizados
5. **Extracción**: Obtiene precios regulares y promocionales del carrito
6. **Limpieza**: Remueve el producto del carrito para procesar el siguiente
7. **Exportación**: Guarda todos los resultados en el archivo CSV

## 🛠️ Solución de problemas

### Error: "No se pudo crear carrito"
- Verifica tu conexión a internet
- Asegúrate de que el sitio de Farmacia San Pablo esté disponible

### Error: "No existe upc_list.json"
- Crea el archivo `upc_list.json` con el formato correcto
- Verifica que el archivo esté en el directorio del script

### Productos no encontrados
- Verifica que los códigos UPC sean correctos
- Algunos productos pueden no estar disponibles en el catálogo

### Problemas de instalación de Playwright
```bash
# Reinstalar navegadores
playwright install --force chromium

# Verificar instalación
playwright --version
```

## 📝 Dependencias

- **playwright**: Framework para automatización de navegadores web
- **playwright-stealth**: Plugin para evitar detección de automatización

## ⚠️ Consideraciones importantes

- **Uso responsable**: Este script está diseñado para uso personal y educativo
- **Respeto a robots.txt**: El script respeta las políticas del sitio web
- **Rate limiting**: Incluye delays automáticos para evitar sobrecargar el servidor
- **Datos temporales**: Los precios pueden cambiar frecuentemente

## 📄 Licencia

Este proyecto es de código abierto. Úsalo responsablemente y respeta los términos de servicio del sitio web objetivo.

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## 📞 Soporte

Si encuentras problemas o tienes preguntas:
1. Revisa la sección de solución de problemas
2. Verifica que todas las dependencias estén instaladas correctamente
3. Asegúrate de tener una conexión estable a internet
