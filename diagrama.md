
```mermaid
graph TD
    subgraph "Usuario y Frontend"
        A["Empleado hace una pregunta en la Interfaz Web"]
    end

    A -- "Pregunta: '¿Qué IVA aplica...?'" --> B

    subgraph "API Backend (Orquestador Inteligente - LangGraph)"

    
        B("Recibir Pregunta") --> C{"Analizar y Enriquecer Pregunta"};
        C --> D["Generar Plan de Búsqueda"];
        D --> E{"¿Es una pregunta general?"};
        E -- "No (Específica)" --> F["Ejecutar Búsqueda Híbrida"];
        E -- "Sí (Ej: '¿Quién eres?')" --> K["Activar Fallback Inteligente"];
    end

    subgraph "Base de Datos Vectorial (Clúster Weaviate)"
        F -- "Paso 1: Filtrar por Metadatos" --> G["Filtrar por 'IVA', 'exportación'"];
        G -- "Resultados reducidos" --> H["Paso 2: Búsqueda Vectorial"];
        H -- "Top 10 chunks" --> I;
    end

    subgraph "API Backend (Continuación)"
        I --> J{"¿Se encontraron resultados?"};
        J -- "Sí" --> L["Re-rankear Resultados"];
        J -- "No" --> K;
        L -- "Top 3 chunks más relevantes" --> M["Construir Prompt para el LLM"];
    end

    subgraph "Motor de Lenguaje (OpenAI)"
        M -- "Contexto + Pregunta" --> N["Generar Respuesta"];
        N -- "Respuesta redactada" --> O;
    end

    subgraph "API Backend (Finalización)"
        O --> P["Formatear Respuesta Final y Añadir Fuentes"];
        K -- "Respuesta genérica" --> P;
        P -- "Respuesta JSON" --> Q;
    end
    
    subgraph "Usuario y Frontend"
        Q --> R["Mostrar Respuesta Clara y Fuentes al Empleado"];
    end
```