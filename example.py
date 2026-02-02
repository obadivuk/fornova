from scraper import TravelokaScraper
from database import Database
import json

def example_direct_url():
    url = "https://www.traveloka.com/en-th/hotel/detail?spec=20-02-2025.21-02-2025.1.1.HOTEL.9000001153383.novotel%20hua%20hin%20cha-am%20beach%20resort%20&%20spa.2"
    
    with TravelokaScraper(headless=True) as scraper:
        rates = scraper.scrape(url=url)
        
        print(json.dumps(rates, indent=2, ensure_ascii=False))
        
        db = Database()
        db.save_rates(rates, url)
        print(f"\nSaved {len(rates)} rates to database")


def example_deep_link():
    with TravelokaScraper(headless=True) as scraper:
        deep_link = scraper.generate_deep_link(
            hotel_id="9000001153383",
            check_in="20-02-2025",
            check_out="21-02-2025",
            adults=1,
            rooms=1,
            hotel_name="novotel hua hin cha-am beach resort & spa"
        )
        print(f"Generated deep link: {deep_link}")
        
        rates = scraper.scrape(url=deep_link)
        print(json.dumps(rates, indent=2, ensure_ascii=False))


def example_retrieve_from_db():
    db = Database()
    
    latest_rates = db.get_latest_rates(limit=10)
    print(f"Retrieved {len(latest_rates)} latest rates from database")
    
    for rate in latest_rates:
        print(f"Room: {rate.get('room_name')}, Rate: {rate.get('rate_name')}, Price: {rate.get('net_price')}")


if __name__ == "__main__":
    print("Example 1: Direct URL scraping")
    print("=" * 50)
    
    print("\nExample 2: Deep link generation and scraping")
    print("=" * 50)
    
    print("\nExample 3: Retrieve from database")
    print("=" * 50)
    
    print("\nUncomment the examples above to run them")
