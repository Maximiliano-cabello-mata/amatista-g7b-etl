# [REVISION 2026-11-27] Configuracion de Scrapy (local y Zyte). Los nombres en MAYUSCULAS los lee Scrapy (no son codigo muerto).
# Configuración de Scrapy para G7B (local y en Zyte Scrapy Cloud).
# Los pipelines se declaran aquí: ya no hace falta pegarlos en los Raw Settings de Zyte.
import os

try:  # .env local, para correr en tu PC; en Zyte las variables vienen de sus ajustes
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BOT_NAME = "motor_extraccion"
# [REVISION-ROTO] (baja) SPIDER_MODULES no incluye motor_extraccion.spiders.manual_sphinx: 'scrapy crawl manual_sphinx'
# no encuentra la arana (Scrapy solo registra clases definidas en los modulos listados). procesar.ARANAS la menciona.
SPIDER_MODULES = ["motor_extraccion.spiders.paginas", "motor_extraccion.spiders.blender_docs"]
NEWSPIDER_MODULE = "motor_extraccion.spiders"

USER_AGENT = "G7B-bot/0.1 (+https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl)"

# Respeto a los servidores: robots.txt + AutoThrottle adaptable a 4 peticiones concurrentes por dominio.
ROBOTSTXT_OBEY = True
CONCURRENT_REQUESTS_PER_DOMAIN = 4
DOWNLOAD_DELAY = 0.25
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 0.25
AUTOTHROTTLE_MAX_DELAY = 10.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 4.0
HTTPCACHE_ENABLED = False

# Las arañas guardan lo crudo en Zyte y de ahí pasa al lago (zyte_a_lago); el embudo filtra después.
# MongoPipeline solo escribe para arañas con guardar_en_mongo = True (ninguna de las actuales).
ITEM_PIPELINES = {
    "motor_extraccion.pipelines.MongoPipeline": 300,
}

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "conocimiento_3d")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "documentos")

FEED_EXPORT_ENCODING = "utf-8"
