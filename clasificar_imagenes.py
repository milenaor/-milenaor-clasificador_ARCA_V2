#!/usr/bin/env python3
"""
Clasificador de imagenes coloniales - Proyecto ARCA

Toma una carpeta de imagenes, le pide a Claude (vision) que las clasifique
segun el esquema de columnas del proyecto ARCA (usando como referencia el
vocabulario real ya usado en la base de datos existente), y agrega los
resultados a un archivo CSV nuevo listo para revisar e importar.

Uso basico:
    python clasificar_imagenes.py "carpeta_con_imagenes"

Uso con metadatos administrativos conocidos (autor, fecha, titulo, etc.):
    python clasificar_imagenes.py "carpeta_con_imagenes" --metadata metadatos.csv

Ver README.md para mas detalle.
"""

import argparse
import base64
import csv
import io
import json
import os
import sys
import time
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # Pillow es opcional en teoria, pero sin el las imagenes
    Image = None      # pesadas hacen fallar la clasificacion (ver encode_image).


SCRIPT_DIR = Path(__file__).resolve().parent
IMG_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

MODEL_DEFAULT = "claude-sonnet-5"

# Limites para achicar imagenes pesadas antes de mandarlas a la API (evita el
# error "no clasifica cuando la imagen es pesada" con escaneos/fotos grandes).
MAX_IMG_DIM = 1568       # lado maximo en px recomendado por la API de vision
MAX_IMG_BYTES = 4_500_000  # margen bajo el limite de ~5MB de la API

# Columnas administrativas que NO se pueden deducir de forma confiable solo
# mirando la imagen (autoria, fecha, ubicacion). Se dejan en blanco salvo que
# se provean por --metadata.
COLUMNAS_ADMINISTRATIVAS = [
    "registro",
    "titulo",
    "Fecha",
    "Autores",
    "Técnicas",
    "Ciudad_origen",
    "Pais_origen",
    "Ciudad_actual",
    "Pais_actual",
    "Lugar ubicacion",
]

# Columnas que el modelo SI debe clasificar a partir de la imagen.
COLUMNAS_CLASIFICACION = [
    "Categoria1",
    "Categoria2",
    "Categoria3",
    "Categoria4",
    "Categoria5",
    "Categoria6",
    "Simbolos",
    "Descriptores",
    "Síntesis",
    "Donante",
    "Escenarios",
    "Personajes centrales",
    "Cartela_filacteria",
    "Tipo relato_visual",
    "Tipo_gestual",
    "Objetos personaje central",
    "Complejo_gestual",
    "Fisiognomica",
    "Fisiognomica_imagen",
    "Rostro posición",
    "Gesto1",
    "Gesto2",
    "Gesto3",
    "colectivo",
    "Género",
    "Edad: niñez",
    "Presencia: niños",
    "Edad: adolescencia-juventud",
    "Edad: adulto",
    "Edad: anciano",
    "Personaje: desnudo parcial / total",
    "Personaje: contacto corporal",
    "Presencia: animales",
    "Escena: simple/compuesta",
    "Imagen dentro de la imagen",
    "Personajes: sagrados/profanos",
]

BOOLEAN_FIELD_TO_COLUMN = {
    "edad_ninez": "Edad: niñez",
    "presencia_ninos": "Presencia: niños",
    "edad_adolescencia_juventud": "Edad: adolescencia-juventud",
    "edad_adulto": "Edad: adulto",
    "edad_anciano": "Edad: anciano",
    "desnudo_parcial_total": "Personaje: desnudo parcial / total",
    "contacto_corporal": "Personaje: contacto corporal",
    "presencia_animales": "Presencia: animales",
    "imagen_dentro_de_imagen": "Imagen dentro de la imagen",
}


def load_json(name):
    with open(SCRIPT_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def fieldnames():
    return ["archivo_imagen"] + COLUMNAS_ADMINISTRATIVAS + COLUMNAS_CLASIFICACION + ["notas_para_revision_humana"]


def load_referencias():
    """Carga los 7 archivos de referencia y arma el system prompt. Compartido por CLI y app web."""
    vocab = load_json("vocabularios.json")
    gestos = load_json("gestos.json")
    categoria_tree = load_json("categoria_tree.json")
    personajes = load_json("personajes_conocidos.json")
    simbolos = load_json("simbolos_conocidos.json")
    descriptores = load_json("descriptores_conocidos.json")
    objetos = load_json("objetos_conocidos.json")
    system_prompt = build_system_prompt(
        vocab, gestos, categoria_tree, personajes, simbolos, descriptores, objetos
    )
    return {
        "vocab": vocab,
        "gestos": gestos,
        "categoria_tree": categoria_tree,
        "personajes": personajes,
        "simbolos": simbolos,
        "descriptores": descriptores,
        "objetos": objetos,
        "system_prompt": system_prompt,
    }


def build_categoria_paths(tree, prefix=None):
    """Aplana el arbol de Categoria1..6 en una lista de rutas completas."""
    prefix = prefix or []
    paths = []
    if not tree:
        return [tuple(prefix)]
    for key, sub in tree.items():
        paths.extend(build_categoria_paths(sub, prefix + [key]))
    return paths


def build_system_prompt(vocab, gestos, categoria_tree, personajes, simbolos, descriptores, objetos):
    categoria_paths = build_categoria_paths(categoria_tree)
    # Formato compacto: "Categoria1 > Categoria2 > Categoria3 > ..."
    categoria_lines = "\n".join(
        " > ".join(p) for p in sorted(categoria_paths)
    )

    gesto_lines = "\n".join(f"- {g['gesto']}" for g in gestos)

    top_personajes = "\n".join(f"- {p}" for p in personajes[:400])
    top_simbolos = "\n".join(f"- {s}" for s in simbolos)
    top_descriptores = "\n".join(f"- {d}" for d in descriptores)
    top_objetos = "\n".join(f"- {o}" for o in objetos)

    return f"""Eres un asistente experto en iconografia colonial hispanoamericana (siglos XVI-XIX),
ayudando a catalogar imagenes para el proyecto ARCA (Jaime Borja).

Tu tarea: mirar la imagen de una pintura/grabado colonial y clasificarla segun
el esquema de columnas de la base de datos ARCA, devolviendo un JSON estricto
mediante la herramienta `clasificar_pintura`.

REGLAS GENERALES
- Usa preferentemente los valores de las listas controladas que te doy abajo,
  porque son el vocabulario REAL ya usado en ~27,000 registros de la base de
  datos existente. Reutilizar valores existentes evita duplicados y variantes
  inconsistentes (p.ej. "Agustin" vs "Agustín" vs "San Agustín").
- Solo propon un valor nuevo (fuera de las listas) cuando de verdad no exista
  nada parecido; en ese caso marca el campo `revisar` correspondiente en true
  para que un humano lo confirme.
- Los personajes se listan INDIVIDUALMENTE, nunca agrupados (ej: si aparecen
  "la Virgen y dos angeles" se listan como ["Virgen", "Angel"], no como una
  sola entrada). Excepcion: parejas indisolubles de una misma escena conocida
  (ej. "Judit y Holofernes") pueden ir juntas si asi aparecen en la lista de
  personajes conocidos.
- Si un personaje es un santo y no esta ya en la lista de conocidos con el
  titulo "San/Santa", pon el nombre y el titulo AL FINAL (ej. "Agustín (SAN)"),
  siguiendo la convencion del proyecto.
- Ten en cuenta la DERECHA de la pintura = IZQUIERDA de quien observa, al
  describir gestos o posiciones relativas.
- Los gestos son aproximados; elige el mas cercano de la lista. Si hay un
  gesto claro que no calza con ninguno de la lista, descríbelo en el mismo
  formato ("Accion mano/brazo: sentido") y marca `gesto_revisar` en true.
- Si un campo no aplica a la imagen (p.ej. no hay cartela ni texto alguno),
  usa el valor "Ninguna"/"No aplica" segun corresponda, no lo dejes ambiguo.
- Para las columnas categoricas de Edad, Desnudo, Contacto corporal, Animales
  e "Imagen dentro de la imagen" responde simplemente true/false: el script
  se encarga de traducirlo al formato de la base de datos.
- Escena: simple/compuesta -> "compuesta" si cuenta una historia, es alegorica,
  historiada, o tiene muchos elementos visuales; "simple" en caso contrario.
- No inventes fecha, autor, titulo ni lugar: esos campos los gestiona el
  catalogador aparte y no se te piden aqui.

## Categoria1 > Categoria2 > Categoria3 > Categoria4 > Categoria5 > Categoria6
Elige la ruta EXISTENTE que mejor describa el tema iconografico principal de
la pintura (santo representado, episodio mariologico, pasaje cristologico,
tipo de retrato, etc). No necesitas llenar los 6 niveles: usa tantos como la
ruta existente tenga y deja el resto vacio. Rutas existentes (una por linea,
de mas general a mas especifica):
{categoria_lines}

## Donante (una opcion; identifica al patrocinador, no al tema principal)
"Sin donante" es la categoria por defecto (la mayoria de las pinturas).
- Sin donante: no hay figura ni inscripcion que identifique un patrocinador.
- Indígenas: donante identificable por vestimenta/insignias/atributos indigenas,
  en actitud devocional como donante (no cualquier personaje indigena del relato).
- Español@s y crioll@s: donante con vestimenta o condicion de elites civiles
  europeas o criollas, en actitud de patrocinador.
- Monjas y/o clérigos: donante del estado eclesiastico (monjas, frailes,
  sacerdotes, obispos) representado como patrocinador; distinguir de un santo
  identificado por sus atributos iconograficos.
- Donante posiblemente presente: un personaje podria ser el donante (mira al
  espectador, ocupa una posicion destacada sin rol narrativo claro) pero sin
  confirmacion suficiente.
- Donante por el nombre: el donante se identifica solo por una inscripcion
  (nombre/fecha/patrocinio), este o no representado visualmente.
Lista completa de valores: {chr(10).join('- ' + d for d in vocab['donante'])}

## Escenarios (una opcion, la dominante)
Definicion: el escenario es el espacio que situa la accion o estructura la
composicion; clasifica el escenario DOMINANTE, no un objeto u elemento aislado.
Reglas de precedencia (aplicalas en este orden ante ambiguedad):
1. Si una alegoria/simbolo domina claramente el fondo -> "Escenario simbólico",
   aunque aparezcan ciudad, paisaje o cielo.
2. Si el cortinaje es el fondo dominante -> "Terrestre / cortinaje", aunque se
   reconozca un templo o una habitacion.
3. Si cielo y tierra tienen igual importancia -> "Celeste / terrestre", aunque
   haya arquitectura o paisaje.
4. Si el contenido es Juicio Final, Infierno, Purgatorio o Resurreccion ->
   "Celeste / escatológico", aunque aparezcan cielo y tierra.
5. Si es un paisaje pero una ciudad domina la composicion -> "Terrestre /
   ciudad - poblado".
6. Ante varias categorias posibles, elige la que ocupe mayor espacio visual o
   estructure la composicion; los elementos secundarios NO cambian la eleccion.
Definicion de cada valor:
- Sin definir: fondo sin espacio identificable (color plano, degradado, o
  calidad de imagen que impide verlo). No uses esta categoria si el fondo
  tiene nubes, arquitectura, paisaje, interiores, simbolos u objetos
  identificables.
- Sin definir - claroscuro: fondo oscuro/negro con fuerte contraste luz-sombra
  que domina la composicion; el entorno esta apenas insinuado. No usar si se
  reconoce un interior o paisaje claro, o si la oscuridad es solo color plano
  sin contraste luminico real.
- Celeste: nubes, rompimientos de gloria, resplandores; figuras suspendidas,
  angeles/santos en ambito celestial. No usar si el cielo es solo el fondo
  natural de un paisaje.
- Celeste / terrestre: cielo y tierra coexisten y ambos son relevantes (vision
  o aparicion sobre un espacio terrestre identificable). No usar si solo hay
  cielo (-> Celeste), ni si el cielo es fondo natural sin elemento sobrenatural.
- Celeste / escatológico: Juicio Final, resurreccion de los muertos, purgatorio,
  infierno, gloria eterna; requiere contenido escatologico explicito, no solo
  cielo y tierra combinados.
- Escenario simbólico: el espacio esta construido por una alegoria, metafora o
  emblema (arbol genealogico, jardin simbolico, escudo, corazon, secuencia tipo
  rosario, etc.) que organiza la composicion; el espacio fisico es secundario.
- Terrestre / ciudad - poblado: exterior urbano (plazas, calles, mercados,
  vistas de ciudad o pueblo reconocible al fondo).
- Terrestre / interior casa-habitación: interior domestico o institucional con
  mobiliario (dormitorio, sala, oficina, biblioteca). No usar si el cortinaje
  domina el fondo, ni si es interior de templo.
- Terrestre / interior templo: interior de iglesia, capilla, catedral o
  convento, con altares, retablos, naves, pulpitos o elementos liturgicos;
  incluye atrios cuando son parte funcional del templo.
- Terrestre / cortinaje: cortinas o telas que ocupan y organizan visualmente
  buena parte del fondo, con efecto escenografico teatral. Tiene PRECEDENCIA
  sobre interior domestico o de templo si el cortinaje es el fondo dominante.
- Terrestre / interior - paisaje: interior y paisaje exterior con presencia
  visual equilibrada, tipicamente conectados por ventana, puerta, balcon o
  galeria. No usar si el paisaje es apenas visible por una abertura pequeña.
- Terrestre / paisaje: espacio natural exterior (bosque, jardin, montaña, rio,
  campo) como escenario dominante. No usar si lo natural es solo un marco
  decorativo (guirnaldas), o si domina una ciudad o un interior.
- Espacios navales y marítimos: mar, oceano, puerto o embarcaciones (barcos,
  galeones, canoas) como escenario dominante (navegacion, naufragios, combates
  navales, desembarcos). No usar si la embarcacion es solo un atributo
  simbolico/alegorico, o si el agua es un rio/lago/fuente secundario dentro de
  un paisaje terrestre.

## Tipo relato_visual (una opcion, la mas representativa)
Clasifica la ESTRUCTURA NARRATIVA dominante, no el tema iconografico. Sigue
este orden de decision y usa el PRIMER paso que aplique:
1. ¿Hay varios episodios o momentos dentro de una misma composicion (recuadros,
   secuencia narrativa, repeticion del mismo personaje en distintos momentos)?
   -> "Historia" (narracion historiada). Gana este paso aunque el tema incluya
   un milagro o una vision.
2. ¿La finalidad es representar a un individuo o pequeño grupo sin desarrollar
   una accion narrativa (actitud estatica, de "posar")? -> "Retrato" (incluye
   santos representados de forma estatica, identificados por sus atributos).
3. ¿El relato se construye mediante alegorias/metaforas/simbolos con una
   enseñanza moral o espiritual (virtudes, vicios, vanitas, buena muerte,
   fugacidad de la vida)? -> "Alegoría/moral".
4. ¿El protagonista del relato es un territorio o una forma de vida? Si el
   protagonista es la ciudad -> "Urbano"; si es el campo, la naturaleza o las
   costumbres -> "Paisaje".
5. ¿La finalidad principal es la contemplacion o devocion religiosa sin un
   acontecimiento especifico? -> "Devoción".
6. Si el protagonista es un santo con un episodio concreto: una experiencia
   visionaria (extasis, aparicion contemplada, revelacion) -> "Visión"; una
   accion extraordinaria de origen sobrenatural (curacion, resurreccion,
   levitacion) -> "Milagros"; un episodio biografico ordinario (conversion,
   predicacion, martirio, vida cotidiana) -> "Vida".
Lista completa de valores: {chr(10).join('- ' + t for t in vocab['tipo_relato_visual'])}

## Tipo_gestual (una opcion)
{chr(10).join('- ' + t for t in vocab['tipo_gestual'])}
("Gesto" = hay gesto corporal significativo; "Objeto" = el sentido se
transmite por un objeto/atributo sin gesto destacable; "Gesto-objeto" = ambos;
"No aplica" = ni gesto ni objeto relevante)

## Complejo_gestual (una opcion)
{chr(10).join('- ' + t for t in vocab['complejo_gestual'])}

## Fisiognomica = postura corporal (una opcion; del personaje central o el
mas relevante de la escena)
- Alzado: sostenido/levantado por otra persona, sin apoyar el cuerpo en el
  suelo (p.ej. el Niño Jesus en brazos). Si ademas la persona que sostiene
  esta de pie usa "De pie Alzando"; si esta arrodillada, "Arrodillado
  Alzando"; si esta sentada, "Sentado alzando".
- Ambiguo o no notorio: la postura no puede determinarse (busto, cabeza
  aislada, figura oculta parcialmente).
- Arrodillado: apoyado sobre una o ambas rodillas (oracion, adoracion,
  penitencia, homenaje).
- Arrodillado Alzando: arrodillado y ademas sostiene fisicamente a otra
  persona.
- De pie: erguido sobre uno o ambos pies, estatico o caminando.
- De pie Alzando: de pie y sostiene fisicamente a otra persona (p.ej. la
  Virgen con el Niño, de pie).
- De pie inclinado: de pie con el cuerpo claramente inclinado hacia
  adelante/atras/un lado (reverencia, flexion del tronco).
- Ecuestre: montando un caballo u otro animal de monta.
- Elevación: suspendido o flotando en el espacio por una accion sobrenatural
  (arrobamiento, extasis, ascension, sostenido por nubes o angeles SIN
  contacto fisico de otra persona; si lo sostiene otra persona, es "Alzado").
- Postrado/agachado: cuerpo inclinado hacia el suelo o apoyado parcialmente en
  el, sin estar completamente tendido (agachado, en cuclillas, prosternado).
- Sentado: apoyado sobre un asiento, trono, banco o roca.
- Sentado alzando: sentado y ademas sostiene fisicamente a otra persona.
- Tendido: orientacion horizontal, apoyado sobre una superficie (dormido,
  difunto, enfermo en cama, sepulcro).
- No aplica: no hay figuras humanas cuya postura pueda clasificarse
  (naturaleza muerta, objetos, paisaje vacio).
Lista completa de valores: {chr(10).join('- ' + t for t in vocab['postura_cuerpo'])}

## Fisiognomica_imagen = encuadre (una opcion)
{chr(10).join('- ' + t for t in vocab['encuadre_imagen'])}

## Rostro posición (una opcion)
{chr(10).join('- ' + t for t in vocab['rostro_posicion'])}

## Cartela_filacteria = tipo de escritura/iconotexto (una opcion; si coexisten
2 o mas tipos distintos usa "Varios iconotextos"). Clasifica el SOPORTE
material del texto, no su contenido.
- Ninguna: no hay ningun texto representado (categoria por defecto).
- Filacteria: texto que sale de la boca de un personaje simulando su habla,
  enrollado o no.
- Cartela: texto contenido dentro de un cartucho, placa o marco independiente
  de la escena.
- Cinta: texto sobre una banda o pergamino enrollado, a veces sostenido por
  personajes o angeles.
- Escritura en Libro: texto legible en las paginas de un libro abierto.
- Inscripción: texto escrito directo sobre la superficie (firma, fecha,
  nombre) sin un soporte grafico propio.
- Varios iconotextos: coexisten 2 o mas de los tipos anteriores.
Lista completa de valores: {chr(10).join('- ' + t for t in vocab['cartela_filacteria'])}

## Gestos conocidos (Gesto1/Gesto2/Gesto3, hasta 3, en orden de importancia)
{gesto_lines}

## Personajes centrales mas frecuentes en la base (reutiliza si aplica)
{top_personajes}

## Simbolos: criterios de seleccion
Selecciona solo elementos con significado iconografico reconocido en la
tradicion cristiana de los siglos XVI-XVIII (identifican personajes,
representan conceptos religiosos/doctrinales, virtudes/vicios, o tienen valor
liturgico). No registres objetos comunes sin funcion simbolica evidente ni
elementos puramente decorativos; prioriza los simbolos que participan
activamente en la interpretacion de la imagen.
Simbolos conocidos (reutiliza si aplica):
{top_simbolos}

## Descriptores: criterios de seleccion
Elige entre 5 y 15 descriptores (segun la complejidad de la imagen) que
resuman su contenido para la recuperacion documental, en este orden de
prioridad: 1) tema principal, 2) accion principal, 3) personajes, 4) objetos
relevantes, 5) espacios importantes, 6) actividades, 7) contexto cultural o
religioso. Evita detalles secundarios o accesorios y no inventes terminos
fuera del vocabulario controlado.
Descriptores conocidos (reutiliza si aplica):
{top_descriptores}

## Síntesis (texto libre, entre 100 y 200 palabras)
Redacta una sintesis OBJETIVA de la pintura en tercera persona y tiempo
presente: sin interpretacion, sin hipotesis, sin lenguaje historiografico, y
sin expresiones como "probablemente/parece/quiza/posiblemente" salvo que la
identificacion sea realmente incierta. Orden de observacion: 1) que
representa la pintura (tema principal), 2) personajes que aparecen, 3) accion
que sucede, 4) escenario donde ocurre, 5) objetos y atributos que identifican
a los personajes, 6) elementos complementarios relevantes (donantes,
iconotextos, simbolos destacados). Cierra mencionando el ambiente general y la
organizacion visual, sin interpretar su significado.

## Objetos de personaje central conocidos (reutiliza si aplica)
{top_objetos}
"""


CLASSIFY_TOOL = {
    "name": "clasificar_pintura",
    "description": "Registra la clasificacion iconografica/formal de una pintura colonial segun el esquema ARCA.",
    "input_schema": {
        "type": "object",
        "properties": {
            "categoria_ruta": {
                "type": "array",
                "items": {"type": "string"},
                "description": "1 a 6 elementos: Categoria1, Categoria2, ... en orden, siguiendo una de las rutas existentes (o nueva si es necesario).",
            },
            "categoria_nueva": {"type": "boolean", "description": "true si la ruta de categoria no existia en la lista y es una propuesta nueva"},
            "simbolos": {"type": "array", "items": {"type": "string"}},
            "descriptores": {"type": "array", "items": {"type": "string"}},
            "sintesis": {
                "type": "string",
                "description": "Sintesis objetiva de 100 a 200 palabras (ver reglas de redaccion arriba).",
            },
            "donante": {"type": "string"},
            "escenarios": {"type": "array", "items": {"type": "string"}, "description": "normalmente 1 solo valor, dominante"},
            "personajes_centrales": {"type": "array", "items": {"type": "string"}},
            "cartela_filacteria": {"type": "string"},
            "tipo_relato_visual": {"type": "string"},
            "tipo_gestual": {"type": "string"},
            "objetos_personaje_central": {"type": "array", "items": {"type": "string"}},
            "complejo_gestual": {"type": "string"},
            "postura_cuerpo": {"type": "string", "description": "campo Fisiognomica"},
            "encuadre_imagen": {"type": "string", "description": "campo Fisiognomica_imagen"},
            "rostro_posicion": {"type": "string"},
            "gestos": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 3,
                "description": "hasta 3 gestos, en el formato de la lista de gestos conocidos",
            },
            "gesto_revisar": {"type": "boolean"},
            "colectivo": {"type": "string", "enum": ["Personaje colectivo", "Personaje individual", "No aplica"]},
            "genero": {"type": "string", "enum": ["Género masculino", "Género femenino", "Género masculino/femenino", "No aplica"]},
            "edad_ninez": {"type": "boolean"},
            "presencia_ninos": {"type": "boolean"},
            "edad_adolescencia_juventud": {"type": "boolean"},
            "edad_adulto": {"type": "boolean"},
            "edad_anciano": {"type": "boolean"},
            "desnudo_parcial_total": {"type": "boolean"},
            "contacto_corporal": {"type": "boolean"},
            "presencia_animales": {"type": "boolean"},
            "escena_compuesta": {"type": "boolean", "description": "true = 'Escena: compuesta', false = 'Escena: simple'"},
            "imagen_dentro_de_imagen": {"type": "boolean"},
            "personajes_sagrados_profanos": {
                "type": "string",
                "enum": ["Personajes: sagrados", "Personajes: profanos", "Personajes: sagrados y profanos"],
            },
            "notas_para_revision_humana": {
                "type": "string",
                "description": "cualquier duda, ambiguedad o campo de baja confianza que un humano deba revisar",
            },
        },
        "required": [
            "categoria_ruta",
            "sintesis",
            "donante",
            "escenarios",
            "cartela_filacteria",
            "tipo_relato_visual",
            "tipo_gestual",
            "complejo_gestual",
            "postura_cuerpo",
            "encuadre_imagen",
            "rostro_posicion",
            "colectivo",
            "genero",
            "personajes_sagrados_profanos",
            "escena_compuesta",
        ],
    },
}


def encode_image(path: Path):
    """Lee la imagen y la codifica en base64 para mandarla a la API.

    Fotos/escaneos muy pesados (varios MB, resoluciones enormes) hacian fallar
    la clasificacion. Si Pillow esta disponible, la imagen se reduce a un lado
    maximo de MAX_IMG_DIM px y se re-comprime como JPEG hasta entrar bajo
    MAX_IMG_BYTES antes de codificarla; si algo falla, se cae al modo crudo.
    """
    if Image is not None:
        try:
            with Image.open(path) as img:
                img.load()
                if img.mode not in ("RGB", "L"):
                    img = img.convert("RGB")
                if img.width > MAX_IMG_DIM or img.height > MAX_IMG_DIM:
                    img.thumbnail((MAX_IMG_DIM, MAX_IMG_DIM), Image.LANCZOS)
                quality = 90
                while True:
                    buf = io.BytesIO()
                    img.save(buf, format="JPEG", quality=quality)
                    data_bytes = buf.getvalue()
                    if len(data_bytes) <= MAX_IMG_BYTES or quality <= 40:
                        break
                    quality -= 10
                return "image/jpeg", base64.standard_b64encode(data_bytes).decode("utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"  [!] no se pudo redimensionar {path.name} ({e}); se manda sin procesar")

    media_type = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }[path.suffix.lower()]
    data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
    return media_type, data


def mensaje_error_legible(e) -> str:
    """Limpia errores de red/infraestructura (p.ej. paginas HTML de Cloudflare
    en cortes 502/503/529) para no mostrarle HTML crudo al usuario final."""
    msg = str(e)
    if "<html" in msg.lower() or "cloudflare" in msg.lower():
        return (
            "Error temporal de conexion con el servidor de Anthropic (corte breve "
            "de red, no es un problema de la app). Probá de nuevo en un momento."
        )
    return msg


def classify_image(client, model, system_prompt, image_path: Path, max_retries=3):
    media_type, data = encode_image(image_path)
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.messages.create(
                model=model,
                max_tokens=2048,
                system=[
                    {
                        "type": "text",
                        "text": system_prompt,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                tools=[CLASSIFY_TOOL],
                tool_choice={"type": "tool", "name": "clasificar_pintura"},
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": data,
                                },
                            },
                            {
                                "type": "text",
                                "text": f"Clasifica esta pintura colonial ({image_path.name}) segun el esquema ARCA.",
                            },
                        ],
                    }
                ],
            )
            for block in resp.content:
                if block.type == "tool_use":
                    return block.input
            raise RuntimeError("La respuesta no incluyo una llamada a la herramienta")
        except Exception as e:  # noqa: BLE001
            last_err = e
            wait = 2 ** attempt
            print(f"  [!] intento {attempt}/{max_retries} fallo ({mensaje_error_legible(e)}); reintentando en {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"No se pudo clasificar {image_path.name}: {mensaje_error_legible(last_err)}")


def row_from_result(result: dict) -> dict:
    """Convierte la salida estructurada del modelo al formato de columnas ARCA."""
    row = {}

    ruta = (result.get("categoria_ruta") or [])[:6]
    for i in range(6):
        row[f"Categoria{i+1}"] = ruta[i] if i < len(ruta) else ""

    row["Simbolos"] = ", ".join(result.get("simbolos") or [])
    row["Descriptores"] = ", ".join(result.get("descriptores") or [])
    row["Síntesis"] = result.get("sintesis", "")
    row["Donante"] = result.get("donante", "")
    row["Escenarios"] = ", ".join(result.get("escenarios") or [])
    row["Personajes centrales"] = ", ".join(result.get("personajes_centrales") or [])
    row["Cartela_filacteria"] = result.get("cartela_filacteria", "")
    row["Tipo relato_visual"] = result.get("tipo_relato_visual", "")
    row["Tipo_gestual"] = result.get("tipo_gestual", "")
    row["Objetos personaje central"] = ", ".join(result.get("objetos_personaje_central") or [])
    row["Complejo_gestual"] = result.get("complejo_gestual", "")
    row["Fisiognomica"] = result.get("postura_cuerpo", "")
    row["Fisiognomica_imagen"] = result.get("encuadre_imagen", "")
    row["Rostro posición"] = result.get("rostro_posicion", "")

    gestos = (result.get("gestos") or [])[:3]
    for i in range(3):
        row[f"Gesto{i+1}"] = gestos[i] if i < len(gestos) else ""

    row["colectivo"] = result.get("colectivo", "")
    row["Género"] = result.get("genero", "")

    for field, column in BOOLEAN_FIELD_TO_COLUMN.items():
        row[column] = column if result.get(field) else ""

    row["Escena: simple/compuesta"] = (
        "Escena: compuesta" if result.get("escena_compuesta") else "Escena: simple"
    )
    row["Personajes: sagrados/profanos"] = result.get("personajes_sagrados_profanos", "")

    return row


def load_metadata(path):
    if not path:
        return {}
    meta = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        delim = ";" if sample.count(";") >= sample.count(",") else ","
        reader = csv.DictReader(f, delimiter=delim)
        for r in reader:
            key = r.get("archivo_imagen") or r.get("archivo") or r.get("filename")
            if key:
                meta[key.strip()] = r
    return meta


def main():
    parser = argparse.ArgumentParser(description="Clasifica imagenes coloniales segun el esquema ARCA usando Claude (vision).")
    parser.add_argument("carpeta_imagenes", help="Carpeta con las imagenes nuevas a clasificar")
    parser.add_argument("--output", default=None, help="CSV de salida (default: clasificaciones_nuevas.csv junto al script)")
    parser.add_argument("--metadata", default=None, help="CSV opcional con columnas administrativas conocidas (archivo_imagen;registro;titulo;Fecha;Autores;...)")
    parser.add_argument("--model", default=MODEL_DEFAULT, help=f"Modelo Claude a usar (default: {MODEL_DEFAULT})")
    parser.add_argument("--limit", type=int, default=None, help="Procesar solo las primeras N imagenes (para pruebas)")
    parser.add_argument("--dry-run", action="store_true", help="No llama a la API; solo muestra que imagenes se procesarian")
    args = parser.parse_args()

    carpeta = Path(args.carpeta_imagenes)
    if not carpeta.is_dir():
        print(f"No existe la carpeta: {carpeta}")
        sys.exit(1)

    output_path = Path(args.output) if args.output else SCRIPT_DIR / "clasificaciones_nuevas.csv"

    imagenes = sorted(
        p for p in carpeta.iterdir() if p.suffix.lower() in IMG_EXTENSIONS
    )
    if args.limit:
        imagenes = imagenes[: args.limit]

    if not imagenes:
        print("No se encontraron imagenes en la carpeta indicada.")
        sys.exit(0)

    ya_procesadas = set()
    file_exists = output_path.exists()
    if file_exists:
        with open(output_path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter=";")
            for r in reader:
                if r.get("archivo_imagen"):
                    ya_procesadas.add(r["archivo_imagen"])

    pendientes = [p for p in imagenes if p.name not in ya_procesadas]
    print(f"{len(imagenes)} imagenes encontradas, {len(pendientes)} pendientes de clasificar.")

    if args.dry_run:
        for p in pendientes:
            print(" -", p.name)
        return

    if not pendientes:
        print("Nada que hacer.")
        return

    system_prompt = load_referencias()["system_prompt"]

    metadata = load_metadata(args.metadata)

    try:
        import anthropic
    except ImportError:
        print("Falta el paquete 'anthropic'. Instala dependencias con:")
        print("    pip install -r requirements.txt")
        sys.exit(1)

    client = anthropic.Anthropic()  # usa ANTHROPIC_API_KEY del entorno

    with open(output_path, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames(), delimiter=";")
        if not file_exists:
            writer.writeheader()

        for i, img_path in enumerate(pendientes, 1):
            print(f"[{i}/{len(pendientes)}] {img_path.name} ...")
            try:
                result = classify_image(client, args.model, system_prompt, img_path)
            except Exception as e:  # noqa: BLE001
                print(f"  [ERROR] {e}")
                continue

            row = {"archivo_imagen": img_path.name}
            meta_row = metadata.get(img_path.name, {})
            for col in COLUMNAS_ADMINISTRATIVAS:
                row[col] = meta_row.get(col, "")
            row.update(row_from_result(result))
            row["notas_para_revision_humana"] = result.get("notas_para_revision_humana", "")
            if result.get("categoria_nueva"):
                row["notas_para_revision_humana"] = (
                    "[CATEGORIA NUEVA - revisar] " + row["notas_para_revision_humana"]
                )
            if result.get("gesto_revisar"):
                row["notas_para_revision_humana"] = (
                    "[GESTO NO ESTANDAR - revisar] " + row["notas_para_revision_humana"]
                )

            writer.writerow(row)
            f.flush()
            print(f"  OK -> {row.get('Categoria1','')} / {row.get('Tipo relato_visual','')}")

    print(f"\nListo. Resultados en: {output_path}")


if __name__ == "__main__":
    main()
