# Traveloka Hotel Room Scraper

A Python web scraping application for extracting hotel room rates and details from Traveloka website using Playwright.

## Features

- Scrapes hotel room rates from Traveloka
- Extracts all required fields: room name, rate name, guests, cancellation policy, breakfast, prices, taxes, etc.
- Generates deep links programmatically
- Stores data in SQLite database as JSON
- Scheduled daily scraping via cron job (runs at 19:00 UTC)
- Supports both one-time scraping and scheduled runs

## Installation

### Quick Setup

Run the setup script:
```bash
./setup.sh
```

### Manual Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Install Playwright browsers:
```bash
playwright install chromium
```

## Quick Start

### One-time Scrape

Using a direct URL:
```bash
python main.py --url "https://www.traveloka.com/en-th/hotel/detail?spec=20-02-2025.21-02-2025.1.1.HOTEL.9000001153383.novotel%20hua%20hin%20cha-am%20beach%20resort%20&%20spa.2"
```

Using hotel parameters (generates deep link):
```bash
python main.py --hotel-id "9000001153383" --check-in "20-02-2025" --check-out "21-02-2025" --adults 1 --rooms 1 --hotel-name "novotel hua hin cha-am beach resort & spa"
```

### Save to File

```bash
python main.py --url "YOUR_URL" --output results.json
```

### Run as Scheduler (Daily at 19:00 UTC)

```bash
python main.py --url "YOUR_URL" --scheduler
```

The scheduler will run continuously and execute the scrape job daily at 19:00 UTC.

Custom schedule time:
```bash
python main.py --url "YOUR_URL" --scheduler --schedule-time "19:00"
```

### Skip Database Save

```bash
python main.py --url "YOUR_URL" --no-db
```

## Usage

### Using as a Python Module

```python
from scraper import TravelokaScraper
from database import Database

# Scrape rates
with TravelokaScraper(headless=True) as scraper:
    rates = scraper.scrape(url="YOUR_URL")
    
# Save to database
db = Database()
db.save_rates(rates, "YOUR_URL")

# Retrieve from database
latest_rates = db.get_latest_rates(limit=10)
rates_by_date = db.get_rates_by_date("2025-02-20")
```

## Extracted Fields

Each rate contains the following fields:

- `room_name`: Name of the room type
- `rate_name`: Name of the rate/package
- `shown_currency`: Currency code (e.g., THB)
- `shown_price`: Price information object
- `net_price`: Net price (discounted if applicable)
- `cancellation_policy`: Cancellation policy (e.g., "Non Refundable")
- `breakfast`: Breakfast information (e.g., "Without Breakfast", "Breakfast for 2")
- `number_of_guests`: Number of guests
- `taxes_amount`: Tax amount
- `total_price`: Total price including taxes
- `original_price`: Original price (if discounted)
- `shown_price_per_stay`: Price per stay (if applicable)
- `net_price_per_stay`: Net price per stay (if applicable)
- `total_price_per_stay`: Total price per stay (if applicable)

## Database

Data is stored in SQLite database (`traveloka_data.db`) with the following structure:

- Table: `rates`
- Each record contains all rate fields plus:
  - `scraped_at`: Timestamp of when data was scraped
  - `url`: URL that was scraped
  - `rate_data_json`: Complete rate data as JSON

### Database Operations

```python
from database import Database

db = Database()
rates = db.get_latest_rates(limit=10)
rates_by_date = db.get_rates_by_date("2025-02-20")
```

## Cron Job Setup

The scheduler runs continuously and checks for pending jobs every 60 seconds. For production, you may want to use system cron:

```bash
# Edit crontab
crontab -e

# Add this line to run at 19:00 UTC daily
0 19 * * * cd /path/to/fornova && /usr/bin/python3 main.py --url "YOUR_URL" --no-db --output /path/to/output.json
```

Or use the built-in scheduler:
```bash
python scheduler.py
```

## Unit Tests

This project includes comprehensive unit tests for all major components.

### Running Tests

#### Install Test Dependencies

```bash
pip install -r requirements.txt
```

#### Run All Tests

```bash
pytest test_scraper.py -v
```

Or use the test runner script:

```bash
./run_tests.sh
```

#### Run with Coverage

```bash
pytest test_scraper.py --cov=scraper --cov=database --cov=scheduler --cov-report=html
```

This will generate an HTML coverage report in `htmlcov/index.html`.

### Test Structure

#### TestTravelokaScraper

Tests for the main scraper class:

- **Deep Link Generation**: Tests for generating Traveloka deep links with various parameters
- **Room Name Extraction**: Tests for extracting room names from HTML elements
- **Rate Name Extraction**: Tests for extracting rate names
- **Breakfast Extraction**: Tests for extracting breakfast information
- **Cancellation Policy Extraction**: Tests for extracting cancellation policies
- **Guest Count Extraction**: Tests for counting number of guests from icons
- **Price Extraction**: Tests for extracting prices, including discounted prices and per-stay pricing
- **Taxes Extraction**: Tests for extracting tax information

#### TestDatabase

Tests for database operations:

- **Database Initialization**: Tests that database tables are created correctly
- **Save Rates**: Tests saving rates to the database
- **Get Latest Rates**: Tests retrieving latest rates from database
- **Get Rates by Date**: Tests filtering rates by date

#### TestScheduler

Tests for scheduler functionality:

- **Scheduler Configuration**: Tests configuring scheduler parameters
- **Daily Scheduling**: Tests scheduling daily jobs

### Test Coverage

The tests use mocking to avoid requiring actual network connections or browser instances. This makes tests:

- Fast to run
- Reliable (no network dependencies)
- Isolated (each test is independent)

### Writing New Tests

When adding new functionality, add corresponding tests:

1. Create test methods starting with `test_`
2. Use descriptive test names
3. Mock external dependencies (network, browser, etc.)
4. Test both success and failure cases
5. Test edge cases

Example:

```python
def test_new_feature_success(self):
    scraper = TravelokaScraper()
    mock_obj = Mock()
    mock_obj.some_method.return_value = "expected_value"
    
    result = scraper.new_feature(mock_obj)
    assert result == "expected_value"
```

## Notes

- The scraper uses Playwright with Chromium browser
- Runs in headless mode by default
- Waits for page content to load before scraping
- Handles dynamic content and JavaScript-rendered elements
- All prices are extracted as strings (preserving formatting)
- Currency is extracted from price text

## Troubleshooting

If scraping fails:
1. Check that Playwright browsers are installed: `playwright install chromium`
2. Verify the URL is accessible
3. Check network connectivity
4. Review logs for specific error messages

Common issues:

- **Playwright not found**: Run `playwright install chromium`
- **No rates found**: Check if the URL is correct and accessible
- **Timeout errors**: The page might be loading slowly, try increasing timeout in scraper.py

## License

This project is for educational purposes only. Please respect Traveloka's terms of service and robots.txt when scraping.
