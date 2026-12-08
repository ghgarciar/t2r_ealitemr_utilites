import sys
import config
from utils_logger import setup_directories, log_print, prompt_user
from engine_extractor import extraer_catalogo
from engine_modifier import modificar_archivo_in_place
from skus_ealpmi_extractor import eliminar_articulos_por_sku
from sku_counter import generar_estadisticas
from create_ealpmi import generar_archivo_ealpmi
from ealitemRecordCompare import ejecutar_comparacion_forense

def menu_principal():
    setup_directories()
    
    while True:
        print("\n" + "="*92)
        print("   TOSHIBA / IBM 4690 - SUITE DE ADMINISTRACIÓN DAT")
        print("="*92)
        print(f'1. Extracción total a CSV (Lectura)          -> Carpeta: "{config.DIR_EXTRACT}"')
        print(f'2. Dejar Solo Liverpool (Borra Marketplace)  -> Carpeta: "{config.DIR_LIVERPOOL}"')
        print(f'3. Dejar Solo Marketplace (Borra Liverpool)  -> Carpeta: "{config.DIR_MARKETPLACE}"')
        print(f'4. Eliminar por ID (skus.txt)                -> Carpeta: "{config.DIR_BY_SKU}" (+ /skus/{config.FILE_SKUS})')
        print(f'5. Estadísticas de espacio y catálogo        -> Carpeta: "{config.DIR_EXTRACT}"')
        print(f'6. Generar EALPMI desde skus.txt             -> Carpeta: "{config.DIR_SKUS_EALPMI}/{config.FILE_SKUS_EALPMI}"')
        print(f'7. Comparar EALITEMR (Script vs APLIPREC)    -> Carpeta: "{config.DIR_COMPARE_BASE}" (subcarpetas)')
        print("8. Salir")
        print("="*92)
        
        opc = prompt_user("Selecciona una opción [1-8]: ")
        
        if opc == '1':
            val = prompt_user("\nRegistros a extraer (ENTER = Todos los registros): ")
            if val == "":
                conf = prompt_user("¿Seguro deseas ejecutar la extracción de todo el archivo? (yes/no): ").lower()
                if conf == "yes": extraer_catalogo(0)
            elif val.isdigit() and int(val) > 0:
                extraer_catalogo(int(val))
            else:
                log_print("⚠️ Dato inválido.")
                
        elif opc == '2':
            log_print("\n⚠️ ADVERTENCIA: Se sobrescribirán los registros de Marketplace con ceros.")
            conf = prompt_user("¿Seguro de ejecutar la edición en todo el archivo? (yes/no): ").lower()
            if conf == 'yes': modificar_archivo_in_place(2)
                
        elif opc == '3':
            log_print("\n⚠️ ADVERTENCIA: Se sobrescribirán los registros de Liverpool con ceros.")
            conf = prompt_user("¿Seguro de ejecutar la edición en todo el archivo? (yes/no): ").lower()
            if conf == 'yes': modificar_archivo_in_place(3)

        elif opc == '4':
            eliminar_articulos_por_sku()
            
        elif opc == '5':
            generar_estadisticas()
            
        elif opc == '6':
            generar_archivo_ealpmi()

        elif opc == '7':
            log_print("\n⚠️ ADVERTENCIA: Se realizará una comparación binaria completa bloque a bloque.")
            log_print("   Este proceso analiza archivos de gran tamaño y puede tardar varios minutos.")
            conf = prompt_user("¿Deseas iniciar la comparación forense de EALITEMR.DAT? (yes/no): ").lower()
            if conf == 'yes':
                ejecutar_comparacion_forense()
            else:
                log_print("🛑 Operación cancelada por el usuario.")
            
        elif opc == '8':
            log_print("👋 Saliendo del sistema...")
            sys.exit(0)
        else:
            print("❌ Opción no válida.")

if __name__ == "__main__":
    try:
        menu_principal()
    except KeyboardInterrupt:
        log_print("\n\n⚠️ Proceso cancelado manualmente (Ctrl+C).")
    except Exception as e:
        log_print(f"\n❌ Error fatal: {e}")