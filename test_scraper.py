import pytest
import json
from unittest.mock import Mock, MagicMock, patch
from scraper import TravelokaScraper


class TestTravelokaScraper:
    
    def test_generate_deep_link_basic(self):
        scraper = TravelokaScraper()
        result = scraper.generate_deep_link(
            hotel_id="9000001153383",
            check_in="20-02-2025",
            check_out="21-02-2025"
        )
        expected = "https://www.traveloka.com/en-th/hotel/detail?spec=20.02.2025.21.02.2025.1.1.HOTEL.9000001153383."
        assert expected in result
        assert "9000001153383" in result
    
    def test_generate_deep_link_with_all_params(self):
        scraper = TravelokaScraper()
        result = scraper.generate_deep_link(
            hotel_id="9000001153383",
            check_in="20-02-2025",
            check_out="21-02-2025",
            adults=2,
            rooms=2,
            hotel_name="test hotel"
        )
        assert "20.02.2025" in result
        assert "21.02.2025" in result
        assert "2.2" in result
        assert "9000001153383" in result
        assert "%20" in result or "test" in result
    
    def test_generate_deep_link_hotel_name_encoding(self):
        scraper = TravelokaScraper()
        result = scraper.generate_deep_link(
            hotel_id="123",
            check_in="01-01-2025",
            check_out="02-01-2025",
            hotel_name="hotel & spa"
        )
        assert "%26" in result or "&" in result
    
    def test_extract_room_name_success(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_elem = Mock()
        mock_elem.inner_text.return_value = "  Deluxe Ocean View  "
        mock_card.query_selector.return_value = mock_elem
        
        result = scraper.extract_room_name(mock_card)
        assert result == "Deluxe Ocean View"
        mock_card.query_selector.assert_called_with('[data-testid="room-name-2"]')
    
    def test_extract_room_name_not_found(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_card.query_selector.return_value = None
        
        result = scraper.extract_room_name(mock_card)
        assert result == ""
    
    def test_extract_room_name_exception(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_card.query_selector.side_effect = Exception("Error")
        
        result = scraper.extract_room_name(mock_card)
        assert result == ""
    
    def test_extract_rate_name_success(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_elem = Mock()
        mock_elem.inner_text.return_value = "Deluxe Room With Sea View"
        mock_card.query_selector.return_value = mock_elem
        
        result = scraper.extract_rate_name(mock_card)
        assert result == "Deluxe Room With Sea View"
    
    def test_extract_breakfast_success(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_elem = Mock()
        mock_elem.inner_text.return_value = "Without Breakfast"
        mock_card.query_selector.return_value = mock_elem
        
        result = scraper.extract_breakfast(mock_card)
        assert result == "Without Breakfast"
    
    def test_extract_cancellation_policy_success(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_elem = Mock()
        mock_elem.inner_text.return_value = "Non Refundable"
        mock_card.query_selector.return_value = mock_elem
        
        result = scraper.extract_cancellation_policy(mock_card)
        assert result == "Non Refundable"
    
    def test_extract_cancellation_policy_with_extra_text(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_elem = Mock()
        mock_elem.inner_text.return_value = "Non Refundable\nSome extra text"
        mock_card.query_selector.return_value = mock_elem
        
        result = scraper.extract_cancellation_policy(mock_card)
        assert result == "Non Refundable"
    
    def test_extract_number_of_guests_success(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_occupancy = Mock()
        mock_icon1 = Mock()
        mock_icon2 = Mock()
        mock_occupancy.query_selector_all.return_value = [mock_icon1, mock_icon2]
        mock_card.query_selector.return_value = mock_occupancy
        
        result = scraper.extract_number_of_guests(mock_card)
        assert result == 2
    
    def test_extract_number_of_guests_not_found(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_card.query_selector.return_value = None
        
        result = scraper.extract_number_of_guests(mock_card)
        assert result == 0
    
    def test_extract_price_info_with_discount(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_summary = Mock()
        
        mock_original = Mock()
        mock_original.inner_text.return_value = "THB 3,405.17"
        
        mock_cheapest = Mock()
        mock_cheapest.inner_text.return_value = "THB 2,647.81"
        
        def query_selector_side_effect(selector):
            if selector == '[data-testid="room_inventory_price_summary"]':
                return mock_summary
            elif selector == '[data-testid^="inv-original-rate-"]':
                return mock_original
            elif selector == '[data-testid="room_inventory_cheapest_rate"]':
                return mock_cheapest
            elif selector == '[data-testid="room_inventory_price_unit_label"]':
                return None
            return None
        
        mock_summary.query_selector.side_effect = query_selector_side_effect
        mock_card.query_selector.return_value = mock_summary
        
        result = scraper.extract_price_info(mock_card)
        assert result['currency'] == "THB"
        assert result['original_price'] == "3405.17"
        assert result['price'] == "2647.81"
    
    def test_extract_price_info_without_discount(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_summary = Mock()
        
        mock_cheapest = Mock()
        mock_cheapest.inner_text.return_value = "THB 2,647.81"
        
        def query_selector_side_effect(selector):
            if selector == '[data-testid="room_inventory_price_summary"]':
                return mock_summary
            elif selector == '[data-testid^="inv-original-rate-"]':
                return None
            elif selector == '[data-testid="room_inventory_cheapest_rate"]':
                return mock_cheapest
            elif selector == '[data-testid="room_inventory_price_unit_label"]':
                return None
            return None
        
        mock_summary.query_selector.side_effect = query_selector_side_effect
        mock_card.query_selector.return_value = mock_summary
        
        result = scraper.extract_price_info(mock_card)
        assert result['currency'] == "THB"
        assert result['price'] == "2647.81"
        assert result['original_price'] is None
    
    def test_extract_price_info_per_stay(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_summary = Mock()
        
        mock_cheapest = Mock()
        mock_cheapest.inner_text.return_value = "THB 2,647.81"
        
        mock_unit_label = Mock()
        mock_unit_label.inner_text.return_value = "per stay"
        
        def query_selector_side_effect(selector):
            if selector == '[data-testid="room_inventory_price_summary"]':
                return mock_summary
            elif selector == '[data-testid="room_inventory_cheapest_rate"]':
                return mock_cheapest
            elif selector == '[data-testid="room_inventory_price_unit_label"]':
                return mock_unit_label
            return None
        
        mock_summary.query_selector.side_effect = query_selector_side_effect
        mock_card.query_selector.return_value = mock_summary
        
        result = scraper.extract_price_info(mock_card)
        assert result['price'] == "2647.81"
        assert result['shown_price_per_stay'] == "2647.81"
        assert result['net_price_per_stay'] == "2647.81"
        assert result['total_price_per_stay'] == "2647.81"
    
    def test_extract_taxes_and_total(self):
        scraper = TravelokaScraper()
        mock_card = Mock()
        mock_summary = Mock()
        mock_card.query_selector.return_value = mock_summary
        
        result = scraper.extract_taxes_and_total(mock_card)
        assert 'taxes_amount' in result
        assert 'total_price' in result
    
    def test_scrape_missing_params(self):
        scraper = TravelokaScraper()
        with pytest.raises(ValueError):
            scraper.scrape()


class TestDatabase:
    
    def test_database_init(self):
        from database import Database
        import os
        test_db = "test_traveloka.db"
        if os.path.exists(test_db):
            os.remove(test_db)
        
        db = Database(test_db)
        assert os.path.exists(test_db)
        
        import sqlite3
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rates'")
        result = cursor.fetchone()
        assert result is not None
        conn.close()
        
        os.remove(test_db)
    
    def test_save_rates(self):
        from database import Database
        import os
        test_db = "test_traveloka_save.db"
        if os.path.exists(test_db):
            os.remove(test_db)
        
        db = Database(test_db)
        rates = [
            {
                'room_name': 'Test Room',
                'rate_name': 'Test Rate',
                'shown_currency': 'THB',
                'net_price': '1000',
                'cancellation_policy': 'Non Refundable',
                'breakfast': 'Without Breakfast',
                'number_of_guests': '2',
                'taxes_amount': '',
                'total_price': '',
                'original_price': '',
                'shown_price_per_stay': '',
                'net_price_per_stay': '',
                'total_price_per_stay': ''
            }
        ]
        
        db.save_rates(rates, "http://test.com")
        
        saved_rates = db.get_latest_rates(limit=1)
        assert len(saved_rates) == 1
        assert saved_rates[0]['room_name'] == 'Test Room'
        assert saved_rates[0]['rate_name'] == 'Test Rate'
        
        os.remove(test_db)
    
    def test_get_latest_rates(self):
        from database import Database
        import os
        test_db = "test_traveloka_latest.db"
        if os.path.exists(test_db):
            os.remove(test_db)
        
        db = Database(test_db)
        rates = [
            {'room_name': 'Room 1', 'rate_name': 'Rate 1', 'shown_currency': 'THB', 'net_price': '1000',
             'cancellation_policy': '', 'breakfast': '', 'number_of_guests': '', 'taxes_amount': '',
             'total_price': '', 'original_price': '', 'shown_price_per_stay': '', 'net_price_per_stay': '',
             'total_price_per_stay': ''},
            {'room_name': 'Room 2', 'rate_name': 'Rate 2', 'shown_currency': 'THB', 'net_price': '2000',
             'cancellation_policy': '', 'breakfast': '', 'number_of_guests': '', 'taxes_amount': '',
             'total_price': '', 'original_price': '', 'shown_price_per_stay': '', 'net_price_per_stay': '',
             'total_price_per_stay': ''}
        ]
        
        db.save_rates(rates, "http://test.com")
        
        latest = db.get_latest_rates(limit=1)
        assert len(latest) == 1
        
        latest_all = db.get_latest_rates(limit=10)
        assert len(latest_all) >= 2
        
        os.remove(test_db)
    
    def test_get_rates_by_date(self):
        from database import Database
        import os
        from datetime import datetime
        test_db = "test_traveloka_date.db"
        if os.path.exists(test_db):
            os.remove(test_db)
        
        db = Database(test_db)
        rates = [
            {'room_name': 'Room 1', 'rate_name': 'Rate 1', 'shown_currency': 'THB', 'net_price': '1000',
             'cancellation_policy': '', 'breakfast': '', 'number_of_guests': '', 'taxes_amount': '',
             'total_price': '', 'original_price': '', 'shown_price_per_stay': '', 'net_price_per_stay': '',
             'total_price_per_stay': ''}
        ]
        
        db.save_rates(rates, "http://test.com")
        
        today = datetime.utcnow().strftime('%Y-%m-%d')
        rates_by_date = db.get_rates_by_date(today)
        assert len(rates_by_date) >= 1
        
        os.remove(test_db)


class TestScheduler:
    
    def test_scheduler_configure(self):
        from scheduler import ScraperScheduler
        scheduler = ScraperScheduler()
        
        scheduler.configure(
            url="http://test.com",
            hotel_id="123",
            check_in="01-01-2025",
            check_out="02-01-2025",
            adults=2,
            rooms=1,
            hotel_name="Test Hotel"
        )
        
        assert scheduler.url == "http://test.com"
        assert scheduler.hotel_id == "123"
        assert scheduler.check_in == "01-01-2025"
        assert scheduler.check_out == "02-01-2025"
        assert scheduler.adults == 2
        assert scheduler.rooms == 1
        assert scheduler.hotel_name == "Test Hotel"
    
    def test_scheduler_schedule_daily(self):
        from scheduler import ScraperScheduler
        scheduler = ScraperScheduler()
        scheduler.configure(url="http://test.com")
        scheduler.schedule_daily("19:00")
        
        import schedule
        jobs = schedule.jobs
        assert len(jobs) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

