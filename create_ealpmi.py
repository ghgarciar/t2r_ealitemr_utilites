import os, sys, time, re, datetime
import config
from utils_logger import log_print

def empaquetar_sku_bcd(linea_texto):
    """
    Sanitiza el SKU, ajusta a longitud par y lo empaqueta en BCD 
    dentro de un arreglo de 11 bytes con padding 0x00 a la izquierda.
    """
    sku_limpio = re.sub(r'\D', '', linea_texto)
    if not sku_limpio:
        return None, None
    
    sku_par = sku_limpio if len(sku_limpio) % 2 == 0 else '0' + sku_limpio
    
    bcd_bytes = bytes.fromhex(sku_par)
    if len(bcd_bytes) > 11:
        return None, None
        
    padding_bytes = b'\x00' * (11 - len(bcd_bytes))
    return sku_limpio, padding_bytes + bcd_bytes

def construir_encabezado():
    """
    Genera el encabezado de 43 bytes + CRLF con fecha dinámica (YY MM DD en hex).
    """
    id_terminal = b"3064209ZRTINB012_IBM"          # 20 bytes
    espacios = b" " * 17                            # 17 bytes
    
    ahora = datetime.datetime.now()
    yy = int(ahora.strftime("%y"))
    mm = ahora.month
    dd = ahora.day
    control_fecha = bytes([yy, mm, dd, 0x00, 0x01, 0x00]) # 6 bytes
    
    crlf = b"\r\n"                                 # 2 bytes
    return id_terminal + espacios + control_fecha + crlf

def generar_archivo_ealpmi():
    input_path = os.path.join(config.DIR_SKUS_EALPMI, config.FILE_SKUS_EALPMI)
    output_dir = config.DIR_CREATE_EALPMI
    chunk_size = getattr(config, 'EALPMI_CHUNK_SIZE', 100000)
    base_filename = getattr(config, 'FILE_OUT_BASE', 'EALPMI')
    
    if not os.path.exists(input_path):
        log_print(f"\n❌ Error: No se encontró el archivo de SKUs en '{input_path}'.")
        return
        
    os.makedirs(output_dir, exist_ok=True)
    
    log_print("==================================================================")
    log_print("🛠️ MODO CONSTRUCCIÓN: GENERADOR MULTI-LOTE EALPMI")
    log_print(f"📁 Origen: {input_path}")
    log_print(f"📁 Directorio Destino: {output_dir}")
    log_print(f"⚙️ Tamaño máximo por lote: {chunk_size:,} registros")
    log_print("==================================================================")
    
    start_time_global = time.time()
    
    # 1. Cargar y sanitizar SKUs evitando duplicados
    skus_unicos = []
    skus_set = set()
    
    with open(input_path, "r", encoding="utf-8") as f:
        for linea in f:
            sku_str, sku_bytes = empaquetar_sku_bcd(linea)
            if sku_str and sku_str not in skus_set:
                skus_set.add(sku_str)
                skus_unicos.append((sku_str, sku_bytes))
                
    total_articulos = len(skus_unicos)
    log_print(f"📋 SKUs únicos y válidos cargados: {total_articulos:,}")
    
    if total_articulos == 0:
        log_print("❌ El archivo skus.txt no contiene registros válidos.")
        return
        
    # Calcular cantidad de archivos necesarios
    total_archivos = (total_articulos + chunk_size - 1) // chunk_size
    log_print(f"📦 Total de archivos a generar: {total_archivos}")
    log_print("------------------------------------------------------------------")

    archivos_generados = []
    
    # 2. Generación iterativa de cada lote EALPMI<num>
    for indice_lote in range(total_archivos):
        numero_archivo = indice_lote + 1
        nombre_archivo = f"{base_filename}{numero_archivo}"
        ruta_archivo = os.path.join(output_dir, nombre_archivo)
        
        inicio_slice = indice_lote * chunk_size
        fin_slice = min(inicio_slice + chunk_size, total_articulos)
        lote_actual = skus_unicos[inicio_slice:fin_slice]
        
        start_time_lote = time.time()
        
        with open(ruta_archivo, "wb") as f_out:
            # Cabecera individual
            f_out.write(construir_encabezado())
            
            # Detalle del lote
            for sku_str, sku_bytes in lote_actual:
                f_out.write(b"D" + sku_bytes + b"\r\n")
                
            # Cierre de archivo individual
            f_out.write(b"E\r\n")
            
        duracion_lote = time.time() - start_time_lote
        peso_lote = os.path.getsize(ruta_archivo)
        archivos_generados.append(nombre_archivo)
        
        log_print(f"✔️ [{numero_archivo}/{total_archivos}] Archivo '{nombre_archivo}' generado: {len(lote_actual):,} SKUs | {peso_lote:,} bytes | {duracion_lote:.2f}s")
        
        # Log detallado por lote si la bandera está activa
        if getattr(config, 'LOG_DETALLADO_SKUS', False):
            log_print(f"   --- Detalle de registros en {nombre_archivo} ---")
            for sku_str, _ in lote_actual:
                log_print(f"      - {sku_str}")

    # 3. Resumen final del proceso
    total_time_global = time.time() - start_time_global
    minutos = int(total_time_global // 60)
    segundos = total_time_global % 60
    
    log_print("==================================================================")
    log_print(f"✅ PROCESO MULTI-LOTE FINALIZADO EN {minutos}m {segundos:.2f}s")
    log_print(f"📑 Archivos EALPMI generados: {len(archivos_generados)}")
    log_print(f"   Lista: {', '.join(archivos_generados)}")
    log_print(f"📊 Gran total de SKUs empacados: {total_articulos:,}")
    log_print(f"📁 Ubicación: {output_dir}")
    log_print("==================================================================")