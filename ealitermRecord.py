import csv
import time
import os
import sys
from datetime import datetime

# ==============================================================================
# CONFIGURACIÓN DE DIRECTORIOS Y RUTAS
# ==============================================================================
INPUT_DIR = "itemRecord"
OUTPUT_DIR = "extractedData"
MP_OUTPUT_DIR = "extractedMarketplaceItems"
LOGS_DIR = "logs"

INPUT_DAT = os.path.join(INPUT_DIR, "EALITEMR.DAT")
OUTPUT_PREFIX = os.path.join(OUTPUT_DIR, "catalogo_articulos_part")
MP_OUTPUT_PREFIX = os.path.join(MP_OUTPUT_DIR, "MarketplaceItems")

# ⚙️ PARÁMETROS CONFIGURABLES
MAX_RECORDS_PER_FILE = 1000000  # Límite de filas de Excel
BLOCK_SIZE = 512                
BLOCK_HEADER_SIZE = 4           
RECORD_SIZE = 164               
RECORDS_PER_BLOCK = 3           

# Variable global para el archivo de log
log_filename = ""

# ==============================================================================
# FUNCIONES DE LOG Y SISTEMA
# ==============================================================================
def setup_directories():
    global log_filename
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(MP_OUTPUT_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(LOGS_DIR, f"extraccion_{timestamp}.log")

def log_print(msg="", end="\n"):
    # Limpiamos la línea actual por si el contador en vivo estaba activo
    sys.stdout.write("\033[K") 
    print(msg, end=end, flush=True)
    if log_filename:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_filename, "a", encoding="utf-8") as f:
            clean_msg = msg.lstrip('\n') 
            f.write(f"[{timestamp}] {clean_msg}{end}")

def prompt_user(prompt_msg):
    print(prompt_msg, end="", flush=True)
    user_input = input().strip()
    if log_filename:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_filename, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {prompt_msg}{user_input}\n")
    return user_input

def obtener_configuracion_usuario():
    while True:
        val = prompt_user("Ingresa los registros a extraer (Recomendado < 100,000 para pruebas). ENTER para TODOS: ")
        
        if val == "":
            while True:
                conf = prompt_user("¿Seguro deseas ejecutar la extracción completa del archivo EALITEMR.DAT? (yes/no): ").lower()
                if conf == "yes":
                    return 0
                elif conf == "no":
                    return -1
        else:
            if not val.isdigit():
                log_print("⚠️ Dato ingresado inválido.")
            else:
                num = int(val)
                if num <= 0:
                    log_print("⚠️ Dato ingresado inválido.")
                else:
                    return num

# ==============================================================================
# FUNCIONES AUXILIARES DE DECODIFICACIÓN
# ==============================================================================
def desempaquetar_bcd(bytes_data):
    return str(bytes_data.hex().upper())

def limpiar_texto(bytes_data, encoding="latin-1"):
    try:
        texto = bytes_data.decode(encoding, errors="ignore")
        # Reemplazamos los nulos por vacíos para no cortar datos por accidente
        texto_limpio = texto.replace('\x00', '').strip()
        return str("".join(c for c in texto_limpio if c.isprintable()))
    except Exception:
        return ""

def limpiar_descripcion(bytes_data):
    """Elimina nulos al inicio y corta la basura al final."""
    try:
        data = bytes_data.lstrip(b'\x00')
        texto = data.decode('latin-1', errors='ignore')
        texto_limpio = texto.split('\x00')[0].strip()
        return "".join(c for c in texto_limpio if c.isprintable())
    except Exception:
        return ""

# Cabeceras CSV Principal
HEADERS = [
    "SKU", "SECCION_DEPTO", "PRECIO_VENTA", "DESCRIPCION_ARTICULO",
    "PRECIO_ABIERTO", "BLOQUEA_SKU", "CANASTA_NAVIDENA", "GARANTIA_EXTENDIDA", 
    "ETIQUETA_PRECIO", "BIG_TICKET_SOFTLINE", "DUTY_FREE", "VENTA_CRUZADA", "REQUIERE_PESO",
    "CODIGO_MARCA_NUM", "PROVEEDOR", "GRUPO_ARTICULOS", "GENERICO_PRODUCTO",
    "UNIDAD_MEDIDA", "PROMO_LETRA_1", "PROMO_LETRA_2", "PROMO_LETRA_3", 
    "PROMO_LETRA_4", "PROMO_LETRA_5", "IMPUESTO_1", "IMPUESTO_2", 
    "IMPUESTO_3", "IMPUESTO_4", "IMPUESTO_5", "IMPUESTO_6",
    "MARCA_ALFANUMERICA", "PROYECTOS_CARE", "NOMBRE_MARCA"
]

# Cabeceras CSV Marketplace
MP_HEADERS = ["SKU", "PRECIO_VENTA", "VALOR_DUTYFREE"]

# ==============================================================================
# PROCESO PRINCIPAL DE EXTRACCIÓN
# ==============================================================================
def extraer_catalogo_definitivo(max_total_records):
    if not os.path.exists(INPUT_DAT):
        log_print(f"\n❌ Error: No se encontró el archivo '{INPUT_DAT}'.")
        return

    modo_txt = f"🧪 PRUEBA ({max_total_records:,} registros)" if max_total_records > 0 else "🚀 COMPLETO (Sin límite)"

    log_print("==================================================================")
    log_print(f"Iniciando extracción masiva desde '{INPUT_DAT}'")
    log_print(f"📌 Modo de ejecución: {modo_txt}")
    log_print("==================================================================")

    # Variables de control
    part_number = 1
    total_valid_records = 0
    records_in_current_file = 0
    
    mp_part_number = 1
    total_mp_records = 0
    mp_records_in_current_file = 0
    
    blocks_scanned = 0
    start_time = time.time()
    part_start_time = time.time()

    timestamp_file = datetime.now().strftime("%Y%m%d_%H%M%S")
    current_csv_filename = f"{OUTPUT_PREFIX}_{part_number}.csv"
    current_mp_filename = f"{MP_OUTPUT_PREFIX}-{timestamp_file}_part_{mp_part_number}.csv"
    
    try:
        f_out = open(current_csv_filename, "w", newline="", encoding="utf-8-sig")
        mp_f_out = open(current_mp_filename, "w", newline="", encoding="utf-8-sig")
    except PermissionError:
        log_print("\n❌ ERROR: Uno de los archivos CSV de destino está abierto en Excel. Ciérralos primero.")
        return

    writer = csv.writer(f_out, quoting=csv.QUOTE_ALL)
    writer.writerow(HEADERS)
    
    mp_writer = csv.writer(mp_f_out, quoting=csv.QUOTE_ALL)
    mp_writer.writerow(MP_HEADERS)
    
    log_print(f"📄 Generando CSV Principal: '{current_csv_filename}'...")
    log_print(f"🛒 Generando CSV Marketplace: '{current_mp_filename}'...\n")

    alcanzo_limite = False

    try:
        with open(INPUT_DAT, "rb") as f_in:
            f_in.seek(BLOCK_SIZE, os.SEEK_SET)

            while True:
                bloque = f_in.read(BLOCK_SIZE)
                if not bloque or len(bloque) < BLOCK_SIZE:
                    break
                
                blocks_scanned += 1
                
                # CONTADOR EN VIVO (Se actualiza cada 5,000 bloques para máxima fluidez)
                if blocks_scanned % 5000 == 0:
                    sys.stdout.write(f"\r⏳ Escaneando: {blocks_scanned:,} bloques | Catálogo: {total_valid_records:,} | Marketplace: {total_mp_records:,} ")
                    sys.stdout.flush()

                for i in range(RECORDS_PER_BLOCK):
                    inicio = BLOCK_HEADER_SIZE + (i * RECORD_SIZE)
                    fin = inicio + RECORD_SIZE
                    registro = bloque[inicio:fin]

                    if registro[0:11] == b'\x00' * 11:
                        continue

                    try:
                        # ⚡ FILTRO SEGURO: Verificamos si la descripción está vacía omitiendo nulos
                        desc_bytes = registro[23:53].lstrip(b'\x00')
                        if not desc_bytes or desc_bytes[0] < 32:
                            continue

                        descripcion = limpiar_descripcion(registro[23:53])

                        sku_raw = desempaquetar_bcd(registro[0:11]).lstrip('0')
                        sku = sku_raw if sku_raw else "0"

                        # COORDENADAS ORIGINALES RESTAURADAS (15:17 para seccion, 18:23 para precio)
                        seccion = desempaquetar_bcd(registro[14:16])
                        precio_raw = desempaquetar_bcd(registro[18:23])
                        precio = f"{int(precio_raw) / 100:.2f}" if precio_raw.isdigit() else "0.00"
                        
                        # --- NUEVAS BANDERAS COMERCIALES ---
                        etiqueta_precio    = limpiar_texto(registro[46:48])
                        precio_abierto     = limpiar_texto(registro[54:56])
                        bloquea_sku        = limpiar_texto(registro[56:58])
                        canasta_navidena   = limpiar_texto(registro[58:60])
                        garantia_extendida = limpiar_texto(registro[60:62])
                        big_ticket         = limpiar_texto(registro[62:64])
                        venta_cruzada      = limpiar_texto(registro[64:66])
                        requiere_peso      = limpiar_texto(registro[66:68])
                        duty_free          = limpiar_texto(registro[76:77]) 
                        
                        # --- CAMPOS RESTANTES ---
                        marca_num = desempaquetar_bcd(registro[77:79])
                        proveedor = desempaquetar_bcd(registro[79:84])
                        grupo_arts = desempaquetar_bcd(registro[84:87])
                        generico_sku = desempaquetar_bcd(registro[87:92])
                        unidad_medida = limpiar_texto(registro[92:95])
                        promo_l1 = limpiar_texto(registro[95:96])
                        promo_l2 = limpiar_texto(registro[96:97])
                        promo_l3 = limpiar_texto(registro[97:98])
                        promo_l4 = limpiar_texto(registro[98:99])
                        promo_l5 = limpiar_texto(registro[99:100])
                        impuestos = [f"{b:02X}" for b in registro[100:106]]
                        marca_alfanumerica = limpiar_texto(registro[106:110])
                        proyectos_care = limpiar_texto(registro[110:113])            
                        nombre_marca = limpiar_texto(registro[126:163]).lstrip('0')  

                        # 1. ESCRITURA EN CSV PRINCIPAL
                        fila = [
                            str(sku), str(seccion), str(precio), str(descripcion),
                            str(precio_abierto), str(bloquea_sku), str(canasta_navidena), str(garantia_extendida),
                            str(etiqueta_precio), str(big_ticket), str(duty_free), str(venta_cruzada), str(requiere_peso),
                            str(marca_num), str(proveedor), str(grupo_arts), str(generico_sku),
                            str(unidad_medida), str(promo_l1), str(promo_l2), str(promo_l3),
                            str(promo_l4), str(promo_l5), str(impuestos[0]), str(impuestos[1]),
                            str(impuestos[2]), str(impuestos[3]), str(impuestos[4]), str(impuestos[5]),
                            str(marca_alfanumerica), str(proyectos_care), str(nombre_marca)
                        ]
                        writer.writerow(fila)
                        records_in_current_file += 1
                        total_valid_records += 1

                        # 2. ESCRITURA EN CSV MARKETPLACE (Blindado contra variaciones de espacios/ceros)
                        precio_seguro = precio.strip()
                        duty_free_seguro = duty_free.strip()
                        
                        # Atrapa tanto 0.01 como 1.00 en caso de variaciones de BCD
                        if precio_seguro in ["0.01", "1.00"] and duty_free_seguro == "3":
                            mp_fila = [str(sku), str(precio_seguro), str(duty_free_seguro)]
                            mp_writer.writerow(mp_fila)
                            mp_records_in_current_file += 1
                            total_mp_records += 1
                            
                            # Rotación de lote Marketplace
                            if mp_records_in_current_file >= MAX_RECORDS_PER_FILE:
                                mp_f_out.close()
                                log_print(f"\n✅ Parte {mp_part_number} de Marketplace finalizada.")
                                mp_part_number += 1
                                mp_records_in_current_file = 0
                                
                                current_mp_filename = f"{MP_OUTPUT_PREFIX}-{timestamp_file}_part_{mp_part_number}.csv"
                                mp_f_out = open(current_mp_filename, "w", newline="", encoding="utf-8-sig")
                                mp_writer = csv.writer(mp_f_out, quoting=csv.QUOTE_ALL)
                                mp_writer.writerow(MP_HEADERS)

                        # Límite Total de Extracción
                        if max_total_records > 0 and total_valid_records >= max_total_records:
                            alcanzo_limite = True
                            break

                        # Rotación de lote Principal
                        if records_in_current_file >= MAX_RECORDS_PER_FILE:
                            f_out.close()
                            elapsed_part = time.time() - part_start_time
                            log_print(f"\n✅ Parte {part_number} Principal finalizada ({records_in_current_file:,} registros en {elapsed_part:.1f}s)")
                            
                            part_number += 1
                            records_in_current_file = 0
                            part_start_time = time.time()

                            current_csv_filename = f"{OUTPUT_PREFIX}_{part_number}.csv"
                            f_out = open(current_csv_filename, "w", newline="", encoding="utf-8-sig")
                            writer = csv.writer(f_out, quoting=csv.QUOTE_ALL)
                            writer.writerow(HEADERS)

                    except Exception:
                        continue

                if alcanzo_limite:
                    break

    except Exception as e:
        log_print(f"\n❌ Error durante la lectura del archivo .DAT: {e}")

    # Cierre final de archivos
    if 'f_out' in locals() and not f_out.closed: f_out.close()
    if 'mp_f_out' in locals() and not mp_f_out.closed: mp_f_out.close()

    # Resumen Final
    total_time = time.time() - start_time
    minutos = int(total_time // 60)
    segundos = total_time % 60

    log_print("\n\n==================================================================")
    if alcanzo_limite:
        log_print(f"🛑 PRUEBA COMPLETA (Límite alcanzado)")
    else:
        log_print("🎉 EXTRACCIÓN COMPLETA FINALIZADA CON ÉXITO")
    log_print(f"📊 Total catálogo extraído  : {total_valid_records:,} registros")
    log_print(f"🛒 Total ítems Marketplace : {total_mp_records:,} registros")
    log_print(f"⏱️ Tiempo de ejecución     : {minutos} minutos y {segundos:.2f} segundos")
    log_print("==================================================================")


# ==============================================================================
# PUNTO DE ENTRADA
# ==============================================================================
if __name__ == "__main__":
    setup_directories()
    try:
        max_recs = obtener_configuracion_usuario()
        if max_recs != -1:
            extraer_catalogo_definitivo(max_recs)
        else:
            log_print("\n🛑 Proceso cancelado por el usuario.")
            
    except KeyboardInterrupt:
        log_print("\n\n⚠️ Proceso detenido manualmente por el usuario (Ctrl + C).")
    except Exception as e:
        log_print(f"\n❌ Ocurrió un error inesperado: {e}")