import os, sys, time
import config
from utils_logger import log_print
from utils_decoder import desempaquetar_bcd, limpiar_texto

def generar_estadisticas():
    # Archivo maestro original en la ruta 'itemRecord/EALITEMR.DAT'
    file_path = os.path.join(config.DIR_EXTRACT, config.FILE_DAT_MAIN)
    
    if not os.path.exists(file_path):
        log_print(f"\n❌ Error: No se encontró el archivo {config.FILE_DAT_MAIN} en '{file_path}'.")
        return

    log_print("==================================================================")
    log_print(f"📊 MODO ESTADÍSTICAS: ANÁLISIS DE ESPACIO Y CATÁLOGO")
    log_print(f"📁 Target: {file_path}")
    log_print("==================================================================")

    start_time = time.time()
    
    total_slots = 0
    empty_slots = 0
    active_records = 0
    
    # Contadores de negocio y bloques
    mkp_count = 0
    lvp_count = 0
    blocks = 0
    
    with open(file_path, "rb") as f:
        # Saltar el bloque inicial de cabecera general del archivo
        f.seek(config.BLOCK_SIZE) 
        
        while True:
            bloque = f.read(config.BLOCK_SIZE)
            if len(bloque) < config.BLOCK_SIZE:
                break
            
            blocks += 1
            if blocks % 5000 == 0:
                sys.stdout.write(f"\r⏳ Analizando... Bloques escaneados: {blocks:,} ")
                sys.stdout.flush()

            for i in range(config.RECORDS_PER_BLOCK):
                total_slots += 1
                ini = config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
                registro = bloque[ini:ini + config.RECORD_SIZE]
                
                # Validación de slot vacío (llave en ceros)
                if registro[0:11] == b'\x00' * 11:
                    empty_slots += 1
                else:
                    active_records += 1
                    
                    # Decodificación y reglas de negocio
                    p_raw = desempaquetar_bcd(registro[18:23])
                    precio = f"{int(p_raw)/100:.2f}" if p_raw.isdigit() else "0.00"
                    precio_seguro = precio.strip()
                    
                    dfree = limpiar_texto(registro[76:77]).strip()
                    
                    is_mkp = (precio_seguro in ["0.01", "1.00"] and dfree == "3")
                    
                    if is_mkp:
                        mkp_count += 1
                    else:
                        lvp_count += 1

    # Limpiar línea de progreso en consola
    sys.stdout.write("\033[K\r") 
    sys.stdout.flush()
    
    total_time = time.time() - start_time
    
    log_print(f"\n✅ ANÁLISIS FINALIZADO EN {total_time:.2f}s")
    log_print(f"📈 --- RESULTADOS DEL {config.FILE_DAT_MAIN} ---")
    log_print(f"  🧱 Bloques de 512 bytes procesados: {blocks:,}")
    log_print(f"  📦 Total de 'cajones' (slots) de 164 bytes: {total_slots:,}")
    log_print(f"  🟩 Cajones VACÍOS (disponibles/borrados): {empty_slots:,}")
    log_print(f"  🟦 Artículos ACTIVOS totales: {active_records:,}")
    log_print(f"     - Tipo MarketPlace: {mkp_count:,}")
    log_print(f"     - Tipo Liverpool: {lvp_count:,}")
    log_print("==================================================================")