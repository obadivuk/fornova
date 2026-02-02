#!/bin/bash

echo "Running Traveloka Scraper Tests..."
echo ""

pytest test_scraper.py -v --tb=short

echo ""
echo "Tests completed!"

