from fastapi import FastAPI
from pydantic import BaseModel
from chat_logic import generate_response
import uvicorn
from dotenv import load_dotenv

load_dotenv("../.env")

app = FastAPI(
    title="Instructor Virtual API",
    description="API para interactuar con un asistente de IA local basado en RAG."
)

class ChatQuery(BaseModel):
    query: str

@app.post("/chat")
def chat_endpoint(request: ChatQuery):
    """
    Recibe una consulta del usuario y devuelve una respuesta generada
    por el sistema RAG.
    """
    try:
        response_text = generate_response(request.query)
        return {"response": response_text}
    except Exception as e:
        print(f"Error al procesar la solicitud: {e}")
        return {"error": "Hubo un problema al procesar tu solicitud."}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)