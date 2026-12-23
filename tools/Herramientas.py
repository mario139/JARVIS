Herr = [
    {
    "type" : "function", 
    "function":{
    "name": "obtener_hora",
    "description":"Obtiene la fecha y la hora actual del sistema. Usala SIEMPRE que el usuario te pida la hora o la fecha, no inventes la hora ni la fecha, siempre usa esta herramienta para obtenerla",
    "parameters":{
        "type" : "object",
        "properties":{},
        "required":[]
    }
}
},
{
  "type": "function",
  "function":{
      "name": "leer_archivo",
      "description": "Lee el archivo dado y devuelve el texto",
      "parameters":{
          "type": "object",
          "properties":{
              "ruta":{
                  "type":"string",
                  "description": "Ruta del archivo a leer"
              }
          },
         "required":["ruta"]
      }
  }  
},
{
    "type": "function",
    "function":{
        "name": "guardar_memoria",
        "description": "Guarda un texto en la memoria de Evee. Úsala para guardar información importante que pueda ser útil en el futuro, como preferencias del usuario, hechos relevantes o cualquier dato que deba recordarse.",
        "parameters":{
            "type": "object",
            "properties":{
                "texto":{
                    "type":"string",
                    "description": "Texto a guardar en la memoria"
                },
                "tipo": {
                        "type": "string",
                        "description": "Categoría: hecho, preferencia, pendiente o proyecto"
                    }
            },
             "required":["texto"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "buscar_memoria",
        "description": "Busca en la memoria a largo plazo recuerdos que contengan una palabra o frase. Úsala cuando el usuario pregunte qué recuerdas sobre algo o pida buscar en la memoria.",
        "parameters": {
            "type": "object",
            "properties": {
                "palabra": {
                    "type": "string",
                    "description": "Palabra o frase a buscar dentro de los recuerdos guardados"
                }
            },
            "required": ["palabra"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "listar_memoria",
        "description": "Lista los recuerdos más recientes de la memoria a largo plazo. Úsala cuando el usuario pregunte qué recuerdas en general o pida ver los últimos recuerdos.",
        "parameters": {
            "type": "object",
            "properties": {
                "n": {
                    "type": "integer",
                    "description": "Cantidad de recuerdos recientes a mostrar (por defecto 5)"
                }
            },
            "required": []
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "delegar",
        "description": "Delega una tarea a un modelo especialista. Usa 'programador' para escribir, corregir o explicar código. Incluye en 'tarea' todo el contexto necesario, porque el especialista no ve la conversación.",
        "parameters": {
            "type": "object",
            "properties": {
                "agente": {"type": "string", "enum": ["programador"]},
                "tarea": {"type": "string", "description": "Instrucción completa y con contexto"},
            },
            "required": ["agente", "tarea"],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "resumir_documento",
        "description": "Resume un documento completo (PDF o texto), incluso si es largo. Úsala cuando el usuario pida un resumen de un archivo. Para leer solo un archivo corto usa leer_archivo.",
        "parameters": {
            "type": "object",
            "properties": {
                "ruta": {"type": "string", "description": "Nombre o ruta del archivo (se busca también en data/documents)"}
            },
            "required": ["ruta"]
        }
    }
},{
    "type": "function",
    "function": {
        "name": "buscar_web",
        "description": "Busca información en internet. Úsala cuando el usuario pida buscar algo, "
            "o cuando necesites datos actuales o que puedan haber cambiado (noticias, "
            "versiones de programas, precios, eventos recientes), o cuando no estés "
            "seguro de un dato. No la uses para charla normal, ni para recordar cosas "
            "del usuario (para eso usa buscar_memoria), ni para la hora o la fecha "
            "(para eso usa obtener_hora). Escribe la consulta corta y con contexto: "
            "por ejemplo 'dual boot Windows Linux', no solo 'dual boot'. Devuelve hasta "
            "5 resultados con título, link y un fragmento. Si un resultado trae una "
            "advertencia de fuente no verificada, avísalo al usuario. Si el usuario pide "
            "leer o confirmar una página, usa abrir_pagina con una URL de los resultados. "
            "Si pide abrirla en su navegador o confirma tu ofrecimiento, usa abrir_url_real. "
            "Si la búsqueda falla o devuelve un error, dilo claramente: no respondas desde "
            "memoria ni inventes un dato actual y no ofrezcas abrir un resultado inexistente.",
        "parameters": {
            "type": "object",
            "properties": {
                "que": {
                    "type": "string",
                    "description": "Frase corta de búsqueda, con contexto (por ejemplo: 'última versión estable de Python')"
                }
            },
            "required": ["que"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "abrir_pagina",
        "description": "Lee una página web pública y extrae información para responder. Úsala tras buscar_web si el usuario pide confirmar o leer una fuente, o si el fragmento no basta. No abre una ventana del navegador. Pasa la URL completa del resultado y una pregunta concreta.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL completa de la página que se va a leer"},
                "pregunta": {"type": "string", "description": "Qué dato o contenido debe buscarse en la página"}
            },
            "required": ["url"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "abrir_url_real",
        "description": "Abre una URL en el navegador del usuario. Úsala cuando el usuario pida explícitamente abrir la página o confirme tu ofrecimiento. No la uses para leer contenido; para eso usa abrir_pagina.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL completa que el usuario pidió abrir"}
            },
            "required": ["url"]
        }
    }
},{
    "type": "function",
    "function": {
        "name": "abrir_pagina",
        "description": (
            "Lee una página web y responde una pregunta sobre su contenido. Úsala cuando "
            "el usuario dé un link, o para leer con más detalle un resultado de buscar_web. "
            "En 'pregunta' indica qué quieres saber de la página. No abre el navegador del "
            "usuario: para eso existe abrir_url_real."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Dirección completa de la página (empieza con http o https)"},
                "pregunta": {"type": "string", "description": "Qué quieres saber de la página, por ejemplo: 'cómo se crea una partición'"}
            },
            "required": ["url"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "abrir_url_real",
        "description": (
            "Abre una dirección en el navegador del usuario para que él la vea. Úsala solo "
            "si el usuario lo pide o lo acepta, por ejemplo cuando una página bloquea la "
            "lectura automática. No sirve para leer el contenido."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Dirección completa (http o https)"}
            },
            "required": ["url"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "crear_recordatorio",
        "description": "Crea un recordatorio que avisará al usuario por Telegram y Windows a la hora indicada, aunque Evee esté cerrada. Úsala cuando el usuario pida que le avises o le recuerdes algo en una fecha u hora. Calcula la fecha a partir de la fecha de hoy.",
        "parameters": {
            "type": "object",
            "properties": {
                "texto": {"type": "string", "description": "Qué hay que recordarle al usuario"},
                "cuando": {"type": "string", "description": "Fecha y hora en formato AAAA-MM-DD HH:MM (hora de Guatemala), por ejemplo 2026-12-18 15:00"},
                "en_minutos": {"type": "integer", "description": "Alternativa a 'cuando': avisar dentro de tantos minutos"}
            },
            "required": ["texto"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "listar_recordatorios",
        "description": "Muestra los recordatorios pendientes con su id, fecha y hora.",
        "parameters": {"type": "object", "properties": {}, "required": []}
    }
},
{
    "type": "function",
    "function": {
        "name": "borrar_recordatorio",
        "description": "Borra un recordatorio pendiente usando su id (primero usa listar_recordatorios para conocerlo).",
        "parameters": {
            "type": "object",
            "properties": {"id": {"type": "integer", "description": "Id del recordatorio"}},
            "required": ["id"]
        }
    }
},
{"type": "function", "function": {
    "name": "proximas_entregas",
    "description": "Lista las tareas y entregas del colegio (Moodle) de los próximos días.",
    "parameters": {"type": "object", "properties": {
        "dias": {"type": "integer", "description": "Cuántos días hacia adelante mirar (por defecto 14)"}}}}},
        {"type": "function", "function": {
    "name": "crear_proyecto",
    "description": "Crea un proyecto nuevo (una carpeta con archivos y notas) y lo abre. Úsala cuando el usuario pida crear o empezar un proyecto.",
    "parameters": {"type": "object", "properties": {
        "nombre": {"type": "string", "description": "Nombre del proyecto"},
        "descripcion": {"type": "string", "description": "Una frase sobre de qué trata (opcional)"}},
        "required": ["nombre"]}}},
{"type": "function", "function": {
    "name": "listar_proyectos",
    "description": "Muestra los proyectos que existen y cuál está abierto.",
    "parameters": {"type": "object", "properties": {}, "required": []}}},
{"type": "function", "function": {
    "name": "abrir_proyecto",
    "description": "Abre un proyecto existente: desde ese momento Evee trabaja con sus archivos y notas.",
    "parameters": {"type": "object", "properties": {
        "nombre": {"type": "string", "description": "Nombre del proyecto"}}, "required": ["nombre"]}}},
{"type": "function", "function": {
    "name": "cerrar_proyecto",
    "description": "Cierra el proyecto abierto para volver a hablar sin proyecto.",
    "parameters": {"type": "object", "properties": {}, "required": []}}},
{"type": "function", "function": {
    "name": "agregar_nota",
    "description": "Agrega una nota al proyecto abierto (ideas, decisiones, pendientes del proyecto).",
    "parameters": {"type": "object", "properties": {
        "texto": {"type": "string", "description": "La nota, clara y breve"},
        "proyecto": {"type": "string", "description": "Solo si no es el proyecto abierto"}}, "required": ["texto"]}}},
{"type": "function", "function": {
    "name": "buscar_en_proyecto",
    "description": "Busca palabras dentro de las notas y los archivos (texto y PDF) del proyecto abierto.",
    "parameters": {"type": "object", "properties": {
        "consulta": {"type": "string", "description": "Palabras a buscar"},
        "proyecto": {"type": "string", "description": "Solo si no es el proyecto abierto"}}, "required": ["consulta"]}}},
{"type": "function", "function": {
    "name": "leer_archivo_proyecto",
    "description": "Lee un archivo del proyecto abierto por su nombre (también 'notas'). Para documentos largos usa resumir_documento.",
    "parameters": {"type": "object", "properties": {
        "archivo": {"type": "string", "description": "Nombre del archivo, por ejemplo apuntes.pdf"},
        "proyecto": {"type": "string", "description": "Solo si no es el proyecto abierto"}}, "required": ["archivo"]}}},
{"type": "function", "function": {
    "name": "agregar_archivo_a_proyecto",
    "description": "Copia un archivo de la computadora del usuario al proyecto abierto (el original no se toca).",
    "parameters": {"type": "object", "properties": {
        "ruta_origen": {"type": "string", "description": "Ruta completa del archivo que dio el usuario"},
        "proyecto": {"type": "string", "description": "Solo si no es el proyecto abierto"}}, "required": ["ruta_origen"]}}},
{"type": "function", "function": {
    "name": "organizar_carpeta",
    "description": "Prepara un PLAN para ordenar los archivos sueltos de una carpeta en subcarpetas. No mueve nada: el usuario debe confirmar después. Acepta 'descargas', 'escritorio', 'documentos' o una ruta.",
    "parameters": {"type": "object", "properties": {
        "ruta": {"type": "string", "description": "Carpeta a organizar"},
        "criterio": {"type": "string", "description": "'tipo' (imágenes, PDFs, etc.) o 'fecha' (por mes). Por defecto tipo"}},
        "required": ["ruta"]}}},
{"type": "function", "function": {
    "name": "deshacer_organizacion",
    "description": "Devuelve los archivos a su lugar original tras la última organización de carpeta.",
    "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
    "name": "agregar_tarea",
    "description": "Agrega una tarea o cosa por hacer a la lista de pendientes (to-do) del usuario. NO avisa a una hora (para eso usa crear_recordatorio). La fecha límite es opcional.",
    "parameters": {"type": "object", "properties": {
        "texto": {"type": "string", "description": "La tarea, corta y clara"},
        "vence": {"type": "string", "description": "Fecha límite AAAA-MM-DD (opcional). Solo si el usuario la dio; usa la fecha de hoy del mensaje de sistema para calcular 'mañana' o 'el viernes'"}},
        "required": ["texto"]}}},
{"type": "function", "function": {
    "name": "listar_tareas",
    "description": "Muestra las tareas pendientes de la lista de cosas por hacer, con su id.",
    "parameters": {"type": "object", "properties": {}, "required": []}}},
{"type": "function", "function": {
    "name": "completar_tarea",
    "description": "Marca una tarea como hecha, por su id o por parte de su nombre.",
    "parameters": {"type": "object", "properties": {
        "id": {"type": "integer", "description": "Id de la tarea (de listar_tareas)"},
        "texto": {"type": "string", "description": "Parte del nombre de la tarea, si no se sabe el id"}}, "required": []}}},
]
