import os, sys, time
import config
from utils_logger import log_print
from utils_decoder import desempaquetar_bcd, limpiar_texto

def modificar_archivo_in_place(tipo_operacion):
    """tipo_operacion: 2 (Eliminar MKP / Dejar Liverpool) | 3 (Eliminar LVP / Dejar MKP)"""
    
    if tipo_operacion == 2:
        file_path = os.path.join(config.DIR_LIVERPOOL, config.FILE_DAT_MAIN)
        desc = "ELIMINAR MARKETPLACE (Dejando solo Liverpool)"
    else:
        file_path = os.path.join(config.DIR_MARKETPLACE, config.FILE_DAT_MKP)
        desc = "ELIMINAR LIVERPOOL (Dejando solo Marketplace)"

    if not os.path.exists(file_path):
        log_print(f"\n❌ Error: No se encontró el archivo '{file_path}'. Verifica que esté en la carpeta correcta.")
        return

    # CANDADO A: Registrar peso original
    peso_original = os.path.getsize(file_path)

    log_print(f"==================================================================")
    log_print(f"⚠️ MODO EDICIÓN BINARIA: {desc}")
    log_print(f"📁 Archivo: {file_path}")
    log_print(f"⚖️ Peso inicial: {peso_original:,} bytes")
    log_print(f"==================================================================")

    blocks = 0; eliminados = 0; conservados = 0
    start_time = time.time()

    # ================= 1. FASE DE EDICIÓN =================
    with open(file_path, "r+b") as f:
        f.seek(config.BLOCK_SIZE) 
        
        while True:
            block_start_pos = f.tell() 
            bloque = f.read(config.BLOCK_SIZE)
            
            if len(bloque) < config.BLOCK_SIZE: break
            
            blocks += 1
            if blocks % 5000 == 0:
                sys.stdout.write(f"\r⏳ Editando... Bloques: {blocks:,} | Eliminados: {eliminados:,} | Conservados: {conservados:,} ")
                sys.stdout.flush()

            for i in range(config.RECORDS_PER_BLOCK):
                ini = config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
                registro = bloque[ini:ini + config.RECORD_SIZE]
                
                if registro[0:11] == b'\x00' * 11:
                    continue

                p_raw = desempaquetar_bcd(registro[18:23])
                precio = f"{int(p_raw)/100:.2f}" if p_raw.isdigit() else "0.00"
                dfree = limpiar_texto(registro[76:77]).strip()
                precio_seguro = precio.strip()
                
                is_mkp = (precio_seguro in ["0.01", "1.00"] and dfree == "3")

                debe_eliminarse = is_mkp if tipo_operacion == 2 else not is_mkp

                if debe_eliminarse:
                    slot_abs_pos = block_start_pos + config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
                    f.seek(slot_abs_pos)            
                    f.write(b'\x00' * config.RECORD_SIZE)  
                    eliminados += 1
                else:
                    conservados += 1
            
            f.seek(block_start_pos + config.BLOCK_SIZE)

    # Limpiar consola tras el contador en vivo
    sys.stdout.write("\033[K\r") 
    sys.stdout.flush()

    total_time = time.time() - start_time
    minutos = int(total_time // 60)
    segundos = total_time % 60

    log_print(f"\n✅ EDICIÓN FINALIZADA EN {minutos}m {segundos:.2f}s")
    log_print(f"🗑️ Registros sobrescritos con nulos: {eliminados:,}")
    log_print(f"🛡️ Registros conservados vivos: {conservados:,}")

    # ================= 2. FASE DE SANIDAD =================
    log_print(f"\n🔍 INICIANDO AUDITORÍA DE SANIDAD...")
    
    peso_final = os.path.getsize(file_path)
    
    # Check A: Integridad de Peso
    if peso_original == peso_final:
        log_print(f"  ✔️  Candado A (Peso): Superado. ({peso_final:,} bytes)")
    else:
        log_print(f"  ❌ Candado A (Peso): FALLIDO. Diferencia detectada.")

    # Check B: Alineación de Sistema
    if peso_final % config.BLOCK_SIZE == 0:
        log_print(f"  ✔️  Candado B (Alineación): Superado. (Múltiplo de 512b)")
    else:
        log_print(f"  ❌ Candado B (Alineación): FALLIDO. Archivo corrupto.")

    # Check C: Auditoría Lógica Flash
    violaciones = 0
    with open(file_path, "rb") as f_check:
        f_check.seek(config.BLOCK_SIZE)
        while True:
            bloque = f_check.read(config.BLOCK_SIZE)
            if len(bloque) < config.BLOCK_SIZE: break
            for i in range(config.RECORDS_PER_BLOCK):
                ini = config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
                registro = bloque[ini:ini + config.RECORD_SIZE]
                if registro[0:11] == b'\x00' * 11: continue
                
                p_raw = desempaquetar_bcd(registro[18:23])
                precio = f"{int(p_raw)/100:.2f}" if p_raw.isdigit() else "0.00"
                dfree = limpiar_texto(registro[76:77]).strip()
                
                is_mkp = (precio.strip() in ["0.01", "1.00"] and dfree == "3")
                
                if tipo_operacion == 2 and is_mkp: violaciones += 1
                if tipo_operacion == 3 and not is_mkp: violaciones += 1

    if violaciones == 0:
        log_print(f"  ✔️  Candado C (Lógica): Superado. 0 violaciones encontradas.")
    else:
        log_print(f"  ❌ Candado C (Lógica): FALLIDO. Se detectaron {violaciones} registros incorrectos.")

    log_print(f"==================================================================")