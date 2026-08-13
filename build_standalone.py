#!/usr/bin/env python3
"""Genera index_iteracion2.html como pagina 100% estatica (sin backend),
embebiendo los JSON de referencia y portando toda la logica de
clasificar_imagenes.py (prompt enriquecido, esquema, resize de imagenes) a JS."""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\amile\OneDrive\Desktop\Proyecto ARCA 2026\arca-clasificador")


def load_compact(name):
    data = json.load(open(ROOT / name, encoding="utf-8"))
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


VOCABULARIOS_JS = load_compact("vocabularios.json")
GESTOS_JS = load_compact("gestos.json")
CATEGORIA_TREE_JS = load_compact("categoria_tree.json")
PERSONAJES_JS = load_compact("personajes_conocidos.json")
SIMBOLOS_JS = load_compact("simbolos_conocidos.json")
DESCRIPTORES_JS = load_compact("descriptores_conocidos.json")
OBJETOS_JS = load_compact("objetos_conocidos.json")

HEAD = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Clasificador ARCA - Iteración 2</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&family=Poppins:wght@300;400;500;600&display=swap" rel="stylesheet" />
<style>
  :root {
    /* Paleta: Midnight navy / Fresco Blue / Terracotta / Olive Green / Cream / Antique Gold */
    --navy: #223348;
    --fresco: #7397A8;
    --terracotta: #C97B5A;
    --olive: #53694D;
    --cream: #F6F0E6;
    --gold: #AB8A3B;

    --bg: var(--cream);
    --panel: #ffffff;
    --ink: var(--navy);
    --muted: #5c6f78;
    --border: #ded2ba;
    --accent: var(--terracotta);
    --accent-ink: #ffffff;
    --ok: var(--olive);
    --warn: var(--gold);
    --err: #a8402e;

    --font-serif: "Playfair Display", Georgia, "Iowan Old Style", "Palatino Linotype", serif;
    --font-sans: "Poppins", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: var(--font-sans);
    background: var(--bg);
    color: var(--ink);
  }
  h1, h2, h3, legend, .filename { font-family: var(--font-serif); }
  header {
    background: var(--navy);
    color: #ffffff;
    padding: 1.25rem 1.5rem;
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    justify-content: space-between;
    align-items: center;
  }
  header h1 { margin: 0; font-size: 1.3rem; font-weight: 600; }
  header p { margin: 0; font-size: 0.9rem; opacity: 0.85; }
  #status-bar { display: flex; align-items: center; }
  .dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; background: #5c6f78; }
  .dot.ok { background: #8fbf85; }
  .dot.err { background: #e2a08e; }
  main { max-width: 1180px; margin: 0 auto; padding: 1.25rem; }
  .panel { background: var(--panel); border: 1px solid var(--border); border-radius: 16px; box-shadow: 0 18px 50px rgba(34,28,20,0.08); padding: 1rem; }
  #aviso {
    background: #FBF3DE;
    border: 1px solid #e3cf94;
    border-radius: 14px;
    padding: 1rem 1.1rem;
    margin-bottom: 1.2rem;
    color: var(--ink);
  }
  #aviso h2 { margin: 0 0 0.3rem; font-size: 1.1rem; color: var(--navy); }
  #aviso .aviso-sub { margin: 0 0 0.9rem; font-size: 0.85rem; opacity: 0.9; }
  #aviso .steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.75rem; }
  #aviso .step { background: #fffdf6; border: 1px solid #e3cf94; border-radius: 12px; padding: 0.75rem 0.85rem; }
  #aviso .step .step-num {
    display: inline-flex; align-items: center; justify-content: center;
    width: 22px; height: 22px; border-radius: 50%; background: var(--terracotta); color: #fff;
    font-family: var(--font-serif); font-size: 0.78rem; font-weight: 700; margin-bottom: 0.4rem;
  }
  #aviso .step p { margin: 0; font-size: 0.82rem; line-height: 1.35; color: var(--ink); }
  #aviso .aviso-foot { margin: 0.9rem 0 0; font-size: 0.76rem; opacity: 0.85; }
  #dropzone {
    border: 2px dashed var(--border);
    background: #fffdf7;
    border-radius: 16px;
    text-align: center;
    padding: 2rem 1rem;
    cursor: pointer;
    transition: border-color .15s, background .15s;
    color: var(--muted);
  }
  #dropzone.drag { border-color: var(--accent); background: #fff5ea; }
  #dropzone strong { display: block; font-size: 1rem; margin-bottom: 0.5rem; }
  #toolbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; margin: 1rem 0; }
  .toolbar-left { display:flex; flex-wrap: wrap; gap:0.75rem; align-items:center; }
  button { font: inherit; border: none; border-radius: 10px; padding: 0.7rem 1rem; cursor: pointer; background: var(--accent); color: var(--accent-ink); transition: transform .15s ease, opacity .15s ease; }
  button.secondary { background: var(--panel); color: var(--ink); border: 1px solid var(--border); }
  button.small { padding: 0.55rem 0.9rem; font-size: 0.9rem; }
  button:disabled { opacity: 0.55; cursor: not-allowed; transform: none; }
  #grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 1rem; }
  .card { border-radius: 18px; overflow: hidden; border: 1px solid var(--border); background: var(--panel); display: flex; flex-direction: column; }
  .thumb-row { display: flex; gap: 1rem; padding: 1rem; align-items: center; border-bottom: 1px solid var(--border); }
  .thumb { width: 90px; height: 90px; object-fit: cover; border-radius: 14px; background: #f4f0e8; }
  .meta { min-width: 0; flex: 1; }
  .filename { font-weight: 700; font-size: 0.94rem; word-break: break-word; }
  .badge { display:inline-flex; align-items:center; justify-content:center; border-radius:999px; padding:0.22rem 0.7rem; font-size:0.76rem; line-height:1; color:#fff; margin-top:0.4rem; }
  .badge.pendiente { background: var(--muted); }
  .badge.clasificando { background: var(--warn); }
  .badge.listo { background: var(--fresco); }
  .badge.guardado { background: var(--ok); }
  .badge.error { background: var(--err); }
  .badge.duplicado { background: var(--navy); }
  .toggle-link { display:inline-block; margin-top:0.65rem; color: var(--accent); cursor:pointer; font-size:0.82rem; }
  .body { display:none; padding: 1rem; gap: 1rem; flex-direction: column; }
  .card.expanded .body { display:flex; }
  .field { margin-bottom: 0.75rem; }
  .field label { display:block; margin-bottom:0.25rem; font-size:0.78rem; color:var(--muted); }
  .field input[type=text], .field select, .field textarea { width:100%; font:inherit; border:1px solid var(--border); border-radius:10px; padding:0.65rem 0.75rem; background:#fff; color:var(--ink); }
  .field textarea { resize:vertical; min-height:82px; }
  .field.checkbox { display:flex; align-items:center; gap:0.5rem; }
  .field.checkbox label { margin:0; color:var(--ink); font-size:0.88rem; }
  fieldset { border:1px solid var(--border); border-radius:14px; padding:0.95rem; margin:0; }
  legend { font-size:0.82rem; font-weight:700; color:var(--accent); padding:0 0.25rem; }
  .checkbox-grid { display:grid; grid-template-columns:1fr 1fr; gap:0.65rem 1rem; }
  .actions { display:flex; justify-content:space-between; gap:0.75rem; padding:1rem; border-top:1px solid var(--border); flex-wrap:wrap; }
  .error-msg { color: var(--err); font-size:0.88rem; }
  #empty-hint { color: var(--muted); text-align:center; padding:2rem 0; font-size:0.95rem; }
  #apikey-bar { display:grid; grid-template-columns: auto minmax(200px,1fr) auto auto auto; gap:0.75rem; align-items:center; background:#FBF3DE; border:1px solid var(--border); border-radius:16px; padding:1rem; margin-bottom:1.2rem; }
  .apikey-label { display:flex; flex-direction:column; gap:0.2rem; }
  .apikey-label label { color: var(--ink); font-size:0.9rem; font-weight:600; }
  #apikey-hint { font-size:0.78rem; color: var(--muted); }
  #apikey-hint.hint-ok { color: var(--ok); }
  #apikey-bar input { width:100%; border:1px solid var(--border); border-radius:12px; padding:0.7rem 0.85rem; background:#fff; }
  #apikey-msg { grid-column: 1 / -1; color: var(--ok); font-size:0.86rem; }
  @media (max-width: 720px) {
    #apikey-bar { grid-template-columns: 1fr; }
    .actions { flex-direction: column; }
  }
</style>
</head>
<body>
<header>
  <div>
    <h1>Clasificador ARCA / Iteración 2</h1>
    <p>Interfaz para clasificar y revisar metadatos de imágenes coloniales.</p>
  </div>
  <div id="status-bar">
    <span class="dot" id="status-dot" title="Verificando..."></span>
  </div>
</header>
<main>
  <section id="apikey-bar">
    <div class="apikey-label">
      <label for="apikey-input">API key de Anthropic</label>
      <span id="apikey-hint">Pegar tu API key a continuación</span>
    </div>
    <input type="password" id="apikey-input" placeholder="sk-ant-..." autocomplete="off" />
    <button class="small" id="btn-apikey-guardar">Guardar</button>
    <button class="small secondary" id="btn-apikey-mostrar" type="button">Mostrar</button>
    <button class="small secondary" id="btn-apikey-borrar" type="button">Borrar</button>
    <div id="apikey-msg"></div>
  </section>

  <div id="aviso">
    <h2>Cómo funciona</h2>
    <p class="aviso-sub">Clasifica automáticamente pinturas coloniales según el esquema del proyecto ARCA, usando IA (Claude, de Anthropic). Funciona completamente en su navegador: no hay servidor ni se guarda nada en disco.</p>
    <div class="steps">
      <div class="step"><span class="step-num">1</span><p>Pegue su API key de Anthropic arriba y guárdela.</p></div>
      <div class="step"><span class="step-num">2</span><p>Suba las imágenes que desea clasificar (arrastrándolas o haciendo clic). Admite los formatos jpg, jpeg, png, webp y gif; las imágenes pesadas se optimizan automáticamente antes de enviarse, así que no es necesario preocuparse por el tamaño.</p></div>
      <div class="step"><span class="step-num">3</span><p>Cada imagen se clasifica automáticamente. Revise los campos sugeridos, corrija lo que sea necesario y presione "Guardar".</p></div>
      <div class="step"><span class="step-num">4</span><p>Cuando termine de revisar, descargue el CSV con todo lo clasificado.</p></div>
    </div>
    <p class="aviso-foot">Su API key queda guardada únicamente en el <code>localStorage</code> de este navegador, y las imágenes se procesan en memoria; nada se sube a ningún servidor ni se guarda en disco.</p>
  </div>

  <div class="panel">
    <div id="dropzone">
      <strong>Arrastra imágenes aquí</strong>
      <span>O haga clic para seleccionar archivos</span>
      <div style="margin-top:0.6rem; font-size:0.82rem; color:var(--muted);">jpg, jpeg, png, webp, gif</div>
      <input type="file" id="file-input" multiple accept=".jpg,.jpeg,.png,.webp,.gif" />
    </div>

    <div id="toolbar">
      <div class="toolbar-left">
        <div id="toolbar-info">0 imágenes cargadas</div>
      </div>
      <div style="display:flex; gap:0.6rem; flex-wrap:wrap;">
        <button class="secondary" id="btn-clasificar-todas">Clasificar pendientes</button>
        <button class="secondary" id="btn-guardar-todas">Guardar todas</button>
        <button id="btn-descargar-csv">Descargar CSV</button>
      </div>
    </div>
  </div>

  <div id="grid"></div>
  <div id="empty-hint">Aún no cargaste imágenes.</div>
</main>
<script>
"""

FOOTER = """
</script>
</body>
</html>
"""

JS_BODY = r"""
/* ============================================================
   Datos de referencia embebidos (antes vivian en archivos .json
   servidos por Flask / cargados por fetch; ahora van adentro del
   mismo HTML para que la pagina funcione sin ningun servidor).
   ============================================================ */
const VOCAB_RAW = __VOCABULARIOS_JSON__;
const GESTOS_RAW = __GESTOS_JSON__;
const CATEGORIA_TREE_RAW = __CATEGORIA_TREE_JSON__;
const PERSONAJES_RAW = __PERSONAJES_JSON__;
const SIMBOLOS_RAW = __SIMBOLOS_JSON__;
const DESCRIPTORES_RAW = __DESCRIPTORES_JSON__;
const OBJETOS_RAW = __OBJETOS_JSON__;

const ANTHROPIC_MODEL = "claude-sonnet-5";

// Limites para achicar imagenes pesadas antes de mandarlas a la API
// (mismo criterio que encode_image() en clasificar_imagenes.py).
const MAX_IMG_DIM = 1568;
const MAX_IMG_BYTES = 4500000;

const COLUMNAS_ADMINISTRATIVAS = [
  "registro", "titulo", "Fecha", "Autores", "Técnicas", "Ciudad_origen",
  "Pais_origen", "Ciudad_actual", "Pais_actual", "Lugar ubicacion",
];

const COLUMNAS_CLASIFICACION = [
  "Categoria1", "Categoria2", "Categoria3", "Categoria4", "Categoria5", "Categoria6",
  "Simbolos", "Descriptores", "Síntesis", "Donante", "Escenarios", "Personajes centrales",
  "Cartela_filacteria", "Tipo relato_visual", "Tipo_gestual", "Objetos personaje central",
  "Complejo_gestual", "Fisiognomica", "Fisiognomica_imagen", "Rostro posición",
  "Gesto1", "Gesto2", "Gesto3", "colectivo", "Género",
  "Edad: niñez", "Presencia: niños", "Edad: adolescencia-juventud", "Edad: adulto", "Edad: anciano",
  "Personaje: desnudo parcial / total", "Personaje: contacto corporal", "Presencia: animales",
  "Escena: simple/compuesta", "Imagen dentro de la imagen", "Personajes: sagrados/profanos",
];

function fieldnames() {
  // El CSV descargado solo trae las columnas visibles en la interfaz: si un
  // campo esta oculto (fieldset MOSTRAR_* en false, o "hidden: true" en
  // CLASS_FIELDS) no se incluye, aunque igual se haya clasificado con IA.
  const cols = ["archivo_imagen"];
  if (MOSTRAR_METADATOS_OPCIONALES) cols.push(...COLUMNAS_ADMINISTRATIVAS);
  if (MOSTRAR_CATEGORIA) cols.push("Categoria1", "Categoria2", "Categoria3", "Categoria4", "Categoria5", "Categoria6");
  const ocultosClasificacion = new Set(CLASS_FIELDS.filter(f => f.hidden).map(f => f.key));
  COLUMNAS_CLASIFICACION.forEach(col => {
    if (col.startsWith("Categoria")) return; // ya se resolvio arriba segun MOSTRAR_CATEGORIA
    if (ocultosClasificacion.has(col)) return;
    cols.push(col);
  });
  cols.push("notas_para_revision_humana");
  return cols;
}

const CLASSIFY_TOOL = {
  name: "clasificar_pintura",
  description: "Registra la clasificacion iconografica/formal de una pintura colonial segun el esquema ARCA.",
  input_schema: {
    type: "object",
    properties: {
      categoria_ruta: {
        type: "array",
        items: { type: "string" },
        description: "1 a 6 elementos: Categoria1, Categoria2, ... en orden, siguiendo una de las rutas existentes (o nueva si es necesario).",
      },
      categoria_nueva: { type: "boolean", description: "true si la ruta de categoria no existia en la lista y es una propuesta nueva" },
      simbolos: { type: "array", items: { type: "string" } },
      descriptores: { type: "array", items: { type: "string" } },
      sintesis: {
        type: "string",
        description: "Sintesis objetiva de 100 a 200 palabras (ver reglas de redaccion arriba).",
      },
      donante: { type: "string" },
      escenarios: { type: "array", items: { type: "string" }, description: "normalmente 1 solo valor, dominante" },
      personajes_centrales: { type: "array", items: { type: "string" } },
      cartela_filacteria: { type: "string" },
      tipo_relato_visual: { type: "string" },
      tipo_gestual: { type: "string" },
      objetos_personaje_central: { type: "array", items: { type: "string" } },
      complejo_gestual: { type: "string" },
      postura_cuerpo: { type: "string", description: "campo Fisiognomica" },
      encuadre_imagen: { type: "string", description: "campo Fisiognomica_imagen" },
      rostro_posicion: { type: "string" },
      gestos: {
        type: "array",
        items: { type: "string" },
        maxItems: 3,
        description: "hasta 3 gestos, en el formato de la lista de gestos conocidos",
      },
      gesto_revisar: { type: "boolean" },
      colectivo: { type: "string", enum: ["Personaje colectivo", "Personaje individual", "No aplica"] },
      genero: { type: "string", enum: ["Género masculino", "Género femenino", "Género masculino/femenino", "No aplica"] },
      edad_ninez: { type: "boolean" },
      presencia_ninos: { type: "boolean" },
      edad_adolescencia_juventud: { type: "boolean" },
      edad_adulto: { type: "boolean" },
      edad_anciano: { type: "boolean" },
      desnudo_parcial_total: { type: "boolean" },
      contacto_corporal: { type: "boolean" },
      presencia_animales: { type: "boolean" },
      escena_compuesta: { type: "boolean", description: "true = 'Escena: compuesta', false = 'Escena: simple'" },
      imagen_dentro_de_imagen: { type: "boolean" },
      personajes_sagrados_profanos: {
        type: "string",
        enum: ["Personajes: sagrados", "Personajes: profanos", "Personajes: sagrados y profanos"],
      },
      notas_para_revision_humana: {
        type: "string",
        description: "cualquier duda, ambiguedad o campo de baja confianza que un humano deba revisar",
      },
    },
    required: [
      "categoria_ruta", "sintesis", "donante", "escenarios", "cartela_filacteria", "tipo_relato_visual",
      "tipo_gestual", "complejo_gestual", "postura_cuerpo", "encuadre_imagen", "rostro_posicion",
      "colectivo", "genero", "personajes_sagrados_profanos", "escena_compuesta",
    ],
  },
};

function buildCategoriaPaths(tree, prefix) {
  prefix = prefix || [];
  const entries = Object.entries(tree || {});
  if (entries.length === 0) return [prefix];
  let paths = [];
  for (const [key, sub] of entries) {
    paths = paths.concat(buildCategoriaPaths(sub, [...prefix, key]));
  }
  return paths;
}

function buildSystemPrompt(vocab, gestos, categoriaTree, personajes, simbolos, descriptores, objetos) {
  const categoriaLines = buildCategoriaPaths(categoriaTree).map(p => p.join(" > ")).sort().join("\n");
  const gestoLines = gestos.map(g => `- ${g.gesto}`).join("\n");
  const topPersonajes = personajes.slice(0, 400).map(p => `- ${p}`).join("\n");
  const topSimbolos = simbolos.map(s => `- ${s}`).join("\n");
  const topDescriptores = descriptores.map(d => `- ${d}`).join("\n");
  const topObjetos = objetos.map(o => `- ${o}`).join("\n");
  const list = (arr) => arr.map(v => "- " + v).join("\n");

  return `Eres un asistente experto en iconografia colonial hispanoamericana (siglos XVI-XIX),
ayudando a catalogar imagenes para el proyecto ARCA (Jaime Borja).

Tu tarea: mirar la imagen de una pintura/grabado colonial y clasificarla segun
el esquema de columnas de la base de datos ARCA, devolviendo un JSON estricto
mediante la herramienta \`clasificar_pintura\`.

REGLAS GENERALES
- Usa preferentemente los valores de las listas controladas que te doy abajo,
  porque son el vocabulario REAL ya usado en ~27,000 registros de la base de
  datos existente. Reutilizar valores existentes evita duplicados y variantes
  inconsistentes (p.ej. "Agustin" vs "Agustín" vs "San Agustín").
- Solo propon un valor nuevo (fuera de las listas) cuando de verdad no exista
  nada parecido; en ese caso marca el campo \`revisar\` correspondiente en true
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
  formato ("Accion mano/brazo: sentido") y marca \`gesto_revisar\` en true.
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
${categoriaLines}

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
Lista completa de valores: ${list(vocab.donante)}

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
Lista completa de valores: ${list(vocab.tipo_relato_visual)}

## Tipo_gestual (una opcion)
${list(vocab.tipo_gestual)}
("Gesto" = hay gesto corporal significativo; "Objeto" = el sentido se
transmite por un objeto/atributo sin gesto destacable; "Gesto-objeto" = ambos;
"No aplica" = ni gesto ni objeto relevante)

## Complejo_gestual (una opcion)
${list(vocab.complejo_gestual)}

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
Lista completa de valores: ${list(vocab.postura_cuerpo)}

## Fisiognomica_imagen = encuadre (una opcion)
${list(vocab.encuadre_imagen)}

## Rostro posición (una opcion)
${list(vocab.rostro_posicion)}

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
Lista completa de valores: ${list(vocab.cartela_filacteria)}

## Gestos conocidos (Gesto1/Gesto2/Gesto3, hasta 3, en orden de importancia)
${gestoLines}

## Personajes centrales mas frecuentes en la base (reutiliza si aplica)
${topPersonajes}

## Simbolos: criterios de seleccion
Selecciona solo elementos con significado iconografico reconocido en la
tradicion cristiana de los siglos XVI-XVIII (identifican personajes,
representan conceptos religiosos/doctrinales, virtudes/vicios, o tienen valor
liturgico). No registres objetos comunes sin funcion simbolica evidente ni
elementos puramente decorativos; prioriza los simbolos que participan
activamente en la interpretacion de la imagen.
Simbolos conocidos (reutiliza si aplica):
${topSimbolos}

## Descriptores: criterios de seleccion
Elige entre 5 y 15 descriptores (segun la complejidad de la imagen) que
resuman su contenido para la recuperacion documental, en este orden de
prioridad: 1) tema principal, 2) accion principal, 3) personajes, 4) objetos
relevantes, 5) espacios importantes, 6) actividades, 7) contexto cultural o
religioso. Evita detalles secundarios o accesorios y no inventes terminos
fuera del vocabulario controlado.
Descriptores conocidos (reutiliza si aplica):
${topDescriptores}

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
${topObjetos}
`;
}

function rowFromResult(result) {
  const row = {};
  const ruta = (result.categoria_ruta || []).slice(0, 6);
  for (let i = 0; i < 6; i++) row[`Categoria${i + 1}`] = ruta[i] || "";

  row["Simbolos"] = (result.simbolos || []).join(", ");
  row["Descriptores"] = (result.descriptores || []).join(", ");
  row["Síntesis"] = result.sintesis || "";
  row["Donante"] = result.donante || "";
  row["Escenarios"] = (result.escenarios || []).join(", ");
  row["Personajes centrales"] = (result.personajes_centrales || []).join(", ");
  row["Cartela_filacteria"] = result.cartela_filacteria || "";
  row["Tipo relato_visual"] = result.tipo_relato_visual || "";
  row["Tipo_gestual"] = result.tipo_gestual || "";
  row["Objetos personaje central"] = (result.objetos_personaje_central || []).join(", ");
  row["Complejo_gestual"] = result.complejo_gestual || "";
  row["Fisiognomica"] = result.postura_cuerpo || "";
  row["Fisiognomica_imagen"] = result.encuadre_imagen || "";
  row["Rostro posición"] = result.rostro_posicion || "";

  const gestos = (result.gestos || []).slice(0, 3);
  for (let i = 0; i < 3; i++) row[`Gesto${i + 1}`] = gestos[i] || "";

  row["colectivo"] = result.colectivo || "";
  row["Género"] = result.genero || "";

  const boolMap = {
    edad_ninez: "Edad: niñez",
    presencia_ninos: "Presencia: niños",
    edad_adolescencia_juventud: "Edad: adolescencia-juventud",
    edad_adulto: "Edad: adulto",
    edad_anciano: "Edad: anciano",
    desnudo_parcial_total: "Personaje: desnudo parcial / total",
    contacto_corporal: "Personaje: contacto corporal",
    presencia_animales: "Presencia: animales",
    imagen_dentro_de_imagen: "Imagen dentro de la imagen",
  };
  for (const [field, column] of Object.entries(boolMap)) {
    row[column] = result[field] ? column : "";
  }

  row["Escena: simple/compuesta"] = result.escena_compuesta ? "Escena: compuesta" : "Escena: simple";
  row["Personajes: sagrados/profanos"] = result.personajes_sagrados_profanos || "";
  return row;
}

/* ============================================================
   CSV (formato identico al que generaba el backend Python:
   delimitador ";" , BOM utf-8, saltos de linea \r\n)
   ============================================================ */
function csvEscape(value) {
  const s = (value ?? "").toString();
  if (/[;"\n\r]/.test(s)) return '"' + s.replace(/"/g, '""') + '"';
  return s;
}

function filasToCsv(rows) {
  const cols = fieldnames();
  const lines = [cols.join(";")];
  rows.forEach(row => lines.push(cols.map(c => csvEscape(row[c])).join(";")));
  return "\uFEFF" + lines.join("\r\n") + "\r\n";
}

function descargarCsv(rows) {
  if (rows.length === 0) { alert("Todavía no hay filas guardadas para descargar. Clasifique una imagen y presione 'Guardar' primero."); return; }
  const csv = filasToCsv(rows);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "clasificaciones_nuevas.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

/* ============================================================
   Imagen: redimensionar/comprimir en el navegador (equivalente a
   encode_image() en clasificar_imagenes.py) antes de mandarla a
   la API, para que las fotos/escaneos pesados no fallen.
   ============================================================ */
function resizeImageToBase64(file, maxDim = MAX_IMG_DIM, maxBytes = MAX_IMG_BYTES) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      let { width, height } = img;
      if (width > maxDim || height > maxDim) {
        const scale = Math.min(maxDim / width, maxDim / height);
        width = Math.max(1, Math.round(width * scale));
        height = Math.max(1, Math.round(height * scale));
      }
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#ffffff"; // fondo blanco por si la imagen original tiene transparencia
      ctx.fillRect(0, 0, width, height);
      ctx.drawImage(img, 0, 0, width, height);
      URL.revokeObjectURL(url);

      let quality = 0.9;
      const tryEncode = () => {
        canvas.toBlob(blob => {
          if (!blob) { reject(new Error("No se pudo procesar la imagen")); return; }
          if (blob.size <= maxBytes || quality <= 0.4) {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(",")[1]);
            reader.onerror = () => reject(new Error("No se pudo leer la imagen procesada"));
            reader.readAsDataURL(blob);
          } else {
            quality -= 0.1;
            tryEncode();
          }
        }, "image/jpeg", quality);
      };
      tryEncode();
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("No se pudo leer el archivo de imagen")); };
    img.src = url;
  });
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function mensajeErrorLegible(msg) {
  const m = (msg || "").toString();
  if (/<html/i.test(m) || /cloudflare/i.test(m)) {
    return "Error temporal de conexion con el servidor de Anthropic (corte breve de red, no es un problema de la app). Proba de nuevo en un momento.";
  }
  return m;
}

async function clasificarConClaude(apiKey, base64, filename, maxRetries = 3) {
  let lastErr;
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      const res = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: {
          "content-type": "application/json",
          "x-api-key": apiKey,
          "anthropic-version": "2023-06-01",
          "anthropic-dangerous-direct-browser-access": "true",
        },
        body: JSON.stringify({
          model: ANTHROPIC_MODEL,
          max_tokens: 2048,
          system: [{ type: "text", text: SYSTEM_PROMPT, cache_control: { type: "ephemeral" } }],
          tools: [CLASSIFY_TOOL],
          tool_choice: { type: "tool", name: "clasificar_pintura" },
          messages: [{
            role: "user",
            content: [
              { type: "image", source: { type: "base64", media_type: "image/jpeg", data: base64 } },
              { type: "text", text: `Clasifica esta pintura colonial (${filename}) segun el esquema ARCA.` },
            ],
          }],
        }),
      });
      const text = await res.text();
      let data;
      try {
        data = text ? JSON.parse(text) : {};
      } catch (e) {
        throw new Error(mensajeErrorLegible(text) || `HTTP ${res.status}`);
      }
      if (!res.ok) throw new Error(data.error?.message || `HTTP ${res.status}`);
      const toolUse = (data.content || []).find(b => b.type === "tool_use");
      if (!toolUse) throw new Error("La respuesta no incluyo una clasificacion");
      return toolUse.input;
    } catch (e) {
      lastErr = e;
      if (attempt < maxRetries) await sleep(2 ** attempt * 1000);
    }
  }
  throw new Error(`No se pudo clasificar ${filename}: ${mensajeErrorLegible(lastErr.message)}`);
}

/* ============================================================
   Configuracion de campos de la interfaz
   ============================================================ */
const ADMIN_FIELDS = [
  ["registro", "Registro"], ["titulo", "Titulo"], ["Fecha", "Fecha"], ["Autores", "Autores"],
  ["Técnicas", "Tecnica"], ["Ciudad_origen", "Ciudad origen"], ["Pais_origen", "Pais origen"],
  ["Ciudad_actual", "Ciudad actual"], ["Pais_actual", "Pais actual"], ["Lugar ubicacion", "Lugar/ubicacion"],
];

// NOTA: "hidden: true" oculta el campo en la tarjeta de revisión (por pedido
// del usuario, "por el momento"), pero el campo se sigue clasificando con IA
// y se sigue exportando en el CSV normalmente. Para volver a mostrarlo alcanza
// con borrar (o poner en false) su "hidden".
const CLASS_FIELDS = [
  { key: "Simbolos", label: "Simbolos (separados por coma)", type: "text", listId: "dl-simbolos" },
  { key: "Descriptores", label: "Descriptores (coma)", type: "text", listId: "dl-descriptores" },
  { key: "Donante", label: "Donante", type: "select", vocabKey: "donante" },
  { key: "Escenarios", label: "Escenarios", type: "select", vocabKey: "escenarios" },
  { key: "Personajes centrales", label: "Personajes centrales (coma)", type: "text", listId: "dl-personajes" },
  { key: "Cartela_filacteria", label: "Escritura en la pintura (Iconotexto)", type: "select", vocabKey: "cartela_filacteria" },
  { key: "Tipo relato_visual", label: "Tipo de relato visual", type: "select", vocabKey: "tipo_relato_visual" },
  { key: "Tipo_gestual", label: "Tipo gestual", type: "select", vocabKey: "tipo_gestual", hidden: true },
  { key: "Objetos personaje central", label: "Objetos de personaje central (coma)", type: "text", listId: "dl-objetos", hidden: true },
  { key: "Complejo_gestual", label: "Complejo gestual", type: "select", vocabKey: "complejo_gestual" },
  { key: "Fisiognomica", label: "Postura corporal", type: "select", vocabKey: "postura_cuerpo" },
  { key: "Fisiognomica_imagen", label: "Encuadre de la imagen", type: "select", vocabKey: "encuadre_imagen", hidden: true },
  { key: "Rostro posición", label: "Posicion del rostro", type: "select", vocabKey: "rostro_posicion", hidden: true },
  { key: "Gesto1", label: "Gesto 1", type: "select", vocabList: "gestos", hidden: true },
  { key: "Gesto2", label: "Gesto 2", type: "select", vocabList: "gestos", hidden: true },
  { key: "Gesto3", label: "Gesto 3", type: "select", vocabList: "gestos", hidden: true },
  { key: "colectivo", label: "Colectivo / individual", type: "select", options: ["Personaje colectivo", "Personaje individual", "No aplica"] },
  { key: "Género", label: "Genero", type: "select", options: ["Género masculino", "Género femenino", "Género masculino/femenino", "No aplica"] },
];

// Fieldsets completos que por ahora se ocultan de la tarjeta de revisión
// (los datos igual se clasifican y se exportan; ver nota arriba).
const MOSTRAR_METADATOS_OPCIONALES = false;
const MOSTRAR_CATEGORIA = false;

const BOOL_FIELDS = [
  ["Edad: niñez", "Edad: niñez"],
  ["Presencia: niños", "Presencia de niños"],
  ["Edad: adolescencia-juventud", "Edad: adolescencia/juventud"],
  ["Edad: adulto", "Edad: adulto"],
  ["Edad: anciano", "Edad: anciano"],
  ["Personaje: desnudo parcial / total", "Desnudo parcial/total"],
  ["Personaje: contacto corporal", "Contacto corporal"],
  ["Presencia: animales", "Presencia de animales"],
  ["Imagen dentro de la imagen", "Imagen dentro de la imagen"],
];

const FINAL_FIELDS = [
  { key: "Escena: simple/compuesta", label: "Escena", type: "select", options: ["Escena: simple", "Escena: compuesta"] },
  { key: "Personajes: sagrados/profanos", label: "Personajes sagrados/profanos", type: "select", options: ["Personajes: sagrados", "Personajes: profanos", "Personajes: sagrados y profanos"] },
];

/* ============================================================
   Estado y arranque
   ============================================================ */
let VOCAB = null;
let SYSTEM_PROMPT = null;
let cards = {};
let cardCounter = 0;
const LS_KEY = "arca_anthropic_api_key";

function getApiKey() {
  return (document.getElementById("apikey-input").value || "").trim() || localStorage.getItem(LS_KEY) || "";
}

function actualizarEstado() {
  const dot = document.getElementById("status-dot");
  const hint = document.getElementById("apikey-hint");
  if (getApiKey()) {
    dot.className = "dot ok";
    dot.title = "API key lista (guardada solo en este navegador)";
    hint.textContent = "API key guardada en este navegador ✓";
    hint.className = "hint-ok";
  } else {
    dot.className = "dot err";
    dot.title = "Falta pegar su API key de Anthropic";
    hint.textContent = "Pegar su API key a continuación";
    hint.className = "";
  }
}

function initApiKeyBar() {
  const input = document.getElementById("apikey-input");
  const guardada = localStorage.getItem(LS_KEY);
  if (guardada) input.value = guardada;
  actualizarEstado();

  document.getElementById("btn-apikey-guardar").addEventListener("click", () => {
    const key = input.value.trim();
    if (!key) { alert("Pegue su API key primero."); return; }
    localStorage.setItem(LS_KEY, key);
    actualizarEstado();
    const msg = document.getElementById("apikey-msg");
    msg.textContent = "Key guardada en este navegador.";
    setTimeout(() => { msg.textContent = ""; }, 3000);
  });

  document.getElementById("btn-apikey-mostrar").addEventListener("click", (e) => {
    const showing = input.type === "text";
    input.type = showing ? "password" : "text";
    e.target.textContent = showing ? "Mostrar" : "Ocultar";
  });

  document.getElementById("btn-apikey-borrar").addEventListener("click", () => {
    input.value = "";
    localStorage.removeItem(LS_KEY);
    actualizarEstado();
    const msg = document.getElementById("apikey-msg");
    msg.textContent = "Key borrada.";
    setTimeout(() => { msg.textContent = ""; }, 3000);
  });
}

function buildDatalist(id, values) {
  let dl = document.getElementById(id);
  if (dl) dl.remove();
  dl = document.createElement("datalist");
  dl.id = id;
  (values || []).forEach(v => {
    const opt = document.createElement("option");
    opt.value = v;
    dl.appendChild(opt);
  });
  document.body.appendChild(dl);
}

function slug(key) {
  return key.replace(/[^a-zA-Z0-9]/g, "_");
}

function refrescarDatalistsAdmin() {
  // Autocompletado con valores ya usados en filas guardadas de esta sesion
  // (no hay CSV en el servidor para leer historial entre sesiones).
  const guardadas = Object.values(cards).filter(c => c.status === "guardado").map(c => c.row);
  ADMIN_FIELDS.forEach(([key]) => {
    const valores = Array.from(new Set(guardadas.map(r => (r[key] || "").trim()).filter(Boolean))).sort();
    buildDatalist(`dl-admin-${slug(key)}`, valores);
  });
}

function cargarReferencias() {
  const categoria1 = Array.from(new Set(buildCategoriaPaths(CATEGORIA_TREE_RAW).map(p => p[0]).filter(Boolean))).sort();
  VOCAB = {
    vocab: VOCAB_RAW,
    gestos: GESTOS_RAW.map(g => g.gesto).sort(),
    categoria_tree: CATEGORIA_TREE_RAW,
    categoria1,
    personajes: PERSONAJES_RAW,
    simbolos: SIMBOLOS_RAW,
    descriptores: DESCRIPTORES_RAW,
    objetos: OBJETOS_RAW,
  };

  buildDatalist("dl-simbolos", VOCAB.simbolos);
  buildDatalist("dl-descriptores", VOCAB.descriptores);
  buildDatalist("dl-personajes", VOCAB.personajes);
  buildDatalist("dl-objetos", VOCAB.objetos);
  refrescarDatalistsAdmin();

  SYSTEM_PROMPT = buildSystemPrompt(VOCAB_RAW, GESTOS_RAW, CATEGORIA_TREE_RAW, PERSONAJES_RAW, SIMBOLOS_RAW, DESCRIPTORES_RAW, OBJETOS_RAW);
}

function escapeHtml(value) {
  return (value ?? "").toString().replace(/[&<>'"]/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char]);
}

function selectOptions(values, current) {
  const list = values ? [...values] : [];
  // Si el valor actual (p.ej. sugerido por la IA) no esta en la lista
  // controlada, lo agregamos igual para no perderlo silenciosamente.
  const esNuevo = current && !list.includes(current);
  if (esNuevo) list.unshift(current);
  return ["", ...list].map(v =>
    `<option value="${escapeHtml(v)}" ${v === current ? "selected" : ""}>${v === "" ? "-" : escapeHtml(v)}${v === current && esNuevo ? " (nueva)" : ""}</option>`
  ).join("");
}

function categoriaOptionsFor(row, level) {
  let node = (VOCAB && VOCAB.categoria_tree) || {};
  for (let i = 1; i < level; i++) {
    const v = row[`Categoria${i}`];
    if (!v || typeof node[v] !== "object") return [];
    node = node[v];
  }
  return Object.keys(node).sort();
}

function renderCategoriaFields(row, cardId) {
  let html = "";
  for (let level = 1; level <= 6; level++) {
    const key = `Categoria${level}`;
    const value = row[key] || "";
    const options = categoriaOptionsFor(row, level);
    const inputId = `f-${cardId}-${key}`;
    html += `
      <div class="field">
        <label for="${inputId}">Categoria ${level}</label>
        <select id="${inputId}" data-key="${key}" data-catlevel="${level}" ${options.length === 0 && !value ? "disabled" : ""}>${selectOptions(options, value)}</select>
      </div>`;
  }
  return html;
}

function renderFieldGroup(fields, row, cardId) {
  return fields.filter(field => !field.hidden).map(field => {
    const value = row[field.key] ?? "";
    const inputId = `f-${cardId}-${field.key}`;
    if (field.type === "select") {
      const options = field.vocabKey ? VOCAB.vocab[field.vocabKey] : (field.vocabList ? VOCAB[field.vocabList] : field.options);
      return `
        <div class="field">
          <label for="${inputId}">${field.label}</label>
          <select id="${inputId}" data-key="${field.key}">${selectOptions(options, value)}</select>
        </div>`;
    }
    const listAttr = field.listId ? ` list="${field.listId}"` : "";
    return `
      <div class="field">
        <label for="${inputId}">${field.label}</label>
        <input type="text" id="${inputId}" data-key="${field.key}" value="${escapeHtml(value)}"${listAttr} />
      </div>`;
  }).join("");
}

function renderBooleanGrid(row, cardId) {
  return `
    <div class="checkbox-grid">${BOOL_FIELDS.map(([key, label]) => {
      const checked = row[key] ? "checked" : "";
      const inputId = `f-${cardId}-bool-${key}`;
      return `
        <div class="field checkbox">
          <input type="checkbox" id="${inputId}" data-boolkey="${key}" ${checked} />
          <label for="${inputId}">${label}</label>
        </div>`;
    }).join("")}</div>`;
}

function badgeLabel(status) {
  return {
    pendiente: "Pendiente",
    clasificando: "Clasificando...",
    listo: "Listo para revisar",
    guardado: "Guardado",
    error: "Error",
  }[status] || status;
}

function botonClasificarLabel(status) {
  return {
    pendiente: "Clasificar",
    clasificando: "Clasificando...",
    error: "Reintentar",
    listo: "Reclasificar",
    guardado: "Reclasificar",
  }[status] || "Clasificar";
}

function nombreYaCargado(nombre, exceptoId) {
  return Object.values(cards).some(c => c.id !== exceptoId && c.file.name === nombre);
}

function cardHtml(card) {
  const row = card.row || {};
  const duplicate = nombreYaCargado(card.file.name, card.id) ? `<span class="badge duplicado">nombre repetido en esta sesión</span>` : "";
  const bodyContent = (card.status === "listo" || card.status === "guardado") ? `
    ${MOSTRAR_METADATOS_OPCIONALES ? `<fieldset><legend>Metadatos opcionales</legend>${renderFieldGroup(ADMIN_FIELDS.map(([key, label]) => ({ key, label, type: "text", listId: `dl-admin-${slug(key)}` })), row, card.id)}</fieldset>` : ""}
    ${MOSTRAR_CATEGORIA ? `<fieldset><legend>Categoría</legend>${renderCategoriaFields(row, card.id)}</fieldset>` : ""}
    <fieldset><legend>Clasificación sugerida</legend>${renderFieldGroup(CLASS_FIELDS, row, card.id)}</fieldset>
    <fieldset><legend>Edad / presencia / características</legend>${renderBooleanGrid(row, card.id)}</fieldset>
    <fieldset><legend>Escena y personajes</legend>${renderFieldGroup(FINAL_FIELDS, row, card.id)}</fieldset>
    <div class="field"><label>Síntesis</label><textarea rows="4" data-key="Síntesis">${escapeHtml(row["Síntesis"])}</textarea></div>
    <div class="field"><label>Notas para revisión humana</label><textarea rows="3" data-key="notas_para_revision_humana">${escapeHtml(row["notas_para_revision_humana"])}</textarea></div>`
    : card.status === "error" ? `<div class="error-msg">${escapeHtml(card.errorMsg || "Error desconocido")}</div>` : "";

  return `
    <div class="thumb-row">
      <img class="thumb" src="${card.objectUrl}" alt="Imagen ${escapeHtml(card.file.name)}" />
      <div class="meta">
        <div class="filename">${escapeHtml(card.file.name)}</div>
        <span class="badge ${card.status}">${badgeLabel(card.status)}</span>
        ${duplicate}
        <div><span class="toggle-link" data-action="toggle">${card.expanded ? "Ocultar campos" : "Ver/editar campos"}</span></div>
      </div>
    </div>
    <div class="body">${bodyContent}</div>
    <div class="actions">
      <button class="secondary small" data-action="reclasificar" ${card.status === "clasificando" ? "disabled" : ""}>${botonClasificarLabel(card.status)}</button>
      <button class="small" data-action="guardar" ${card.status !== "listo" ? "disabled" : ""}>Guardar</button>
    </div>`;
}

function renderCard(card) {
  let element = document.getElementById(card.id);
  if (!element) {
    element = document.createElement("div");
    element.className = "card";
    element.id = card.id;
    document.getElementById("grid").appendChild(element);
  }
  element.classList.toggle("expanded", !!card.expanded);
  element.innerHTML = cardHtml(card);
  element.querySelector('[data-action="toggle"]')?.addEventListener("click", () => {
    card.expanded = !card.expanded;
    renderCard(card);
  });
  element.querySelector('[data-action="reclasificar"]')?.addEventListener("click", () => clasificarCard(card));
  element.querySelector('[data-action="guardar"]')?.addEventListener("click", () => guardarCard(card));
  element.querySelectorAll("[data-key]").forEach(input => {
    input.addEventListener("input", () => { card.row[input.dataset.key] = input.value; });
    input.addEventListener("change", () => { card.row[input.dataset.key] = input.value; });
  });
  element.querySelectorAll("[data-boolkey]").forEach(input => {
    input.addEventListener("change", () => { card.row[input.dataset.boolkey] = input.checked ? input.dataset.boolkey : ""; });
  });
  element.querySelectorAll("[data-catlevel]").forEach(select => {
    select.addEventListener("change", () => {
      const level = parseInt(select.dataset.catlevel, 10);
      card.row[select.dataset.key] = select.value;
      // Al cambiar un nivel, los niveles mas especificos ya no son validos.
      for (let l = level + 1; l <= 6; l++) card.row[`Categoria${l}`] = "";
      renderCard(card);
    });
  });
  updateToolbarInfo();
}

function updateToolbarInfo() {
  const all = Object.values(cards);
  const ready = all.filter(c => c.status === "listo").length;
  const saved = all.filter(c => c.status === "guardado").length;
  document.getElementById("toolbar-info").textContent = `${all.length} imágenes cargadas · ${ready} listas · ${saved} guardadas`;
}

function agregarArchivos(files) {
  document.getElementById("empty-hint").style.display = "none";
  Array.from(files).forEach(file => {
    const id = `card-${++cardCounter}`;
    const card = { id, file, status: "pendiente", expanded: false, objectUrl: URL.createObjectURL(file), row: { archivo_imagen: file.name } };
    cards[id] = card;
    renderCard(card);
    clasificarCard(card);
  });
}

async function clasificarCard(card) {
  const apiKey = getApiKey();
  if (!apiKey) {
    card.status = "error";
    card.errorMsg = "Pegue su API key de Anthropic arriba y haga clic en 'Guardar' primero.";
    card.expanded = true;
    renderCard(card);
    return;
  }
  if (!SYSTEM_PROMPT) {
    card.status = "error";
    card.errorMsg = "Los datos de referencia todavia no cargaron. Espera un segundo y reintenta.";
    card.expanded = true;
    renderCard(card);
    return;
  }
  card.status = "clasificando";
  renderCard(card);
  try {
    const base64 = await resizeImageToBase64(card.file);
    const result = await clasificarConClaude(apiKey, base64, card.file.name);

    const row = { archivo_imagen: card.file.name };
    COLUMNAS_ADMINISTRATIVAS.forEach(col => { row[col] = ""; });
    Object.assign(row, rowFromResult(result));
    let notas = result.notas_para_revision_humana || "";
    if (result.categoria_nueva) notas = "[CATEGORIA NUEVA - revisar] " + notas;
    if (result.gesto_revisar) notas = "[GESTO NO ESTANDAR - revisar] " + notas;
    row["notas_para_revision_humana"] = notas;

    card.row = row;
    card.status = "listo";
    card.expanded = true;
  } catch (error) {
    card.status = "error";
    card.errorMsg = error.message;
    card.expanded = true;
  }
  renderCard(card);
}

function guardarCard(card) {
  card.status = "guardado";
  renderCard(card);
  refrescarDatalistsAdmin();
}

document.getElementById("btn-clasificar-todas").addEventListener("click", () => {
  Object.values(cards).filter(card => card.status === "pendiente" || card.status === "error").forEach(clasificarCard);
});

document.getElementById("btn-guardar-todas").addEventListener("click", () => {
  const listas = Object.values(cards).filter(card => card.status === "listo");
  if (!listas.length) { alert("No hay imágenes listas para guardar."); return; }
  listas.forEach(card => { card.status = "guardado"; renderCard(card); });
  refrescarDatalistsAdmin();
});

document.getElementById("btn-descargar-csv").addEventListener("click", () => {
  const guardadas = Object.values(cards).filter(card => card.status === "guardado").map(card => card.row);
  descargarCsv(guardadas);
});

const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("file-input");

dropzone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", e => agregarArchivos(e.target.files));

["dragenter", "dragover"].forEach(event =>
  dropzone.addEventListener(event, e => { e.preventDefault(); dropzone.classList.add("drag"); })
);
["dragleave", "drop"].forEach(event =>
  dropzone.addEventListener(event, e => { e.preventDefault(); dropzone.classList.remove("drag"); })
);
dropzone.addEventListener("drop", e => agregarArchivos(e.dataTransfer.files));

cargarReferencias();
initApiKeyBar();
"""

JS_BODY = (
    JS_BODY
    .replace("__VOCABULARIOS_JSON__", VOCABULARIOS_JS)
    .replace("__GESTOS_JSON__", GESTOS_JS)
    .replace("__CATEGORIA_TREE_JSON__", CATEGORIA_TREE_JS)
    .replace("__PERSONAJES_JSON__", PERSONAJES_JS)
    .replace("__SIMBOLOS_JSON__", SIMBOLOS_JS)
    .replace("__DESCRIPTORES_JSON__", DESCRIPTORES_JS)
    .replace("__OBJETOS_JSON__", OBJETOS_JS)
)

FULL = HEAD + JS_BODY + FOOTER
out_path = ROOT / "index_iteracion2.html"
out_path.write_text(FULL, encoding="utf-8")
print(f"Escrito {out_path} ({len(FULL)} caracteres, {len(FULL.encode('utf-8'))} bytes)")
