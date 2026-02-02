import argparse
import json
import logging
from scraper import TravelokaScraper
from database import Database
from scheduler import ScraperScheduler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_one_time_scrape(url: str = None, hotel_id: str = None,
                        check_in: str = None, check_out: str = None,
                        adults: int = 1, rooms: int = 1, hotel_name: str = "",
                        save_to_db: bool = True, output_file: str = None):
    logger.info("Starting one-time scrape")
    
    with TravelokaScraper(headless=True) as scraper:
        if url:
            rates = scraper.scrape(url=url)
            target_url = url
        elif hotel_id and check_in and check_out:
            rates = scraper.scrape(
                hotel_id=hotel_id,
                check_in=check_in,
                check_out=check_out,
                adults=adults,
                rooms=rooms,
                hotel_name=hotel_name
            )
            target_url = scraper.generate_deep_link(
                hotel_id, check_in, check_out, adults, rooms, hotel_name
            )
        else:
            raise ValueError("Either url or (hotel_id, check_in, check_out) must be provided")
    
    logger.info(f"Scraped {len(rates)} rates")
    
    print(json.dumps(rates, indent=2, ensure_ascii=False))
    
    if save_to_db:
        db = Database()
        db.save_rates(rates, target_url)
        logger.info("Saved rates to database")
    
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(rates, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved rates to {output_file}")
    
    return rates


def run_scheduler(url: str = None, hotel_id: str = None,
                  check_in: str = None, check_out: str = None,
                  adults: int = 1, rooms: int = 1, hotel_name: str = "",
                  schedule_time: str = "19:00"):
    logger.info("Starting scheduler")
    
    scheduler = ScraperScheduler()
    scheduler.configure(
        url=url,
        hotel_id=hotel_id,
        check_in=check_in,
        check_out=check_out,
        adults=adults,
        rooms=rooms,
        hotel_name=hotel_name
    )
    
    scheduler.schedule_daily(schedule_time)
    scheduler.run_forever()


def main():
    parser = argparse.ArgumentParser(description='Traveloka Hotel Room Scraper')
    parser.add_argument('--url', type=str, help='Direct URL to scrape')
    parser.add_argument('--hotel-id', type=str, help='Hotel ID for deep link')
    parser.add_argument('--check-in', type=str, help='Check-in date (DD-MM-YYYY)')
    parser.add_argument('--check-out', type=str, help='Check-out date (DD-MM-YYYY)')
    parser.add_argument('--adults', type=int, default=1, help='Number of adults')
    parser.add_argument('--rooms', type=int, default=1, help='Number of rooms')
    parser.add_argument('--hotel-name', type=str, default='', help='Hotel name')
    parser.add_argument('--output', type=str, help='Output JSON file path')
    parser.add_argument('--no-db', action='store_true', help='Skip database save')
    parser.add_argument('--scheduler', action='store_true', help='Run as scheduler')
    parser.add_argument('--schedule-time', type=str, default='19:00', 
                       help='Schedule time (HH:MM UTC) for daily runs')
    
    args = parser.parse_args()
    
    if args.scheduler:
        run_scheduler(
            url=args.url,
            hotel_id=args.hotel_id,
            check_in=args.check_in,
            check_out=args.check_out,
            adults=args.adults,
            rooms=args.rooms,
            hotel_name=args.hotel_name,
            schedule_time=args.schedule_time
        )
    else:
        run_one_time_scrape(
            url=args.url,
            hotel_id=args.hotel_id,
            check_in=args.check_in,
            check_out=args.check_out,
            adults=args.adults,
            rooms=args.rooms,
            hotel_name=args.hotel_name,
            save_to_db=not args.no_db,
            output_file=args.output
        )


if __name__ == "__main__":
    main()
