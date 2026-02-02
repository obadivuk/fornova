import schedule
import time
import logging
from datetime import datetime
from scraper import TravelokaScraper
from database import Database

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ScraperScheduler:
    
    def __init__(self, db_path: str = "traveloka_data.db"):
        self.db = Database(db_path)
        self.url = None
        self.hotel_id = None
        self.check_in = None
        self.check_out = None
        self.adults = 1
        self.rooms = 1
        self.hotel_name = ""
    
    def configure(self, url: str = None, hotel_id: str = None,
                  check_in: str = None, check_out: str = None,
                  adults: int = 1, rooms: int = 1, hotel_name: str = ""):
        self.url = url
        self.hotel_id = hotel_id
        self.check_in = check_in
        self.check_out = check_out
        self.adults = adults
        self.rooms = rooms
        self.hotel_name = hotel_name
    
    def run_scraper(self):
        logger.info("Starting scheduled scrape job")
        try:
            with TravelokaScraper(headless=True) as scraper:
                if self.url:
                    rates = scraper.scrape(url=self.url)
                    target_url = self.url
                elif self.hotel_id and self.check_in and self.check_out:
                    rates = scraper.scrape(
                        hotel_id=self.hotel_id,
                        check_in=self.check_in,
                        check_out=self.check_out,
                        adults=self.adults,
                        rooms=self.rooms,
                        hotel_name=self.hotel_name
                    )
                    target_url = scraper.generate_deep_link(
                        self.hotel_id, self.check_in, self.check_out,
                        self.adults, self.rooms, self.hotel_name
                    )
                else:
                    logger.error("No URL or hotel parameters configured")
                    return
                
                if rates:
                    self.db.save_rates(rates, target_url)
                    logger.info(f"Successfully scraped and saved {len(rates)} rates")
                else:
                    logger.warning("No rates found during scraping")
                    
        except Exception as e:
            logger.error(f"Error during scheduled scrape: {e}", exc_info=True)
    
    def schedule_daily(self, time_str: str = "19:00"):
        schedule.every().day.at(time_str).do(self.run_scraper)
        logger.info(f"Scheduled daily scrape at {time_str} UTC")
    
    def run_pending(self):
        schedule.run_pending()
    
    def run_forever(self, interval: int = 60):
        logger.info("Starting scheduler loop")
        while True:
            schedule.run_pending()
            time.sleep(interval)


if __name__ == "__main__":
    scheduler = ScraperScheduler()
    
    scheduler.configure(
        url="https://www.traveloka.com/en-th/hotel/detail?spec=20-02-2025.21-02-2025.1.1.HOTEL.9000001153383.novotel%20hua%20hin%20cha-am%20beach%20resort%20&%20spa.2"
    )
    
    scheduler.schedule_daily("19:00")
    
    scheduler.run_forever()
