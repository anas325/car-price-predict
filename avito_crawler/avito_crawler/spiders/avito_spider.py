import scrapy
from scrapy import signals
from scrapy.signalmanager import dispatcher
from bot import send_telegram_notification 
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time

class CarSpider(scrapy.Spider):
    name = "carSpider"
    start_urls = [
        "https://www.avito.ma/fr/maroc/voitures_d_occasion-%C3%A0_vendre?has_price=true"
    ]

    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (compatible; carSpider/1.0)',
        'DOWNLOAD_DELAY': 2,  # Add delay to avoid overwhelming the server
    }

    def __init__(self,start = 1, end = 1, *args, **kwargs):
        super(CarSpider, self).__init__(*args, **kwargs)
        self.start = int(start)
        self.end = int(end)
        self.items_scraped = 0
        dispatcher.connect(self.spider_closed, signal=signals.spider_closed)
        
        # Initialize Selenium WebDriver
        self.setup_selenium()
        
        send_telegram_notification("CarSpider started.")

    def setup_selenium(self):
        """Initialize Selenium WebDriver with optimal settings"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run in background
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 10)
            self.logger.info("Selenium WebDriver initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Selenium WebDriver: {e}")
            self.driver = None

    def parse(self, response):
        #depth = 5
        for i in range(self.start, self.end + 1):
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

    def click_voir_plus_selenium(self, url):
        """Use Selenium to click 'Voir plus' buttons and get expanded content"""
        if not self.driver:
            self.logger.warning("Selenium WebDriver not available")
            return None
            
        try:
            self.driver.get(url)
            time.sleep(2)  # Wait for page to load
            
            # Look for 'Voir plus' buttons with various possible selectors
            voir_plus_selectors = [
                "//button[contains(text(), 'Voir plus')]",
                "//a[contains(text(), 'Voir plus')]",
                "//span[contains(text(), 'Voir plus')]",
                "//*[contains(@class, 'voir-plus')]",
                "//*[contains(@class, 'show-more')]",
                "//button[contains(@class, 'expandButton')]"
            ]
            
            clicked_buttons = 0
            for selector in voir_plus_selectors:
                try:
                    buttons = self.driver.find_elements(By.XPATH, selector)
                    for button in buttons:
                        if button.is_displayed() and button.is_enabled():
                            try:
                                self.driver.execute_script("arguments[0].click();", button)
                                clicked_buttons += 1
                                time.sleep(1)  # Wait for content to expand
                                self.logger.info(f"Clicked 'Voir plus' button: {selector}")
                            except Exception as click_error:
                                self.logger.debug(f"Could not click button: {click_error}")
                except NoSuchElementException:
                    continue
            
            if clicked_buttons > 0:
                time.sleep(2)  # Wait for all content to load after clicking
                self.logger.info(f"Successfully clicked {clicked_buttons} 'Voir plus' buttons")
            else:
                self.logger.debug("No 'Voir plus' buttons found or clickable")
            
            # Return the page source after clicking
            return self.driver.page_source
            
        except TimeoutException:
            self.logger.warning(f"Timeout loading page with Selenium: {url}")
            return None
        except Exception as e:
            self.logger.error(f"Error using Selenium on {url}: {e}")
            return None

    def parse_car(self, response):
        try:
            # First, try to get expanded content using Selenium
            expanded_html = self.click_voir_plus_selenium(response.url)
            
            # If Selenium was successful, parse the expanded content
            if expanded_html:
                from scrapy import Selector
                expanded_response = Selector(text=expanded_html)
                self.logger.info(f"Using expanded content from Selenium for {response.url}")
            else:
                # Fallback to original response
                expanded_response = response
                self.logger.info(f"Using original response for {response.url}")

            # Extract car details from the (potentially expanded) content
            model = expanded_response.xpath("//span[normalize-space(text())='Modèle']/..//text()").get()
            kilometrage = expanded_response.xpath("//span[contains(text(), 'Kilo')]/..//text()").get() 
            marque = expanded_response.xpath("//span[contains(text(), 'Marque')]/..//text()").get()
            nb_portes = expanded_response.xpath("//span[contains(text(), 'Nombre de portes')]/..//text()").get()
            origine = expanded_response.xpath("//span[contains(text(), 'Origine')]/..//text()").get()
            premiere_main = expanded_response.xpath("//span[contains(text(), 'Première main')]/..//text()").get()
            puissance_fiscale = expanded_response.xpath("//span[contains(text(), 'Puissance fiscale')]/..//text()").get()
            etat = expanded_response.xpath("//span[contains(text(), 'État')]/..//text()").get()
            
            
            # Extract description if available
            description_parts = expanded_response.xpath("//div[contains(@class, 'description')]//text()").getall()
            description = " ".join([part.strip() for part in description_parts if part.strip()]) if description_parts else None

            filtered_meta = {k: v for k, v in response.meta.items()
                                if k not in ['download_timeout', 'download_slot', 'download_latency']}
            
            infos = {
                "depth": 2,
                "brand": marque.strip() if marque else None,
                "model": model.strip() if model else None,
                "kilometrage": kilometrage.strip() if kilometrage else None,
                "nb_doors": nb_portes.strip() if nb_portes else None,
                "origin": origine.strip() if origine else None,
                "first_owner": premiere_main.strip() if premiere_main else None,
                "puissance_fiscale": puissance_fiscale.strip() if puissance_fiscale else None,
                "etat": etat.strip() if etat else None,
                # Additional fields from expanded content
                "description": description,
                "selenium_used": expanded_html is not None
            }
            
            self.items_scraped += 1
            yield {**filtered_meta, **infos}
    
        except Exception as e:
            self.logger.warning(f"Error parsing car page: {e}")

    def spider_closed(self, spider):
        # Clean up Selenium WebDriver
        if hasattr(self, 'driver') and self.driver:
            try:
                self.driver.quit()
                self.logger.info("Selenium WebDriver closed successfully")
            except Exception as e:
                self.logger.warning(f"Error closing Selenium WebDriver: {e}")
        
        # Send completion notification
        http_status_counts = spider.crawler.stats.get_value('downloader/response_status_count', {})
        total_requests = spider.crawler.stats.get_value('downloader/request_count', 0)
        total_responses = spider.crawler.stats.get_value('downloader/response_count', 0)
        total_errors = spider.crawler.stats.get_value('log_count/ERROR', 0)
        
        elapsed_time = spider.crawler.stats.get_value('elapsed_time_seconds', 0)
        minutes = int(elapsed_time / 60) if elapsed_time else 0

        message = (
            f"🚀Scraping finished.\n"
            f"Spider: {spider.name}\n"
            f"Items scraped: {self.items_scraped}\n"
            f"Start URLs: {', '.join(self.start_urls)}\n"
            f"Total runtime: {elapsed_time} seconds (~{minutes} minutes)\n"
            f"HTTP status counts: {http_status_counts}\n"
            f"Total requests: {total_requests}\n"
            f"Total responses: {total_responses}\n"
            f"Total errors: {total_errors}"
        )
        send_telegram_notification(message)