from ddgs import DDGS
from urllib.parse import urlparse
#Sitios web "confiables":
FUENTES_CONOCIDAS = [
    # Referencia general
    "wikipedia.org", "britannica.com",

    # Programación y herramientas de tu proyecto
    "python.org", "developer.mozilla.org", "w3schools.com", "pypi.org",
    "ollama.com", "huggingface.co", "github.com",

    # Ciencia, salud y educación
    "nature.com", "science.org", "who.int", "un.org", "khanacademy.org",

    # Noticias (agencias internacionales)
    "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk",

    # Lengua y literatura en español
    "rae.es", "cervantesvirtual.com",

    # Gobiernos y universidades (por terminación del dominio)
    "gov", "edu", "gob.gt", "edu.gt",

]
terminaciones = tuple("."+d for d in FUENTES_CONOCIDAS)
def buscar_web(que):
    texto_final = ""
    contador_resultados = 0
    try:
        resultado = DDGS().text(que,max_results=5)
        #Aca va la validacion de si resultado no viene vacio con raise exception.
        if not resultado: # Funciona porque Cualquier valor vacio devuelve falso, esta regla incluye None, "",[],{},0
            raise Exception("Devolvio lista vacia")
        for i in resultado:
            link = i.get('href')
            if not link:
                continue
            contador_resultados += 1
            texto = (i.get('body')or '')[:300]
            titulo = i.get('title','')
            host = urlparse(link).hostname or ''   # Filtramos el hostname
            if ("." + host).endswith(terminaciones): #Que este dentro de las paginas aceptadas
                texto_final += f"Resultado {contador_resultados}: La pagina titulada {titulo} de URL {link} dice {texto}\n"
            else:
                texto_final += f"Resultado {contador_resultados}: La pagina titulada {titulo} de URL {link} dice {texto}, Verificar informacion, pagina fuera de las fuentes confiables establecidas\n"
        if not texto_final:
            raise Exception("Ningun resultado tiene link")
        return texto_final
    except Exception as e:
        print(e)
        return f"Hubo un problema con la busqueda: {e}"

if __name__ == "__main__":
    print(buscar_web("dual boot"))


#Pendiente arreglar si las paginas de donde lo encuentra son confiables o no, casi siempre devuelve que no son confiables.
