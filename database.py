import json
import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Database:
    
    def __init__(self, db_path: str = "traveloka_data.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                url TEXT,
                room_name TEXT,
                rate_name TEXT,
                shown_currency TEXT,
                net_price TEXT,
                cancellation_policy TEXT,
                breakfast TEXT,
                number_of_guests TEXT,
                taxes_amount TEXT,
                total_price TEXT,
                original_price TEXT,
                shown_price_per_stay TEXT,
                net_price_per_stay TEXT,
                total_price_per_stay TEXT,
                rate_data_json TEXT,
                UNIQUE(scraped_at, url, room_name, rate_name)
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_scraped_at ON rates(scraped_at)
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {self.db_path}")
    
    def save_rates(self, rates: List[Dict], url: str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        scraped_at = datetime.utcnow()
        saved_count = 0
        
        for rate in rates:
            try:
                rate_json = json.dumps(rate, ensure_ascii=False)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO rates (
                        scraped_at, url, room_name, rate_name, shown_currency,
                        net_price, cancellation_policy, breakfast, number_of_guests,
                        taxes_amount, total_price, original_price,
                        shown_price_per_stay, net_price_per_stay, total_price_per_stay,
                        rate_data_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    scraped_at.isoformat(),
                    url,
                    rate.get('room_name', ''),
                    rate.get('rate_name', ''),
                    rate.get('shown_currency', ''),
                    rate.get('net_price', ''),
                    rate.get('cancellation_policy', ''),
                    rate.get('breakfast', ''),
                    rate.get('number_of_guests', ''),
                    rate.get('taxes_amount', ''),
                    rate.get('total_price', ''),
                    rate.get('original_price', ''),
                    rate.get('shown_price_per_stay', ''),
                    rate.get('net_price_per_stay', ''),
                    rate.get('total_price_per_stay', ''),
                    rate_json
                ))
                saved_count += 1
            except Exception as e:
                logger.error(f"Error saving rate: {e}", exc_info=True)
        
        conn.commit()
        conn.close()
        logger.info(f"Saved {saved_count} rates to database")
    
    def get_latest_rates(self, url: Optional[str] = None, limit: int = 100) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if url:
            cursor.execute('''
                SELECT rate_data_json FROM rates
                WHERE url = ?
                ORDER BY scraped_at DESC
                LIMIT ?
            ''', (url, limit))
        else:
            cursor.execute('''
                SELECT rate_data_json FROM rates
                ORDER BY scraped_at DESC
                LIMIT ?
            ''', (limit,))
        
        results = cursor.fetchall()
        conn.close()
        
        rates = []
        for row in results:
            try:
                rate = json.loads(row[0])
                rates.append(rate)
            except Exception as e:
                logger.error(f"Error parsing rate JSON: {e}")
        
        return rates
    
    def get_rates_by_date(self, date: str) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT rate_data_json FROM rates
            WHERE DATE(scraped_at) = ?
            ORDER BY scraped_at DESC
        ''', (date,))
        
        results = cursor.fetchall()
        conn.close()
        
        rates = []
        for row in results:
            try:
                rate = json.loads(row[0])
                rates.append(rate)
            except Exception as e:
                logger.error(f"Error parsing rate JSON: {e}")
        
        return rates
