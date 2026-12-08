import os
import sys
import time
import logging
from logging.handlers import RotatingFileHandler
import config

def configurar_logger_comparador():
    os.makedirs(config.DIR_LOGS, exist_ok=True)
    log_path = os.path.join(config.DIR_LOGS, config.LOG_COMPARE_NAME)
    
    logger = logging.getLogger("ComparadorEALITEMR")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    
    max_bytes = config.COMPARE_LOG_MAX_MB * 1024 * 1024
    handler = RotatingFileHandler(
        log_path, 
        maxBytes=max_bytes, 
        backupCount=config.COMPARE_LOG_BACKUPS, 
        encoding="utf-8"
    )
    formatter = logging.Formatter("[%(asctime)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger, log_path

def formatear_hex(buffer_bytes):
    return ' '.join(f"{b:02X}" for b in buffer_bytes)

def auditar_bloque_discrepante(bloque_num, offset_abs, b_script, b_apli, logger):
    logger.info(f"================================================================================")
    logger.info(f"🚩 DISCREPANCIA DETECTADA | BLOQUE: {bloque_num:,} | OFFSET ABSOLUTO: 0x{offset_abs:08X} ({offset_abs:,} bytes)")
    logger.info(f"================================================================================")
    
    # 1. Cabecera de bloque (4 bytes)
    hdr_script = b_script[0:config.BLOCK_HEADER_SIZE]
    hdr_apli = b_apli[0:config.BLOCK_HEADER_SIZE]
    if hdr_script != hdr_apli:
        logger.info("  [!] CABECERA DE BLOQUE (0-3 bytes) DIFIERE:")
        logger.info(f"      Script   : {formatear_hex(hdr_script)}")
        logger.info(f"      APLIPREC : {formatear_hex(hdr_apli)}")
    
    # 2. Registros (3 slots de 164 bytes)
    for i in range(config.RECORDS_PER_BLOCK):
        ini = config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
        fin = ini + config.RECORD_SIZE
        rec_script = b_script[ini:fin]
        rec_apli = b_apli[ini:fin]
        
        if rec_script != rec_apli:
            key_script = formatear_hex(rec_script[0:11])
            key_apli = formatear_hex(rec_apli[0:11])
            logger.info(f"  [!] SLOT {i+1} (Bytes relativos {ini}-{fin-1}) DIFIERE:")
            logger.info(f"      Llave Script   : {key_script}")
            logger.info(f"      Llave APLIPREC : {key_apli}")
            
            # Detalle posicional de bytes divergentes dentro del registro
            diffs_internas = []
            for b_idx in range(config.RECORD_SIZE):
                if rec_script[b_idx] != rec_apli[b_idx]:
                    diffs_internas.append(f"Byte {b_idx} (0x{rec_script[b_idx]:02X} vs 0x{rec_apli[b_idx]:02X})")
            logger.info(f"      Posiciones modificadas ({len(diffs_internas)} bytes): {', '.join(diffs_internas[:15])}" + 
                        ("..." if len(diffs_internas) > 15 else ""))
            logger.info(f"      Hex Script   : {formatear_hex(rec_script[:32])}...")
            logger.info(f"      Hex APLIPREC : {formatear_hex(rec_apli[:32])}...")
    
    # 3. Remanente de bloque (16 bytes)
    rem_ini = config.BLOCK_HEADER_SIZE + (config.RECORDS_PER_BLOCK * config.RECORD_SIZE)
    rem_script = b_script[rem_ini:config.BLOCK_SIZE]
    rem_apli = b_apli[rem_ini:config.BLOCK_SIZE]
    if rem_script != rem_apli:
        logger.info(f"  [!] REMANENTE DE BLOQUE (Bytes {rem_ini}-511) DIFIERE:")
        logger.info(f"      Script   : {formatear_hex(rem_script)}")
        logger.info(f"      APLIPREC : {formatear_hex(rem_apli)}")
        
    logger.info("")

def ejecutar_comparacion_forense():
    path_script = os.path.join(config.DIR_COMPARE_SCRIPT, config.FILE_DAT_MAIN)
    path_apli = os.path.join(config.DIR_COMPARE_APLIPREC, config.FILE_DAT_MAIN)
    
    if not os.path.exists(path_script):
        print(f"\n❌ Error: No se encontró el archivo del script en '{path_script}'.")
        return
    if not os.path.exists(path_apli):
        print(f"\n❌ Error: No se encontró el archivo de APLIPREC en '{path_apli}'.")
        return
        
    logger, log_file_path = configurar_logger_comparador()
    
    size_script = os.path.getsize(path_script)
    size_apli = os.path.getsize(path_apli)
    
    print("\n" + "="*70)
    print("🔬 COMPARADOR FORENSE BINARIO (EALITEMR.DAT)")
    print("="*70)
    print(f"📁 Target Script   : {path_script}")
    print(f"📁 Target APLIPREC : {path_apli}")
    print(f"⚖️ Peso Script     : {size_script:,} bytes")
    print(f"⚖️ Peso APLIPREC   : {size_apli:,} bytes")
    print(f"📄 Bitácora Activa : {log_file_path}")
    print(f"⚙️ Rotación Logs   : {config.COMPARE_LOG_BACKUPS} archivos de máx {config.COMPARE_LOG_MAX_MB} MB")
    print("="*70)
    
    logger.info("INICIO DE AUDITORIA COMPARATIVA FORENSE")
    logger.info(f"Archivo Script   : {path_script} ({size_script:,} bytes)")
    logger.info(f"Archivo APLIPREC : {path_apli} ({size_apli:,} bytes)")
    
    if size_script != size_apli:
        msg = f"ADVERTENCIA CRÍTICA: Los tamaños difieren por {abs(size_script - size_apli):,} bytes."
        print(f"⚠️ {msg}")
        logger.warning(msg)
        
    start_time = time.time()
    bloques_totales = 0
    bloques_diferentes = 0
    
    with open(path_script, "rb") as f_script, open(path_apli, "rb") as f_apli:
        while True:
            offset_actual = f_script.tell()
            b_script = f_script.read(config.BLOCK_SIZE)
            b_apli = f_apli.read(config.BLOCK_SIZE)
            
            if not b_script and not b_apli:
                break
                
            bloques_totales += 1
            
            # Comparación atómica C pura (streaming ultrarrápido)
            if b_script != b_apli:
                bloques_diferentes += 1
                auditar_bloque_discrepante(bloques_totales, offset_actual, b_script, b_apli, logger)
                
            if bloques_totales % 10000 == 0:
                sys.stdout.write(f"\r⏳ Bloques escaneados: {bloques_totales:,} | Discrepancias encontradas: {bloques_diferentes:,} ")
                sys.stdout.flush()

    sys.stdout.write("\033[K\r")
    sys.stdout.flush()
    
    duracion = time.time() - start_time
    minutos = int(duracion // 60)
    segundos = duracion % 60
    
    logger.info(f"FIN DE AUDITORIA | Bloques totales: {bloques_totales:,} | Bloques con discrepancias: {bloques_diferentes:,}")
    logger.info(f"Tiempo de ejecución: {minutos}m {segundos:.2f}s")
    
    print("\n✅ COMPARACIÓN CONCLUIDA")
    print(f"⏱️ Tiempo total             : {minutos}m {segundos:.2f}s")
    print(f"🧱 Bloques totales analizados: {bloques_totales:,}")
    print(f"🚩 Bloques con discrepancia  : {bloques_diferentes:,}")
    print(f"📋 Registro forense guardado en: {log_file_path}")
    print("="*70)