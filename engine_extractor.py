import csv
import time
import os
import sys
from datetime import datetime
import config
from utils_logger import log_print
from utils_decoder import desempaquetar_bcd, limpiar_texto, limpiar_descripcion, HEADERS, MP_HEADERS

def _registrar_debug_trama(f_debug, sku, desc, blocks, slot_idx, registro, campos_decodificados, fila_filtrada):
    f_debug.write("=" * 80 + "\n")
    f_debug.write(f"SKU: {sku} | DESC: '{desc}' | Bloque: {blocks} | Slot: {slot_idx + 1}\n")
    f_debug.write("-" * 80 + "\n")
    
    # 1. Trama completa en Hex (164 bytes)
    hex_completo = " ".join(f"{b:02X}" for b in registro)
    f_debug.write(f"HEX COMPLETO (164B):\n{hex_completo}\n\n")
    
    # 2. Desglose indexado de zonas clave (bytes 11..23 y 42..80)
    f_debug.write("MAPA DE BYTES CLAVE [Índice: HEX (ASCII)]:\n")
    zonas = list(range(11, 24)) + list(range(42, 81))
    lineas_mapa = []
    for idx in zonas:
        b = registro[idx]
        ch = chr(b) if 32 <= b <= 126 else "."
        lineas_mapa.append(f"[{idx:02d}]: {b:02X} ('{ch}')")
    
    for k in range(0, len(lineas_mapa), 5):
        f_debug.write("  " + "  |  ".join(lineas_mapa[k:k+5]) + "\n")
    
    # 3. Valores capturados en memoria y lo que salió al CSV
    f_debug.write("\nVALORES EN MEMORIA:\n")
    for k, v in campos_decodificados.items():
        f_debug.write(f"  - {k:<28}: '{v}'\n")
    f_debug.write(f"\nFILA ESCRITA EN CSV:\n  {fila_filtrada}\n\n")
    f_debug.flush()

def extraer_catalogo(max_total_records):
    input_file = os.path.join(config.DIR_EXTRACT, config.FILE_DAT_MAIN)
    if not os.path.exists(input_file):
        log_print(f"\n❌ Error: No se encontró '{input_file}'.")
        return

    # Determinar índices y encabezados activos según config.COLUMNAS_EXPORTAR_CSV
    columnas_cfg = getattr(config, "COLUMNAS_EXPORTAR_CSV", {})
    indices_activos = [
        idx for idx, col_name in enumerate(HEADERS)
        if columnas_cfg.get(col_name, True)
    ]
    headers_activos = [HEADERS[idx] for idx in indices_activos]

    if not indices_activos:
        log_print("\n❌ Error de configuración: Todas las columnas en 'COLUMNAS_EXPORTAR_CSV' están en False.")
        log_print("   Activa al menos una columna en config.py antes de ejecutar la extracción.")
        return

    # Configurar depuración quirúrgica de trama si está encendida
    debug_activo = getattr(config, "DEBUG_TRAMA_SKUS", False)
    skus_objetivo = set(str(s).strip().lstrip('0') for s in getattr(config, "SKUS_DEBUG_TRAMA", []))
    f_debug = None
    debug_path = os.path.join(config.DIR_LOGS, "debug_trama.log")
    if debug_activo and skus_objetivo:
        f_debug = open(debug_path, "w", encoding="utf-8")
        f_debug.write(f"AUDITORÍA DE TRAMA INICIADA: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f_debug.write(f"Archivo fuente: {input_file}\n")
        f_debug.write(f"SKUs objetivo : {sorted(skus_objetivo)}\n\n")

    log_print(f"==================================================================")
    log_print(f"🚀 INICIANDO EXTRACCIÓN MASIVA (Opción 1)")
    log_print(f"⚙️ Límite por archivo CSV : {config.MAX_RECORDS_PER_FILE:,} registros")
    log_print(f"📑 Columnas activas       : {len(headers_activos)} de {len(HEADERS)} ({', '.join(headers_activos)})")
    if f_debug:
        log_print(f"🔍 Depuración de trama    : ACTIVA -> '{debug_path}' ({len(skus_objetivo)} SKUs)")
    log_print(f"==================================================================")

    part_num = 1
    mp_part_num = 1
    t_valid = 0
    t_mp = 0
    blocks = 0
    t_file = 0
    mp_t_file = 0
    start_time = time.time()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    f_out = open(os.path.join(config.DIR_OUT_DATA, f"catalogo_part_{part_num}.csv"), "w", newline="", encoding="utf-8-sig")
    writer = csv.writer(f_out, quoting=csv.QUOTE_ALL)
    writer.writerow(headers_activos)
    
    mp_f_out, mp_writer = None, None
    if config.GENERAR_CSV_MKP:
        mp_f_out = open(os.path.join(config.DIR_OUT_MKP, f"Marketplace_{ts}_part_{mp_part_num}.csv"), "w", newline="", encoding="utf-8-sig")
        mp_writer = csv.writer(mp_f_out, quoting=csv.QUOTE_ALL)
        mp_writer.writerow(MP_HEADERS)

    alcanzo_limite = False
    with open(input_file, "rb") as f_in:
        f_in.seek(config.BLOCK_SIZE)
        while True:
            bloque = f_in.read(config.BLOCK_SIZE)
            if len(bloque) < config.BLOCK_SIZE:
                break
            blocks += 1
            if blocks % 5000 == 0:
                sys.stdout.write(f"\r⏳ Bloques: {blocks:,} | Catálogo: {t_valid:,} (Parte {part_num}) | MKP: {t_mp:,} ")
                sys.stdout.flush()

            for i in range(config.RECORDS_PER_BLOCK):
                ini = config.BLOCK_HEADER_SIZE + (i * config.RECORD_SIZE)
                registro = bloque[ini:ini+config.RECORD_SIZE]
                if registro[0:11] == b'\x00'*11:
                    continue
                
                desc_bytes = registro[24:42].lstrip(b'\x00')
                if not desc_bytes or desc_bytes[0] < 32:
                    continue

                sku = desempaquetar_bcd(registro[0:11]).lstrip('0') or "0"
                seccion = desempaquetar_bcd(registro[14:16])
                p_raw = desempaquetar_bcd(registro[18:23])
                precio = f"{int(p_raw)/100:.2f}" if p_raw.isdigit() else "0.00"
                desc = limpiar_descripcion(registro[24:42])
                
                # Banderas calibradas contra estructura física real (bytes 45 al 77)
                etiq = limpiar_texto(registro[45:47])
                big_t = f"{registro[47]:02d}"
                p_abierto = limpiar_texto(registro[50:52])
                blq_sku = limpiar_texto(registro[52:54])
                cnst = limpiar_texto(registro[54:56])
                garant = limpiar_texto(registro[56:58])
                v_cruz = limpiar_texto(registro[58:60])
                req_p = limpiar_texto(registro[60:61])
                dfree = limpiar_texto(registro[76:77])
                
                m_num = desempaquetar_bcd(registro[77:79])
                prov = desempaquetar_bcd(registro[79:84])
                g_art = desempaquetar_bcd(registro[84:87])
                gen = desempaquetar_bcd(registro[87:92])
                um = limpiar_texto(registro[92:95])
                p1 = limpiar_texto(registro[95:96])
                p2 = limpiar_texto(registro[96:97])
                p3 = limpiar_texto(registro[97:98])
                p4 = limpiar_texto(registro[98:99])
                p5 = limpiar_texto(registro[99:100])
                imp = [f"{b:02X}" for b in registro[100:106]]
                m_alfa = limpiar_texto(registro[106:110])
                care = limpiar_texto(registro[110:113])
                n_marca = limpiar_texto(registro[126:163]).lstrip('0')

                fila_completa = [
                    sku, seccion, precio, desc, p_abierto, blq_sku, cnst, garant,
                    etiq, big_t, dfree, v_cruz, req_p, m_num, prov, g_art, gen,
                    um, p1, p2, p3, p4, p5, imp[0], imp[1], imp[2], imp[3], imp[4],
                    imp[5], m_alfa, care, n_marca
                ]
                
                # Filtrar únicamente las columnas encendidas en config.py
                fila_filtrada = [fila_completa[idx] for idx in indices_activos]
                writer.writerow(fila_filtrada)
                t_valid += 1
                t_file += 1

                # Si este SKU está en la lista de auditoría, volcar trama exacta al log
                if f_debug and sku in skus_objetivo:
                    campos_debug = {
                        "DESCRIPCION [24:42]": desc,
                        "ETIQUETA_PRECIO [45:47]": etiq,
                        "BIG_TICKET_SOFTLINE [47]": big_t,
                        "PRECIO_ABIERTO [50:52]": p_abierto,
                        "BLOQUEA_SKU [52:54]": blq_sku,
                        "CANASTA_NAVIDENA [54:56]": cnst,
                        "GARANTIA_EXTENDIDA [56:58]": garant,
                        "VENTA_CRUZADA [58:60]": v_cruz,
                        "REQUIERE_PESO [60:61]": req_p,
                        "DUTY_FREE [76:77]": dfree
                    }
                    _registrar_debug_trama(f_debug, sku, desc, blocks, i, registro, campos_debug, fila_filtrada)

                # Rotación de archivo CSV Catálogo General al alcanzar MAX_RECORDS_PER_FILE
                if t_file >= config.MAX_RECORDS_PER_FILE:
                    f_out.close()
                    part_num += 1
                    t_file = 0
                    f_out = open(os.path.join(config.DIR_OUT_DATA, f"catalogo_part_{part_num}.csv"), "w", newline="", encoding="utf-8-sig")
                    writer = csv.writer(f_out, quoting=csv.QUOTE_ALL)
                    writer.writerow(headers_activos)
                
                # Regla MKP (evalúa siempre precio y dfree en memoria)
                if precio.strip() in ["0.01", "1.00"] and dfree.strip() == "3":
                    t_mp += 1
                    if config.GENERAR_CSV_MKP:
                        mp_writer.writerow([sku, precio.strip(), dfree.strip()])
                        mp_t_file += 1

                        # Rotación de archivo CSV Marketplace al alcanzar MAX_RECORDS_PER_FILE
                        if mp_t_file >= config.MAX_RECORDS_PER_FILE:
                            mp_f_out.close()
                            mp_part_num += 1
                            mp_t_file = 0
                            mp_f_out = open(os.path.join(config.DIR_OUT_MKP, f"Marketplace_{ts}_part_{mp_part_num}.csv"), "w", newline="", encoding="utf-8-sig")
                            mp_writer = csv.writer(mp_f_out, quoting=csv.QUOTE_ALL)
                            mp_writer.writerow(MP_HEADERS)

                if 0 < max_total_records <= t_valid:
                    alcanzo_limite = True
                    break
            if alcanzo_limite:
                break

    f_out.close()
    if mp_f_out:
        mp_f_out.close()
    if f_debug:
        f_debug.close()

    sys.stdout.write("\033[K\r")
    sys.stdout.flush()

    total_time = time.time() - start_time
    log_print(f"\n✅ Extracción finalizada en {int(total_time//60)}m {total_time%60:.2f}s")
    log_print(f"📊 Catálogo total: {t_valid:,} (en {part_num} archivo(s)) | 🛒 MKP: {t_mp:,}")