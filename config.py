import os

# ================= RUTAS Y CARPETAS ORIGINALES (Opción 1, 2 y 3) =================
DIR_EXTRACT       = "itemRecord"
DIR_LIVERPOOL     = "itemRecordLiverpool"
DIR_MARKETPLACE   = "itemRecordMarketPlace"
DIR_OUT_DATA      = "extractedData"
DIR_OUT_MKP       = "extractedMarketplaceItems"
DIR_LOGS          = "logs"

# ================= RUTAS (Opción 4 - Eliminación por SKU) =================
DIR_BY_SKU        = "itemRecordLiverpoolBySku"
DIR_SKUS          = f"{DIR_BY_SKU}/skus"
FILE_SKUS         = "skus.txt"
DIR_OUTPUT        = "output"
LOG_BY_SKU_NAME   = "itemRecordLiverpoolBySku.log"
BY_SKU_LOG_MAX_MB = 20
BY_SKU_LOG_BACKUPS = 20

# ================= NUEVAS RUTAS (Opción 6 - Generación EALPMI) =================
DIR_CREATE_EALPMI = "itemRecordCreateEalpmi"
DIR_SKUS_EALPMI   = f"{DIR_CREATE_EALPMI}/skus"
FILE_SKUS_EALPMI  = "skus.txt"
FILE_OUT_BASE     = "EALPMI"
EALPMI_CHUNK_SIZE = 100000

# ================= RUTAS (Opción 7 - Comparador Forense EALITEMR.DAT) =================
DIR_COMPARE_BASE      = "ItemRecordComparate"
DIR_COMPARE_SCRIPT    = f"{DIR_COMPARE_BASE}/itemrByScript"
DIR_COMPARE_APLIPREC  = f"{DIR_COMPARE_BASE}/itemByApliprec"
LOG_COMPARE_NAME      = "ealitemRecordCompare.log"
COMPARE_LOG_MAX_MB    = 20
COMPARE_LOG_BACKUPS   = 20

# ================= NOMBRES DE ARCHIVOS FUENTE =================
FILE_DAT_MAIN     = "EALITEMR.DAT"
FILE_DAT_MKP      = "EALITEMK.DAT"

# ================= ESTRUCTURA DEL ARCHIVO (4690 OS) =================
BLOCK_SIZE           = 512
BLOCK_HEADER_SIZE    = 4
RECORD_SIZE          = 164
RECORDS_PER_BLOCK    = 3
MAX_RECORDS_PER_FILE = 400000

# ================= REGLAS DE NEGOCIO Y BANDERAS =================
GENERAR_CSV_MKP    = True
LOG_DETALLADO_SKUS = False

# ================= DEPURACIÓN QUIRÚRGICA DE TRAMA (Opción 1) =================
# True = Audita únicamente los SKUs indicados en logs/debug_trama.log | False = Apagado
DEBUG_TRAMA_SKUS   = False
SKUS_DEBUG_TRAMA   = ["1175188131", "1146040825", "1042717271", "1149397015"]

# ================= CONTROL DE COLUMNAS EXPORTADAS (Opción 1) =================
# True = Se escribe en el CSV | False = Se omite para reducir peso en disco
COLUMNAS_EXPORTAR_CSV = {
    "SKU":                  True,
    "SECCION_DEPTO":        False,
    "PRECIO_VENTA":         False,
    "DESCRIPCION_ARTICULO": False,
    "PRECIO_ABIERTO":       False,
    "BLOQUEA_SKU":          False,
    "CANASTA_NAVIDENA":     False,
    "GARANTIA_EXTENDIDA":   False,
    "ETIQUETA_PRECIO":      False,
    "BIG_TICKET_SOFTLINE":  True,
    "DUTY_FREE":            False,
    "VENTA_CRUZADA":        False,
    "REQUIERE_PESO":        False,
    "CODIGO_MARCA_NUM":     False,
    "PROVEEDOR":            False,
    "GRUPO_ARTICULOS":      False,
    "GENERICO_PRODUCTO":    False,
    "UNIDAD_MEDIDA":        False,
    "PROMO_LETRA_1":        False,
    "PROMO_LETRA_2":        False,
    "PROMO_LETRA_3":        False,
    "PROMO_LETRA_4":        False,
    "PROMO_LETRA_5":        False,
    "IMPUESTO_1":           False,
    "IMPUESTO_2":           False,
    "IMPUESTO_3":           False,
    "IMPUESTO_4":           False,
    "IMPUESTO_5":           False,
    "IMPUESTO_6":           False,
    "MARCA_ALFANUMERICA":   False,
    "PROYECTOS_CARE":       False,
    "NOMBRE_MARCA":         False
}