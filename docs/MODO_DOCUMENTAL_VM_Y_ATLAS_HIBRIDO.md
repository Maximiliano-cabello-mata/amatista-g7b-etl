# Modo 100 % Documentación en VM Oracle, Zyte 5.3 e Índice Híbrido `$rankFusion` en Atlas

**Versión:** 2.0 (Especificación detallada)  
**Fecha:** 2026-11-28

Este documento detalla la configuración vigente de recolección documental (Zyte Scrapy Cloud + Geodar Radar + VM Oracle) y la arquitectura de búsqueda híbrida desplegada en **MongoDB Atlas `Cluster1`** para alimentar al ecosistema **Amatista IA / Geoda** sin mezclar telemetría con documentación.

---

## 1. Por qué se reorientó la VM y cómo se separan los carriles

Hasta el `2026-11-28`, la VM de Oracle (`158.101.118.222`) completó el barrido histórico de **Blender Open Data (`351,141` benchmarks desde `2022-03-01` hasta `2026-11-27`)**, almacenados en `23` lotes comprimidos (`104.5 MB` `.gz` / `216.5 MB` con matrices de percentiles) en la rama aislada `telemetria-vm-24h`.

Con el histórico de hardware cubierto y sin consumo activo inmediato de más telemetría, se cambió la VM a **modo 100 % Documentación (`solo_documentacion_53`)** manteniendo intacta la separación de carriles:

```mermaid
flowchart LR
    VM["VM Oracle (/dev/shm)\nrecolector_vm_24h.py"] -->|"tipo: documentacion_53\n(Manual 5.3 + API 5.3 + RN + SE)"| REL["relevo_github_24h.py\n(SHA-256 + rm -f remoto)"]
    REL -->|"Curador + Rosetta 5.3"| RAG["D:\Amatista_Nucleo_RAG\nnucleo_conocimiento.sqlite"]
    REL -.->|"tipo: blender-open-data\n(solo si --incluir-telemetria)"| TEL["GitHub rama telemetria-vm-24h"]
    ZYTE["Geodar Radar (27 sensores)\n+ Zyte project 883618"] -->|"bronce"| AZ["Azure Blob Storage"]
    AZ -->|"embudo + promocion"| ATLAS["MongoDB Atlas Cluster1\nconocimiento_3d.conocimiento_auditado"]
```

---

## 2. Actualizaciones en Zyte Scrapy Cloud y Geodar Radar (`main`)

| Commit | Cambio aplicado | Problema que resuelve |
| :---: | :--- | :--- |
| `5f70591` | Tope de página `<= 25` en sensores Stack Exchange sin clave API | Eliminó errores `HTTP 400` en `Vigilar fuentes` al superar el límite anónimo de la API 2.3. |
| `4db1a6a` | Agregado Blender `"5.3"` en `blender_docs.py`; activado `blender-notas-version` (`CC-BY-SA-4.0`) en `fuentes/catalogo.yml`; extracción enfocada en `<article>` en `paginas.py` y `fragmentos_sphinx.py` | Evita que Material-for-MkDocs contamine los fragmentos con menús laterales y habilita documentación 5.3 oficial. |
| `3ea8c89` | Fallback a calibración versionada (`algoritmos/documentacion/resultados-site-4.1.json`) en `herramientas/verificar_zyte_documental.py` | Impide falsos fallos de CI cuando el plan gratuito de Zyte purga trabajos con más de 7 días. |

**Verificación en GitHub Actions:**
- `Desplegar a Zyte`: desplegado en `project 883618`, humo `883618/3/9` en verde (`4` candidatos).
- `Vigilar fuentes`: **`27 de 27 sensores al día`**, job en vivo `883618/3/10` (`blender-notas-version`) y `93` registros nuevos de `stackoverflow-web3d` en Azure `bronce`.

---

## 3. Especificación del Cosechador Documental en VM Oracle (`recolector_vm_24h.py`)

### 3.1 Fuentes abiertas verificadas y licencias
| Fuente (`fuente`) | Origen oficial | Licencia | Mecanismo en `/dev/shm` |
| :--- | :--- | :---: | :--- |
| `blender-manual` | `docs.blender.org/manual/en/latest/objects.inv` (`5.3`) | `CC-BY-SA-4.0` | Inventario Sphinx v2 (`2,077` docs tras quitar índices), prioridad a Geometry Nodes, Shaders, Cycles, EEVEE, Compositor, Modifiers, Sculpt, USD/glTF. |
| `blender-api-python` | `docs.blender.org/api/current/objects.inv` (`5.3`) | `GPL-3.0-or-later` | Inventario Sphinx v2 (`2,216` páginas), prioridad a `info_quickstart`, `bmesh.*`, `mathutils`, `gpu.*`, `bpy.ops.*`, `bpy.types.GeometryNode*` / `ShaderNode*`. |
| `blender-notas-version` | `developer.blender.org/docs/release_notes/` (`4.0`→`5.3`) | `CC-BY-SA-4.0` | Matriz de `140` secciones técnicas (`140/140` completadas). |
| Stack Exchange (6 colas) | `api.stackexchange.com/2.3` (`blender`, `so:blender`, `so:three.js`, `so:gltf`, `computergraphics`, `gamedev`) | `CC-BY-SA-4.0` | Solo preguntas con `accepted_answer_id` y `score >= 3..4`, respuesta `>= 45` palabras. |

### 3.2 Salvaguardas de rendimiento y limpieza
- **Deduplicación previa:** semilla `urls_existentes_d.txt.gz` (`5,026+` claves normalizadas) + `urls_emitidas_vm.txt` en `/home/opc/g7b-telemetria-vm/estado/`.
- **Extracción `O(N)` de `<article id="furo-main-content">`:** evita regex con backtracking y usa una pila `_pila_ignorar` para descartar `<a class="headerlink">` (`¶`), `<nav>`, `<svg>`, `<script>` y `<style>`.
- **Impacto mínimo en producción:** corre con `nice -n 15` (`0.3 %` CPU, `0.3 %` RAM), manteniendo `amatista-api` (`uvicorn`) intacto en `0.1 %` CPU y `0` archivos retenidos en `/tmp/g7b-bandeja-salida` tras la descarga verificada por `SHA-256`.

---

## 4. Índice Híbrido en MongoDB Atlas `Cluster1` (`MongoDB 8.0.39`)

En la colección `conocimiento_3d.conocimiento_auditado` (`1,182` documentos aprobados) coexisten ahora dos índices complementarios gestionados en los nodos de búsqueda de Atlas:

### 4.1 Índice vectorial automático `vec_auditado` (`READY`)
- **Tipo:** `vectorSearch` con `autoEmbed` (`model: "voyage-4-lite"`, `modality: "text"`, `path: "texto"`) + filtro `fuente`.
- **Ventaja:** Atlas genera los embeddings automáticamente en inserción y consulta sin gastar CPU/RAM local ni de la VM.

### 4.2 Índice léxico Atlas Search `busqueda_auditado` (`READY`)
Definición desplegada en `Cluster1`:
```json
{
  "type": "search",
  "analyzer": "lucene.standard",
  "mappings": {
    "dynamic": false,
    "fields": {
      "doc_id": { "type": "token" },
      "titulo": [
        { "type": "string", "analyzer": "lucene.standard" },
        { "type": "autocomplete" }
      ],
      "texto": { "type": "string", "analyzer": "lucene.standard" },
      "fuente": [{ "type": "token" }, { "type": "stringFacet" }],
      "licencia": { "type": "token" },
      "preguntas": { "type": "token" },
      "modo": { "type": "token" },
      "origen": { "type": "token" },
      "version_blender": { "type": "token" },
      "dominio": [{ "type": "token" }, { "type": "stringFacet" }],
      "operadores_bpy": { "type": "token" },
      "auditoria": {
        "type": "document",
        "fields": {
          "vigente": { "type": "boolean" },
          "pregunta": { "type": "token" },
          "decision_ia": { "type": "token" },
          "confianza": { "type": "token" }
        }
      },
      "metadatos": {
        "type": "document",
        "fields": {
          "programa": [{ "type": "token" }, { "type": "stringFacet" }],
          "version": { "type": "token" },
          "seccion": { "type": "token" },
          "respuesta_aceptada": { "type": "boolean" },
          "etiquetas": [
            { "type": "token" },
            { "type": "string", "analyzer": "lucene.standard" }
          ]
        }
      }
    }
  },
  "synonyms": [
    {
      "name": "equivalencias_3d",
      "analyzer": "lucene.standard",
      "source": { "collection": "sinonimos_3d" }
    }
  ]
}
```

### 4.3 Validación en vivo con `$rankFusion`
- Probado con consulta multilingüe en español (`vec_auditado`) combinada con términos técnicos en inglés + expansión de sinónimos (`TurboSmooth` → `subsurf` vía `equivalencias_3d`) + filtro `auditoria.vigente: true`.
- **Restricciones de versión (`MongoDB 8.0.39`):** usar `$rankFusion` como primera etapa (no `$scoreFusion`/`$rerank`, que requieren `8.2+`/`8.3+`), sin `$project` ni `$unset` dentro de los sub-pipelines internos y con `$unset: "embedding"` al final.
