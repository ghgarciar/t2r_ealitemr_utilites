import os
import sys
import time
import re
import logging
from logging.handlers import RotatingFileHandler
import config
from utils_logger import prompt_user
from utils_decoder import desempaquetar_bcd

def configurar_logger_sku():
    os.makedirs(config.DIR_LOGS, exist_ok=True)
    log_path = os.path.join(config.DIR_LOGS, config.LOG_BY_SKU_NAME)
    
    logger = logging.getLogger("EliminadorSKU")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    
    max_bytes = config.BY_SKU_LOG_MAX_MB * 1024 * 1024
    handler = RotatingFileHandler(
        log_path, 
        maxBytes=max_bytes, 
        backupCount=config.BY_SKU_LOG_BACKUPS, 
        encoding="utf-8"
    )
    formatter = logging.Formatter("[%(asctime)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger, log_path

def cargar_skus_objetivo():
    ruta_skus = os.path.join(config.DIR_SKUS, config.FILE_SKUS)
    if not os.path.exists(ruta_skus):
        print(f"\n❌ Error: No se encontró el archivo de SKUs en '{ruta_skus}'.")
        return None
        
    skus = set()
    with open(ruta_skus, "r", encoding="utf-8") as f:
        for linea in f:
            sku_limpio = re.sub(r'\D', '', linea.strip())
            if sku_limpio:
                skus.add(sku_limpio)
                
    return skus

def eliminar_articulos_por_sku():
    target_file = os.path.join(config.DIR_BY_SKU, config.FILE_DAT_MAIN)
    
    if not os.path.exists(target_file):
        print(f"\n❌ Error: No se encontró el archivo destino '{target_file}'.")
        return
        
    skus_objetivo = cargar_skus_objetivo()
    if skus_objetivo is None:
        return
        
    total_skus_buscar = len(skus_objetivo)
    if total_skus_buscar == 0:
        print("\n⚠️ El archivo skus.txt no contiene identificadores válidos.")
        return
        
    print("\n" + "="*70)
    print("🛠️ ELIMINACIÓN DE SKUs IN-PLACE CON REORDENAMIENTO DE SLOTS (SHIFT-LEFT)")
    print("="*70)
    print(f"📁 Archivo a modificar : {target_file}")
    print(f"📋 SKUs a eliminar     : {total_skus_buscar:,}")
    print(f"⚙️ Estructura bloque    : {config.BLOCK_SIZE} bytes | {config.RECORDS_PER_BLOCK} slots de {config.RECORD_SIZE} bytes")
    print("="*70)
    
    conf = prompt_user("¿Seguro que deseas proceder con la modificación in-place? (yes/no): ").lower()
    if conf != "yes":
        print("🛑 Operación cancelada por el usuario.")
        return

    logger, log_file_path = configurar_logger_sku()
    logger.info("INICIO DE PROCESO DE ELIMINACION CON COMPACTACION (OPCION 4)")
    logger.info(f"Target: {target_file} | SKUs a procesar: {total_skus_buscar:,}")
    
    start_time = time.time()
    bloques_escaneados = 0
    articulos_eliminados = 0
    bloques_modificados = 0
    bloques_reordenados = 0
    
    skus_encontrados = set()
    slot_vacio_bytes = b'\x00' * config.RECORD_SIZE
    
    with open(target_file, "r+b") as f:
        # Saltar cabecera general del archivo (Bloque 0)
        f.seek(config.BLOCK_SIZE)
        
        while True:
            block_start_pos = f.tell()
            bloque = f.read(config.BLOCK_SIZE)
            
            if len(bloque) < config.BLOCK_SIZE:
                break
                
            bloques_escaneados += 1
            
            if bloques_escaneados % 10000 == 0:
                sys.stdout.write(
                    f"\r⏳ Bloques: {bloques_escaneados:,} | "
                    f"Eliminados: {articulos_eliminados:,} | "
                    f"Reordenados: {bloques_reordenados:,} "
                )
                sys.stdout.flush()
                
            # Extraer slots del bloque
            slots_actuales = []
            for i in range(config.RECORDS_PER_BLOCK):
                ini = config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
                slots_actuales.append(bloque[ini:ini + config.RECORD_SIZE])
                
            slots_sobrevivientes = []
            eliminados_en_este_bloque = []
            
            for reg in slots_actuales:
                if reg[0:11] == b'\x00' * 11:
                    continue
                    
                sku_reg = desempaquetar_bcd(reg[0:11]).lstrip("0")
                
                if sku_reg in skus_objetivo:
                    articulos_eliminados += 1
                    eliminados_en_este_bloque.append(sku_reg)
                    skus_encontrados.add(sku_reg)
                else:
                    slots_sobrevivientes.append(reg)
                    
            # Compactar y escribir si hubo coincidencias en este bloque
            if eliminados_en_este_bloque:
                bloques_modificados += 1
                
                # Validar si hubo desplazamiento hacia la izquierda
                hubo_shift = False
                for pos_original, reg_sobreviviente in enumerate(slots_actuales):
                    if reg_sobreviviente[0:11] != b'\x00' * 11 and reg_sobreviviente in slots_sobrevivientes:
                        nueva_pos = slots_sobrevivientes.index(reg_sobreviviente)
                        if nueva_pos < pos_original:
                            hubo_shift = True
                            break
                            
                if hubo_shift:
                    bloques_reordenados += 1
                
                while len(slots_sobrevivientes) < config.RECORDS_PER_BLOCK:
                    slots_sobrevivientes.append(slot_vacio_bytes)
                    
                cabecera_bloque = bloque[0:config.BLOCK_HEADER_SIZE]
                remanente_bloque = bloque[config.BLOCK_HEADER_SIZE + (config.RECORDS_PER_BLOCK * config.RECORD_SIZE):config.BLOCK_SIZE]
                
                nuevo_bloque = cabecera_bloque + b"".join(slots_sobrevivientes) + remanente_bloque
                
                f.seek(block_start_pos)
                f.write(nuevo_bloque)
                f.seek(block_start_pos + config.BLOCK_SIZE)
                
                logger.info(
                    f"Bloque {bloques_escaneados:,} (Offset 0x{block_start_pos:08X}) | "
                    f"SKUs Eliminados: {', '.join(eliminados_en_este_bloque)} | "
                    f"Reordenado (Shift-Left): {'SÍ' if hubo_shift else 'NO'}"
                )

    sys.stdout.write("\033[K\r")
    sys.stdout.flush()
    
    total_time = time.time() - start_time
    minutos = int(total_time // 60)
    segundos = total_time % 60
    
    # Cálculo de SKUs no eliminados
    skus_no_encontrados = sorted(list(skus_objetivo - skus_encontrados))
    total_no_encontrados = len(skus_no_encontrados)
    
    # Registro de estadísticas en bitácora
    logger.info("FIN DEL PROCESO DE ELIMINACION")
    logger.info(
        f"Bloques analizados: {bloques_escaneados:,} | "
        f"Artículos eliminados: {articulos_eliminados:,} | "
        f"Artículos NO eliminados: {total_no_encontrados:,} | "
        f"Bloques modificados: {bloques_modificados:,} | "
        f"Bloques reordenados: {bloques_reordenados:,} | "
        f"Duración: {minutos}m {segundos:.2f}s"
    )
    
    # Registro de SKUs no encontrados condicionado por bandera en log
    if total_no_encontrados > 0:
        if getattr(config, 'LOG_DETALLADO_SKUS', False):
            logger.warning(f"--- DETALLE DE SKUs NO ENCONTRADOS ({total_no_encontrados:,}) ---")
            for sku_ne in skus_no_encontrados:
                logger.warning(f"   [NO ENCONTRADO] SKU: {sku_ne}")
            logger.warning("-----------------------------------------------------------------")
    else:
        logger.info("Todos los SKUs del archivo skus.txt fueron encontrados y eliminados.")
    
    # Salida en consola limpia con formato exacto solicitado
    print("\n✅ PROCESO DE ELIMINACIÓN CONCLUIDO")
    print(f"⏱️ Tiempo total de ejecución : {minutos}m {segundos:.2f}s")
    print(f"🧱 Bloques totales analizados: {bloques_escaneados:,}")
    print(f"❌ Artículos NO eliminados   : {total_no_encontrados:,}")
    print(f"🗑️ Artículos eliminados      : {articulos_eliminados:,}")
    print(f"📦 Bloques modificados       : {bloques_modificados:,}")
    print(f"🔄 Bloques con reordenamiento: {bloques_reordenados:,}")
    print(f"📄 Bitácora detallada        : {log_file_path}")
    print("="*70)