import scrapy
from scrapy import signals
from scrapy.signalmanager import dispatcher
from bot import send_telegram_notification 
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class CarSpider(scrapy.Spider):
    name = "carSpider"
    start_urls = [
        "https://www.avito.ma/fr/maroc/voitures_d_occasion-%C3%A0_vendre?has_price=true"
    ]

    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (compatible; carSpider/1.0)',
    }

    def __init__(self, *args, **kwargs):
        super(CarSpider, self).__init__(*args, **kwargs)
        self.items_scraped = 0
        dispatcher.connect(self.spider_closed, signal=signals.spider_closed)
        send_telegram_notification("🕷️Spider started!")

    def parse(self, response):
        depth = 1
        for i in range(1, depth + 1):
            url = self.start_urls[0] + f"&o={i}"
            yield response.follow(url, callback=self.parse_page, meta={"page": i})

    def parse_page(self, response):
        for card in response.css("a"):
            try:
                announcer = card.css("p::text").get()
                if not announcer:
                    continue

                div_texts = card.css("div:nth-child(3) p::text").getall()
                if len(div_texts) < 2:
                    continue

                location = div_texts[0].replace("Voitures d'occasion dans ", "").strip()
                title = div_texts[1].strip()

                span_texts = card.css("div:nth-child(3) div div span::text").getall()
                if len(span_texts) < 5:
                    continue

                price = card.css("div:nth-child(3) span:nth-child(1)::text").get()
                year = span_texts[0].strip()
                transmission = span_texts[2].strip()
                fuel_type = span_texts[4].strip()

                href = card.attrib.get("href")
                if not href:
                    continue

                full_url = response.urljoin(href)

                meta_data = {
                    "announcer": announcer.strip(),
                    "location": location,
                    "listing_title": title,
                    "price": price.strip() if price else None,
                    "year": year,
                    "transmission": transmission,
                    "fuel_type": fuel_type,
                    "page": response.meta.get("page"),
                    "listing_url": full_url
                }

                yield response.follow(full_url, callback=self.parse_car, meta=meta_data)

            except Exception as e:
                self.logger.warning(f"Error parsing card: {e}")

    def parse_car(self, response):
        try:
            model = response.xpath("//span[normalize-space(text())='Modèle']/..//text()").get()
            kilometrage = response.xpath("//span[contains(text(), 'Kilo')]/..//text()").get() 
            marque = response.xpath("//span[contains(text(), 'Marque')]/..//text()").get()
            nb_portes = response.xpath("//span[contains(text(), 'Nombre de portes')]/..//text()").get()
            origine = response.xpath("//span[contains(text(), 'Origine')]/..//text()").get()
            premiere_main = response.xpath("//span[contains(text(), 'Première main')]/..//text()").get()
            puissance_fiscale = response.xpath("//span[contains(text(), 'Puissance fiscale')]/..//text()").get()
            etat = response.xpath("//span[contains(text(), 'État')]/..//text()").get()

            filtered_meta = {k: v for k, v in response.meta.items()
                                if k not in ['download_timeout', 'download_slot', 'download_latency']}
            infos = {
                "depth" : 2,
                "brand": marque.strip() if marque else None,
                "model": model.strip() if model else None,
                "kilometrage": kilometrage.strip() if kilometrage else None,
                "nb_doors": nb_portes.strip() if nb_portes else None,
                "origin": origine.strip() if origine else None,
                "first_owner": premiere_main.strip() if premiere_main else None,
                "puissance_fiscale": puissance_fiscale.strip() if puissance_fiscale else None,
                "etat": etat.strip() if etat else None
            }
            self.items_scraped += 1
            yield {**filtered_meta, **infos}
    
        except Exception as e:
            self.logger.warning(f"Error parsing car page: {e}")


    def spider_closed(self, spider):
        http_status_counts = spider.crawler.stats.get_value('downloader/response_status_count', {})
        total_requests = spider.crawler.stats.get_value('downloader/request_count', 0)
        total_responses = spider.crawler.stats.get_value('downloader/response_count', 0)
        total_errors = spider.crawler.stats.get_value('log_count/ERROR', 0)
        

        message = (
            f"🚀Scraping finished.\n"
            f"Spider: {spider.name}\n"
            f"Items scraped: {self.items_scraped}\n"
            f"Start URLs: {', '.join(self.start_urls)}\n"
            f"Total runtime: {spider.crawler.stats.get_value('elapsed_time_seconds')} seconds "
            "(~{int(spider.crawler.stats.get_value('elapsed_time_seconds')/60)} minutes)\n"
            f"HTTP status counts: {http_status_counts}\n"
            f"Total requests: {total_requests}\n"
            f"Total responses: {total_responses}\n"
            f"Total errors: {total_errors}"
        )
        send_telegram_notification(message)
