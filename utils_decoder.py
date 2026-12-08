def desempaquetar_bcd(bytes_data):
    return str(bytes_data.hex().upper())

def limpiar_texto(bytes_data, encoding="latin-1"):
    try:
        texto = bytes_data.decode(encoding, errors="ignore")
        texto_limpio = texto.replace('\x00', '').strip()
        return str("".join(c for c in texto_limpio if c.isprintable()))
    except Exception:
        return ""

def limpiar_descripcion(bytes_data):
    try:
        data = bytes_data.lstrip(b'\x00')
        texto = data.decode('latin-1', errors='ignore')
        texto_limpio = texto.split('\x00')[0].strip()
        return "".join(c for c in texto_limpio if c.isprintable())
    except Exception:
        return ""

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

MP_HEADERS = ["SKU", "PRECIO_VENTA", "VALOR_DUTYFREE"]