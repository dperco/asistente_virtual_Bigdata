import os
from datasets import load_dataset
import time

# --- CONFIGURACIÓN ---
# La carpeta donde se guardarán los artículos de texto limpios
OUTPUT_DIR = "E:/Wikipedia_Processed/"

# Cuántos artículos guardar por archivo de salida
ARTICLES_PER_FILE = 1000

# --- LÓGICA DEL SCRIPT ---
def prepare_wikipedia_data():
    """
    Procesa un volcado de Wikipedia usando la librería `datasets` de Hugging Face
    y lo guarda en archivos de texto limpios.
    """
    print("Iniciando la preparación de los datos de Wikipedia...")
    print(f"Directorio de salida: {OUTPUT_DIR}")

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Directorio de salida creado.")

    # --- CAMBIO CLAVE ---
    # Usamos el dataset 'wikimedia/wikipedia' que está en formato Parquet y es compatible
    # con las nuevas versiones de la librería 'datasets'.
    print("Cargando el dataset 'wikimedia/wikipedia' en modo streaming...")
    wiki_dataset = load_dataset(
        "wikimedia/wikipedia",  # <--- NOMBRE CORREGIDO
        "20231101.en",          # <--- Versión estándar y estable
        split='train',
        streaming=True
    )
    
    print("Dataset cargado. Comenzando la extracción de artículos...")
    
    file_count = 0
    article_count_in_file = 0
    current_file_content = ""
    total_articles_processed = 0
    start_time = time.time()

    for article in wiki_dataset:
        title = article['title']
        content = article['text']
        
        # Ignoramos artículos vacíos o páginas meta de Wikipedia
        if not content.strip() or title.startswith("Wikipedia:") or title.startswith("Portal:") or title.startswith("Template:"):
            continue

        # Formateamos el artículo para guardarlo
        # \n\n es un buen separador para el chunker posterior
        formatted_article = f"TITLE: {title}\n\n{content}\n\n"
        
        current_file_content += formatted_article
        article_count_in_file += 1
        total_articles_processed += 1

        # Si hemos acumulado suficientes artículos, los guardamos en un archivo
        if article_count_in_file >= ARTICLES_PER_FILE:
            file_count += 1
            output_filename = os.path.join(OUTPUT_DIR, f"wiki_batch_{file_count}.txt")
            
            with open(output_filename, 'w', encoding='utf-8') as f:
                f.write(current_file_content)
            
            # Resetear para el siguiente archivo
            current_file_content = ""
            article_count_in_file = 0
            
            elapsed_time = time.time() - start_time
            print(f"Guardado el archivo {output_filename}. Total procesados: {total_articles_processed}. Tiempo: {elapsed_time:.2f}s")

    # Guardar cualquier artículo restante en el último archivo
    if current_file_content:
        file_count += 1
        output_filename = os.path.join(OUTPUT_DIR, f"wiki_batch_{file_count}.txt")
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write(current_file_content)
        print(f"Guardado el último archivo {output_filename}. Total procesados: {total_articles_processed}.")

    print("\n¡Extracción de Wikipedia completada!")

if __name__ == "__main__":
    prepare_wikipedia_data()