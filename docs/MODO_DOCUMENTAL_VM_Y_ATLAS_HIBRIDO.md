# Modo 100 % Documentación en VM Oracle e Índice Híbrido `$rankFusion` en Atlas

**Fecha:** 2026-11-28

Este documento resume los ajustes realizados en la capa de recolección (Zyte + VM Oracle) y en el clúster de indexación (`MongoDB Atlas Cluster1`) para priorizar el crecimiento del **Núcleo RAG documental en Blender 5.3** manteniendo separada la telemetría de **Geoda**.

---

## 1. Qué hicimos y por qué

1. **Zyte Scrapy Cloud & Geodar (`main`, commits `4db1a6a` y `3ea8c89`):**
   - Se incorporó Blender `"5.3"` al rastreo Sphinx (`blender_docs.py`).
   - Se blindaron `paginas.py` y `fragmentos_sphinx.py` para extraer el cuerpo `<article>` sin arrastrar menús laterales de Material-for-MkDocs.
   - Se activó `blender-notas-version` (`CC-BY-SA-4.0`) en `fuentes/catalogo.yml` y se corrigió `herramientas/verificar_zyte_documental.py` ante purgas >7 días del plan gratuito.
   - **Resultado:** `27 de 27` sensores al día en `Vigilar fuentes`.
2. **VM Oracle (`158.101.118.222`) cambiada a modo 100 % Documentación:**
   - Tras completar el barrido histórico de **Blender Open Data (`351,141` benchmarks en `telemetria-vm-24h`)**, se apagó temporalmente el carril de telemetría para dedicar la VM por completo a documentación abierta:
     - **Manual Oficial Blender 5.3** (`objects.inv`, `CC-BY-SA-4.0`)
     - **API Python Oficial 5.3** (`objects.inv`, `GPL-3.0-or-later`)
     - **Release Notes 4.0 → 5.3** (`CC-BY-SA-4.0`)
     - **Stack Exchange técnico** (`blender`, `stackoverflow`, `computergraphics`, `gamedev`)
   - Deduplicación previa contra las URLs ya existentes en `D:\` y limpieza inmediata tras verificar `SHA-256` (cero retención en VM, cero impacto sobre `amatista-api`).
3. **Índice Híbrido en MongoDB Atlas `Cluster1` (`conocimiento_3d.conocimiento_auditado`):**
   - Sobre el índice vectorial automático existente `vec_auditado` (`autoEmbed` `voyage-4-lite`), se creó el índice léxico **`busqueda_auditado`** (`lucene.standard`, autocompletado en `titulo`, facetas en `fuente`/`dominio`/`metadatos.programa`, filtro booleano en `auditoria.vigente` y sinónimos `equivalencias_3d` desde `sinonimos_3d`).
   - Validado en vivo con **`$rankFusion`** (`MongoDB 8.0.39`), permitiendo consultas híbridas semánticas + BM25 en español sin calcular embeddings en el servidor web ni en la PC local.
