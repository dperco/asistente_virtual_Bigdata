# import os
# import weaviate
# import weaviate.classes as wvc
# from sentence_transformers import SentenceTransformer
# from langchain_openai import ChatOpenAI
# from langchain.prompts import ChatPromptTemplate
# from dotenv import load_dotenv

# # --- Cargar configuración desde .env (en el directorio padre) ---
# load_dotenv("../.env")

# # --- Conexión a Weaviate (Sintaxis v4, conexión local) ---
# # Se recomienda usar weaviate.connect_to_local() para instancias en Docker
# try:
#     client = weaviate.connect_to_local(
#         host="localhost",
#         port=8080
#     )
# except Exception as e:
#     print(f"Error al conectar con Weaviate: {e}")
#     # En un entorno de producción, manejar esto de forma más robusta
#     client = None

# # --- Cargar modelos ---
# # Usamos el mismo modelo que en el script de ingesta
# EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
# # Asegurarse de que el modelo se carga desde la misma caché que el pipeline de ingesta
# embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME, cache_folder='../pipeline/embedding_model_cache')

# # --- Inicializar el LLM de OpenAI ---
# # El LLM requiere la clave de la API de OpenAI del archivo .env
# llm = ChatOpenAI(model_name="gpt-4-turbo", temperature=0.2)

# WEAVIATE_CLASS_NAME = "DocumentChunk"

# def search_weaviate(query_text: str, k: int = 3):
#     """Busca en Weaviate los chunks más relevantes para una consulta."""
    
#     if client is None:
#         return []

#     print(f"Buscando en Weaviate chunks relevantes para: '{query_text}'")
    
#     # 1. Obtener la colección
#     doc_collection = client.collections.get(WEAVIATE_CLASS_NAME)

#     # 2. Generar el vector de la consulta localmente
#     query_vector = embedding_model.encode(query_text).tolist()
    
#     # 3. Realizar la búsqueda por similitud (Sintaxis v4)
#     # Buscamos por el vector generado localmente
#     response = doc_collection.query.near_vector(
#         near_vector=query_vector,
#         limit=k,
#         return_properties=["content", "source"]
#     )
    
#     # Extraer los documentos del resultado
#     documents = [obj.properties for obj in response.objects]
#     return documents

# def generate_response(query: str):
#     """Genera una respuesta completa usando el flujo RAG."""
    
#     # 1. Recuperar contexto de Weaviate (Retrieval)
#     retrieved_docs = search_weaviate(query)
    
#     # Manejar el caso de "No encontré nada" (el fallback inteligente)
#     if not retrieved_docs:
#         # Usamos el LLM para dar una respuesta general y útil en lugar de decir "no tengo información"
#         fallback_prompt_template = ChatPromptTemplate.from_template(
#             """
#             Eres un asistente virtual diseñado para responder preguntas basadas en la información que se te ha proporcionado. 
#             Actualmente, tu base de conocimiento contiene información sobre el ciclo del agua y tus propias capacidades.

#             El usuario te ha hecho la siguiente pregunta: "{question}"

#             Responde de manera útil, explicando tu propósito y las áreas en las que puedes ayudar, si la pregunta no pudo ser respondida con el contexto buscado.
#             """
#         )
#         prompt = fallback_prompt_template.format(question=query)
#         print("No se encontró contexto específico. Usando el fallback inteligente...")
#         response_llm = llm.invoke(prompt)
#         return {"response": response_llm.content, "sources": "N/A (Fallback)"}

#     # 2. Formatear el contexto para el LLM (si se encontraron documentos)
#     context_str = "\n\n---\n\n".join([doc['content'] for doc in retrieved_docs])
#     # Extraer y formatear las fuentes
#     sources_list = list(set([doc['source'] for doc in retrieved_docs]))
#     sources_str = ", ".join(sources_list)

#     # 3. Crear el prompt para el LLM (Generation)
#     prompt_template = ChatPromptTemplate.from_template(
#         """
#         Eres un instructor virtual experto. Tu objetivo es responder a la pregunta del usuario de forma clara y concisa, basándote ÚNICAMENTE en el siguiente contexto.
#         Si la respuesta no se encuentra en el contexto, di "Lo siento, no tengo suficiente información para responder a esa pregunta."

#         Contexto:
#         {context}

#         Pregunta: {question}

#         Respuesta:
#         """
#     )
    
#     prompt = prompt_template.format(context=context_str, question=query)
    
#     # 4. Llamar al LLM para obtener la respuesta final
#     print("Generando respuesta final con el LLM...")
#     response_llm = llm.invoke(prompt)
    
#     return {"response": response_llm.content, "sources": sources_str}




import os
import weaviate
from sentence_transformers import SentenceTransformer
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from dotenv import load_dotenv

# --- Cargar configuración ---
load_dotenv("../.env")

# --- Conexión a Weaviate (Sintaxis v4) ---
try:
    client = weaviate.connect_to_local(
        host="localhost",
        port=8080
    )
    print("Conexión a Weaviate establecida exitosamente.")
except Exception as e:
    print(f"Error al conectar con Weaviate: {e}")
    client = None

# --- Cargar modelos ---
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME, cache_folder='../pipeline/embedding_model_cache')

# --- Inicializar el LLM de OpenAI ---
llm = ChatOpenAI(model_name="gpt-4-turbo", temperature=0.2)

WEAVIATE_CLASS_NAME = "DocumentChunk"

def search_weaviate(query_text: str, k: int = 3):
    """Busca en Weaviate los chunks más relevantes para una consulta."""
    
    if client is None:
        print("ERROR: No hay conexión con Weaviate.")
        return []
    
    if not client.collections.exists(WEAVIATE_CLASS_NAME):
        print(f"ERROR: La colección '{WEAVIATE_CLASS_NAME}' no existe.")
        return []

    print(f"Buscando en Weaviate chunks relevantes para: '{query_text}'")
    
    # 1. Obtener la colección
    doc_collection = client.collections.get(WEAVIATE_CLASS_NAME)

    # 2. Generar el vector de la consulta
    query_vector = embedding_model.encode(query_text).tolist()
    
    # 3. Realizar la búsqueda por similitud (Sintaxis v4)
    response = doc_collection.query.near_vector(
        near_vector=query_vector,
        limit=k,
        return_properties=["content", "source", "title"] # Asegurarse de pedir todas las propiedades
    )
    
    # Extraer los documentos del resultado
    documents = [obj.properties for obj in response.objects]
    print(f"Se encontraron {len(documents)} documentos relevantes.")
    return documents

def generate_response(query: str):
    """Genera una respuesta completa usando el flujo RAG."""
    
    retrieved_docs = search_weaviate(query)
    
    if not retrieved_docs:
        print("No se encontraron documentos, activando fallback.")
        fallback_prompt_template = ChatPromptTemplate.from_template(
            """
            Eres un asistente virtual. Un usuario te ha hecho una pregunta: "{question}"
            No has encontrado información específica en tu base de conocimiento.
            Responde amigablemente que actualmente tu conocimiento es limitado a los documentos proporcionados y no tienes información sobre ese tema.
            """
        )
        prompt = fallback_prompt_template.format(question=query)
        response_llm = llm.invoke(prompt)
        return {"response": response_llm.content, "sources": "N/A (Fallback)"}

    context_str = "\n\n---\n\n".join([f"Título: {doc.get('title', 'N/A')}\nContenido: {doc['content']}" for doc in retrieved_docs])
    sources_list = list(set([doc['source'] for doc in retrieved_docs]))
    sources_str = ", ".join(sources_list)

    prompt_template = ChatPromptTemplate.from_template(
        """
        Eres un instructor virtual experto. Responde a la pregunta del usuario basándote ÚNICAMENTE en el siguiente contexto.

        Contexto:
        {context}

        Pregunta: {question}

        Respuesta:
        """
    )
    
    prompt = prompt_template.format(context=context_str, question=query)
    
    print("Generando respuesta final con el LLM...")
    response_llm = llm.invoke(prompt)
    
    return {"response": response_llm.content, "sources": sources_str}