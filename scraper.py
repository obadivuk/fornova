import json
import re
from typing import List, Dict, Optional
from datetime import datetime
from playwright.sync_api import sync_playwright, Page, Browser
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TravelokaScraper:
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.page = None
        
    def __enter__(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.headless)
        context = self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        self.page = context.new_page()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
    
    def generate_deep_link(self, hotel_id: str, check_in: str, check_out: str, 
                           adults: int = 1, rooms: int = 1, hotel_name: str = "") -> str:
        check_in_formatted = check_in.replace('-', '.')
        check_out_formatted = check_out.replace('-', '.')
        
        if hotel_name:
            hotel_name_encoded = hotel_name.replace(' ', '%20').replace('&', '%26')
        else:
            hotel_name_encoded = ""
        
        deep_link = (
            f"https://www.traveloka.com/en-th/hotel/detail?"
            f"spec={check_in_formatted}.{check_out_formatted}.{adults}.{rooms}."
            f"HOTEL.{hotel_id}.{hotel_name_encoded}"
        )
        
        return deep_link
    
    def wait_for_page_load(self, timeout: int = 30000):
        try:
            self.page.wait_for_selector('[data-testid="room_inventory_group_card"]', timeout=timeout)
            self.page.wait_for_timeout(3000)
            logger.info("Page loaded successfully")
        except Exception as e:
            logger.warning(f"Timeout waiting for page load: {e}")
    
    def extract_room_name(self, room_card) -> str:
        try:
            room_name_elem = room_card.query_selector('[data-testid="room-name-2"]')
            if room_name_elem:
                return room_name_elem.inner_text().strip()
        except Exception as e:
            logger.debug(f"Error extracting room name: {e}")
        return ""
    
    def extract_rate_name(self, rate_card) -> str:
        try:
            rate_name_elem = rate_card.query_selector('[data-testid="room_inventory_name"]')
            if rate_name_elem:
                return rate_name_elem.inner_text().strip()
        except Exception as e:
            logger.debug(f"Error extracting rate name: {e}")
        return ""
    
    def extract_breakfast(self, rate_card) -> str:
        try:
            breakfast_elem = rate_card.query_selector('[data-testid="room_inventory_breakfast"]')
            if breakfast_elem:
                return breakfast_elem.inner_text().strip()
        except Exception as e:
            logger.debug(f"Error extracting breakfast: {e}")
        return ""
    
    def extract_cancellation_policy(self, rate_card) -> str:
        try:
            policy_elem = rate_card.query_selector('[data-testid="text_cancellation_policy"]')
            if policy_elem:
                text = policy_elem.inner_text().strip()
                text = re.sub(r'\s*Non Refundable.*', 'Non Refundable', text)
                return text.split('\n')[0].strip()
        except Exception as e:
            logger.debug(f"Error extracting cancellation policy: {e}")
        return ""
    
    def extract_number_of_guests(self, rate_card) -> int:
        try:
            occupancy_elem = rate_card.query_selector('[data-testid="room_inventory_occupancy"]')
            if occupancy_elem:
                icons = occupancy_elem.query_selector_all('svg[data-id="IcUserAccountFill"]')
                return len(icons)
        except Exception as e:
            logger.debug(f"Error extracting number of guests: {e}")
        return 0
    
    def extract_price_info(self, rate_card) -> Dict[str, Optional[str]]:
        price_info = {
            'price': None,
            'original_price': None,
            'currency': None,
            'shown_price_per_stay': None,
            'net_price_per_stay': None,
            'total_price_per_stay': None
        }
        
        try:
            price_summary = rate_card.query_selector('[data-testid="room_inventory_price_summary"]')
            if not price_summary:
                return price_info
            
            original_rate = price_summary.query_selector('[data-testid^="inv-original-rate-"]')
            if original_rate:
                original_text = original_rate.inner_text().strip()
                match = re.match(r'([A-Z]{3})\s*([\d,]+\.?\d*)', original_text)
                if match:
                    price_info['currency'] = match.group(1)
                    price_info['original_price'] = match.group(2).replace(',', '')
            
            cheapest_rate = price_summary.query_selector('[data-testid="room_inventory_cheapest_rate"]')
            if cheapest_rate:
                price_text = cheapest_rate.inner_text().strip()
                match = re.match(r'([A-Z]{3})\s*([\d,]+\.?\d*)', price_text)
                if match:
                    if not price_info['currency']:
                        price_info['currency'] = match.group(1)
                    price_info['price'] = match.group(2).replace(',', '')
            
            unit_label = price_summary.query_selector('[data-testid="room_inventory_price_unit_label"]')
            if unit_label:
                unit_text = unit_label.inner_text().strip()
                if 'per stay' in unit_text.lower():
                    if price_info['price']:
                        price_info['shown_price_per_stay'] = price_info['price']
                        price_info['net_price_per_stay'] = price_info['price']
                        price_info['total_price_per_stay'] = price_info['price']
                elif 'per night' in unit_text.lower() or 'per room/night' in unit_text.lower():
                    pass
            
        except Exception as e:
            logger.debug(f"Error extracting price info: {e}")
        
        return price_info
    
    def extract_taxes_and_total(self, rate_card) -> Dict[str, Optional[str]]:
        taxes_info = {
            'taxes_amount': None,
            'total_price': None
        }
        
        try:
            price_summary = rate_card.query_selector('[data-testid="room_inventory_price_summary"]')
            if price_summary:
                pass
        except Exception as e:
            logger.debug(f"Error extracting taxes: {e}")
        
        return taxes_info
    
    def scrape_rates(self, url: str) -> List[Dict]:
        logger.info(f"Scraping URL: {url}")
        self.page.goto(url, wait_until='networkidle')
        self.wait_for_page_load()
        
        rates = []
        
        try:
            room_groups = self.page.query_selector_all('[data-testid="room_inventory_group_card"]')
            logger.info(f"Found {len(room_groups)} room groups")
            
            for room_group in room_groups:
                room_name = self.extract_room_name(room_group)
                
                rate_cards = room_group.query_selector_all('[data-testid="room_inventory_card"]')
                logger.info(f"Found {len(rate_cards)} rates for room: {room_name}")
                
                for rate_card in rate_cards:
                    rate_name = self.extract_rate_name(rate_card)
                    
                    rate_data = {
                        'room_name': room_name,
                        'rate_name': rate_name,
                        'shown_currency': '',
                        'shown_price': {
                            'rate_name': rate_name
                        },
                        'net_price': '',
                        'cancellation_policy': self.extract_cancellation_policy(rate_card),
                        'breakfast': self.extract_breakfast(rate_card),
                        'number_of_guests': str(self.extract_number_of_guests(rate_card)),
                        'taxes_amount': '',
                        'total_price': '',
                        'original_price': '',
                        'shown_price_per_stay': '',
                        'net_price_per_stay': '',
                        'total_price_per_stay': ''
                    }
                    
                    price_info = self.extract_price_info(rate_card)
                    if price_info['currency']:
                        rate_data['shown_currency'] = price_info['currency']
                    if price_info['price']:
                        rate_data['net_price'] = price_info['price']
                        rate_data['shown_price']['rate_name'] = f"{price_info['currency']} {price_info['price']}"
                    if price_info['original_price']:
                        rate_data['original_price'] = price_info['original_price']
                    if price_info['shown_price_per_stay']:
                        rate_data['shown_price_per_stay'] = price_info['shown_price_per_stay']
                    if price_info['net_price_per_stay']:
                        rate_data['net_price_per_stay'] = price_info['net_price_per_stay']
                    if price_info['total_price_per_stay']:
                        rate_data['total_price_per_stay'] = price_info['total_price_per_stay']
                    
                    taxes_info = self.extract_taxes_and_total(rate_card)
                    if taxes_info['taxes_amount']:
                        rate_data['taxes_amount'] = taxes_info['taxes_amount']
                    if taxes_info['total_price']:
                        rate_data['total_price'] = taxes_info['total_price']
                    
                    rates.append(rate_data)
                    logger.info(f"Extracted rate: {rate_data['rate_name']} for {rate_data['room_name']}")
            
        except Exception as e:
            logger.error(f"Error scraping rates: {e}", exc_info=True)
        
        logger.info(f"Total rates extracted: {len(rates)}")
        return rates
    
    def scrape(self, url: Optional[str] = None, hotel_id: Optional[str] = None,
               check_in: Optional[str] = None, check_out: Optional[str] = None,
               adults: int = 1, rooms: int = 1, hotel_name: str = "") -> List[Dict]:
        if url:
            target_url = url
        elif hotel_id and check_in and check_out:
            target_url = self.generate_deep_link(hotel_id, check_in, check_out, adults, rooms, hotel_name)
            logger.info(f"Generated deep link: {target_url}")
        else:
            raise ValueError("Either url or (hotel_id, check_in, check_out) must be provided")
        
        return self.scrape_rates(target_url)
