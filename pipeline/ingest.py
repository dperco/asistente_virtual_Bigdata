import os
import time
import weaviate
from weaviate.classes.config import Property, DataType
from weaviate.classes.data import DataObject  # <-- ¡ESTA ES LA IMPORTACIÓN CORREGIDA!
from langchain_community.document_loaders import DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# --- 1. Cargar configuración y conectar a Weaviate ---
load_dotenv("../.env")

client = weaviate.connect_to_local(
    host="localhost",
    port=8080
)

# --- 2. Definir constantes ---
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
WEAVIATE_CLASS_NAME = "DocumentChunk"
# RUTA A TUS ARCHIVOS DE WIKIPEDIA PROCESADOS
#DATA_PATH = "E:/Wikipedia_Processed/" # <-- ¡VERIFICA QUE ESTA RUTA ES CORRECTA!
DATA_PATH = "../data_test"  # Ruta relativa a la carpeta de datos
BATCH_SIZE = 100 # Procesaremos los objetos en lotes de este tamaño

# --- 3. Crear la colección en Weaviate si no existe ---
def create_weaviate_collection():
    if client.collections.exists(WEAVIATE_CLASS_NAME):
        print(f"La colección '{WEAVIATE_CLASS_NAME}' ya existe.")
        return
    print(f"Creando la colección '{WEAVIATE_CLASS_NAME}' en Weaviate...")
    client.collections.create(
        name=WEAVIATE_CLASS_NAME,
        properties=[
            Property(name="content", data_type=DataType.TEXT),
            Property(name="source", data_type=DataType.TEXT),
            Property(name="title", data_type=DataType.TEXT), # Añadimos la propiedad de título
        ],
    )
    print("Colección creada.")

# --- 4. Cargar el modelo de embedding ---
print(f"Cargando el modelo de embedding '{EMBEDDING_MODEL_NAME}'...")
model = SentenceTransformer(EMBEDDING_MODEL_NAME, cache_folder='./embedding_model_cache')
print("Modelo cargado.")


# --- 5. Función principal de ingesta a gran escala ---
def ingest_data():
    print("Iniciando la ingesta de datos a gran escala...")
    
    # Usamos lazy_load() para no cargar todos los archivos en memoria de una vez
    loader = DirectoryLoader(DATA_PATH, glob="**/*.txt", show_progress=True, use_multithreading=True)
    documents_iterator = loader.lazy_load()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500, 
        chunk_overlap=50,
        separators=["\n\n", "\n", " ", ""] # Separadores optimizados para texto de Wikipedia
    )
    doc_collection = client.collections.get(WEAVIATE_CLASS_NAME)
    
    objects_to_add = []
    start_time = time.time()
    total_chunks_processed = 0

    # Iteramos sobre los documentos uno por uno para conservar memoria
    for i, doc in enumerate(documents_iterator):
        # El formato que creamos en el script anterior era "TITLE: Título\n\nContenido"
        try:
            title_part, content_part = doc.page_content.split("\n\n", 1)
            doc_title = title_part.replace("TITLE: ", "").strip()
            doc_content = content_part
        except ValueError:
            doc_title = f"Artículo_{i+1}"
            doc_content = doc.page_content

        # Dividimos solo el documento actual en chunks
        chunks = text_splitter.create_documents([doc_content])
        
        for chunk in chunks:
            embedding = model.encode(chunk.page_content)
            
            properties = {
                "content": chunk.page_content,
                "source": os.path.basename(doc.metadata.get("source", "N/A")),
                "title": doc_title
            }
            
            # Usamos la clase DataObject importada directamente
            weaviate_object = DataObject(
                properties=properties,
                vector=embedding
            )
            objects_to_add.append(weaviate_object)
        
        # Insertamos en lotes para eficiencia
        if len(objects_to_add) >= BATCH_SIZE:
            insert_result = doc_collection.data.insert_many(objects_to_add)
            if insert_result.has_errors:
                print(f"Errores al insertar el lote: {insert_result.errors}")
            
            total_chunks_processed += len(objects_to_add)
            elapsed_time = time.time() - start_time
            print(f"Documento {i+1} procesado. Total de chunks ingeridos: {total_chunks_processed}. Tiempo transcurrido: {elapsed_time:.2f}s")
            objects_to_add = [] # Limpiamos la lista del lote

    # Insertar cualquier objeto restante que no completó un lote
    if objects_to_add:
        insert_result = doc_collection.data.insert_many(objects_to_add)
        if insert_result.has_errors:
            print(f"Errores al insertar el lote final: {insert_result.errors}")
        total_chunks_processed += len(objects_to_add)
    
    print("¡Ingesta de datos a gran escala completada!")
    count_response = doc_collection.aggregate.over_all(total_count=True)
    print(f"Total de objetos en la colección: {count_response.total_count}")


if __name__ == "__main__":
    try:
        create_weaviate_collection()
        ingest_data()
    except Exception as e:
        print(f"Ha ocurrido un error inesperado: {e}")
    finally:
        print("Cerrando la conexión con Weaviate.")
        client.close()