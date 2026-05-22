import os
import csv
import time
import json
import requests
from dotenv import load_dotenv

# Cargar variables de entorno (con override para evitar almacenamiento en caché de la terminal)
load_dotenv(override=True)


# Configuración de URLs y Archivo
API_URL = "https://api.wallapop.com/api/v3/catalog-management/search"
CSV_FILENAME = "productos_wallapop.csv"

# Recuperar variables desde el archivo .env
token = os.getenv("WALLAPOP_TOKEN")
user_agent = os.getenv("WALLAPOP_USER_AGENT")
device_id = os.getenv("WALLAPOP_DEVICE_ID")
app_version = os.getenv("WALLAPOP_APP_VERSION")
mpid = os.getenv("WALLAPOP_MPID")
tracking_user_id = os.getenv("WALLAPOP_TRACKING_USER_ID")

if not token:
    print("[ERROR] No se encontró el token WALLAPOP_TOKEN en el archivo .env.")
    print("Por favor, asegúrate de configurarlo correctamente.")
    exit(1)

# Construir headers exactamente como los capturados en el navegador
headers = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "es,es-ES;q=0.9",
    "Authorization": token,
    "Connection": "keep-alive",
    "Content-Type": "application/json",
    "DeviceOS": "0",
    "Host": "api.wallapop.com",
    "MPID": mpid if mpid else "5250087915550849238",
    "Origin": "https://es.wallapop.com",
    "Referer": "https://es.wallapop.com/",
    "User-Agent": user_agent if user_agent else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
    "X-AppVersion": app_version if app_version else "821540",
    "X-DeviceID": device_id if device_id else "5965c157-5dce-4fa3-a58d-b4de3f056ca0",
    "X-DeviceOS": "0",
    "trackingUserId": tracking_user_id if tracking_user_id else "5250087915550849238"
}

# Payload base para la búsqueda de repuestos
payload = {
    "filter": {
        "status": "active",
        "type": "CARPARTS"
    },
    "sort": {
        "property": "publish_date",
        "order": "desc"
    }
}

def fetch_page(since=None):
    """Realiza una petición POST al endpoint de búsqueda y devuelve los datos de la página."""
    current_payload = payload.copy()
    if since:
        current_payload["since"] = since

    try:
        response = requests.post(API_URL, headers=headers, json=current_payload, timeout=15)
        
        if response.status_code in (200, 202):
            return response.json(), None
        elif response.status_code == 401:
            return None, "El token de autorización (Bearer Token) ha expirado. Por favor, copia uno nuevo desde tu navegador."
        else:
            return None, f"Error del servidor (Código {response.status_code}): {response.text}"
            
    except requests.exceptions.RequestException as e:
        return None, f"Error de red: {str(e)}"

def process_item(item):
    """Extrae y formatea los campos requeridos de un producto."""
    # Extraer campos directos
    item_id = item.get("id", "")
    title = item.get("title", "")
    description = item.get("description", "")
    
    # Formatear el precio
    price_info = item.get("price", {})
    amount = price_info.get("amount", "")
    currency = price_info.get("currency", "EUR")
    price_str = f"{amount} {currency}" if amount else ""
    
    # Formatear la URL de detalle
    slug = item.get("slug", "")
    detail_url = f"https://es.wallapop.com/item/{slug}" if slug else ""
    
    # Extraer la URL de la imagen
    image_url = ""
    images = item.get("images", [])
    if images and len(images) > 0:
        urls = images[0].get("urls", {})
        # Buscar en orden de resolución descendente
        image_url = urls.get("big") or urls.get("medium") or urls.get("original") or urls.get("small") or ""

    return [item_id, title, price_str, description, detail_url, image_url]

CHECKPOINT_FILENAME = "checkpoint.json"

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILENAME):
        try:
            with open(CHECKPOINT_FILENAME, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None

def save_checkpoint(since_token, page_number, total_extracted):
    try:
        with open(CHECKPOINT_FILENAME, "w", encoding="utf-8") as f:
            json.dump({
                "since_token": since_token,
                "page_number": page_number,
                "total_extracted": total_extracted
            }, f, indent=4)
    except Exception as e:
        print(f"\n[WARNING] No se pudo guardar el punto de control: {e}")

def delete_checkpoint():
    if os.path.exists(CHECKPOINT_FILENAME):
        try:
            os.remove(CHECKPOINT_FILENAME)
        except Exception:
            pass

def main():
    print("=" * 60)
    print("INICIANDO EXTRACTOR DE PRODUCTOS DE WALLAPOP")
    print("=" * 60)
    
    # Comprobar si existe un punto de control previo
    checkpoint = load_checkpoint()
    
    resume = False
    since_token = None
    page_number = 1
    total_extracted = 0
    
    if checkpoint and os.path.exists(CSV_FILENAME):
        resume = True
        since_token = checkpoint.get("since_token")
        page_number = checkpoint.get("page_number", 1)
        total_extracted = checkpoint.get("total_extracted", 0)
        print(f"[INFO] Punto de control detectado. Reanudando desde Página {page_number}")
        print(f"[INFO] Productos ya extraídos en ejecuciones previas: {total_extracted}")
    else:
        print("[INFO] Iniciando extracción limpia desde la página 1...")
        delete_checkpoint()  # Asegurarse de limpiar cualquier checkpoint huérfano

    # Determinar modo de apertura: "a" para reanudar, "w" para limpio
    mode = "a" if resume else "w"
    
    # Abrir el archivo CSV con manejo de excepciones por si está bloqueado por otro programa (como Excel)
    try:
        file = open(CSV_FILENAME, mode=mode, newline="", encoding="utf-8-sig")
    except PermissionError:
        print("\n" + "=" * 60)
        print(f"[ERROR] Permiso denegado al abrir el archivo '{CSV_FILENAME}'.")
        print("Esto suele ocurrir si tienes el archivo CSV abierto en Microsoft Excel")
        print("o en algún otro programa que lo mantiene bloqueado.")
        print("Por favor, CIERRA el archivo en Excel o en el otro programa y vuelve a ejecutar el script.")
        print("=" * 60)
        return
        
    with file:
        writer = csv.writer(file, delimiter=";")
        
        # Escribir cabeceras solo si iniciamos limpio
        if not resume:
            writer.writerow(["ID", "Título", "Precio", "Descripción", "URL de Detalle", "URL de Imagen"])
        
        has_more = True
        
        while has_more:
            print(f"\n[INFO] Consultando página {page_number}...", end="", flush=True)
            data, error = fetch_page(since_token)
            
            if error:
                print(f"\n[ERROR] {error}")
                # Guardar el punto de control actual para poder reanudar luego
                save_checkpoint(since_token, page_number, total_extracted)
                break
            
            # Procesar datos obtenidos
            products = data.get("data", [])
            meta = data.get("meta", {})
            next_token = meta.get("next")
            total_items_meta = meta.get("total", {}).get("value", "Desconocido")
            
            num_products = len(products)
            print(f" OK. Recibidos {num_products} productos.")
            
            if num_products == 0:
                print("[INFO] No se recibieron más productos. Finalizando ciclo.")
                delete_checkpoint()
                break
                
            # Procesar y escribir productos en el CSV
            for item in products:
                processed_row = process_item(item)
                writer.writerow(processed_row)
                total_extracted += 1
                
            print(f"[PROGRESS] Página {page_number} escrita. Total acumulado: {total_extracted} de {total_items_meta}")
            
            # Verificar si hay más páginas
            if next_token and next_token != since_token:
                since_token = next_token
                page_number += 1
                # Guardar punto de control para la siguiente página
                save_checkpoint(since_token, page_number, total_extracted)
                
                # Añadir un delay respetuoso para evitar baneos/bloqueos
                delay = 2.0
                time.sleep(delay)
            else:
                print("\n[INFO] No hay más páginas disponibles.")
                delete_checkpoint()
                has_more = False
                
    print("\n" + "=" * 60)
    print(f"EXTRACCIÓN FINALIZADA CON ÉXITO")
    print(f"Archivo guardado: {os.path.abspath(CSV_FILENAME)}")
    print(f"Total de productos extraídos: {total_extracted}")
    print("=" * 60)

if __name__ == "__main__":
    main()
