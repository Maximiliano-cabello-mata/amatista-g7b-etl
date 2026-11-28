# [REVISION 2026-11-27] [REVISION-MUERTO] Plantilla de 'scrapy startproject': ninguna de estas clases esta activada en settings.py
# (no hay SPIDER_MIDDLEWARES ni DOWNLOADER_MIDDLEWARES). Candidato a borrar.
# Define here the models for your spider middleware
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/spider-middleware.html

from scrapy import signals

# useful for handling different item types with a single interface
# [REVISION-MUERTO] ItemAdapter importado y no usado.
from itemadapter import ItemAdapter


class MotorExtraccionSpiderMiddleware:
    # Not all methods need to be defined. If a method is not defined,
    # scrapy acts as if the spider middleware does not modify the
    # passed objects.

    """Clase auxiliar (plantilla de Scrapy sin uso): MotorExtraccionSpiderMiddleware."""
    @classmethod
    def from_crawler(cls, crawler):
        # This method is used by Scrapy to create your spiders.
        """Funcion auxiliar (plantilla de Scrapy sin uso): from crawler."""
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_spider_input(self, response, spider):
        # Called for each response that goes through the spider
        # middleware and into the spider.

        # Should return None or raise an exception.
        """Funcion auxiliar (plantilla de Scrapy sin uso): process spider input."""
        return None

    def process_spider_output(self, response, result, spider):
        # Called with the results returned from the Spider, after
        # it has processed the response.

        # Must return an iterable of Request, or item objects.
        """Funcion auxiliar (plantilla de Scrapy sin uso): process spider output."""
        for i in result:
            yield i

    def process_spider_exception(self, response, exception, spider):
        # Called when a spider or process_spider_input() method
        # (from other spider middleware) raises an exception.

        # Should return either None or an iterable of Request or item objects.
        """Funcion auxiliar (plantilla de Scrapy sin uso): process spider exception."""
        pass

    async def process_start(self, start):
        # Called with an async iterator over the spider start() method or the
        # matching method of an earlier spider middleware.
        """Funcion auxiliar (plantilla de Scrapy sin uso): process start."""
        async for item_or_request in start:
            yield item_or_request

    def spider_opened(self, spider):
        """Funcion auxiliar (plantilla de Scrapy sin uso): spider opened."""
        spider.logger.info("Spider opened: %s" % spider.name)


class MotorExtraccionDownloaderMiddleware:
    # Not all methods need to be defined. If a method is not defined,
    # scrapy acts as if the downloader middleware does not modify the
    # passed objects.

    """Clase auxiliar (plantilla de Scrapy sin uso): MotorExtraccionDownloaderMiddleware."""
    @classmethod
    def from_crawler(cls, crawler):
        # This method is used by Scrapy to create your spiders.
        """Funcion auxiliar (plantilla de Scrapy sin uso): from crawler."""
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_request(self, request, spider):
        # Called for each request that goes through the downloader
        # middleware.

        # Must either:
        # - return None: continue processing this request
        # - or return a Response object
        # - or return a Request object
        # - or raise IgnoreRequest: process_exception() methods of
        #   installed downloader middleware will be called
        """Funcion auxiliar (plantilla de Scrapy sin uso): process request."""
        return None

    def process_response(self, request, response, spider):
        # Called with the response returned from the downloader.

        # Must either;
        # - return a Response object
        # - return a Request object
        # - or raise IgnoreRequest
        """Funcion auxiliar (plantilla de Scrapy sin uso): process response."""
        return response

    def process_exception(self, request, exception, spider):
        # Called when a download handler or a process_request()
        # (from other downloader middleware) raises an exception.

        # Must either:
        # - return None: continue processing this exception
        # - return a Response object: stops process_exception() chain
        # - return a Request object: stops process_exception() chain
        """Funcion auxiliar (plantilla de Scrapy sin uso): process exception."""
        pass

    def spider_opened(self, spider):
        """Funcion auxiliar (plantilla de Scrapy sin uso): spider opened."""
        spider.logger.info("Spider opened: %s" % spider.name)
