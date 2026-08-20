import scrapy
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class EventsSpider(scrapy.Spider):
    name = "events"
    start_urls = ["https://www.mesto-most.cz/vismo/kalendar-akci.asp"]
    
    custom_settings = {
        'ROBOTSTXT_OBEY': False,
        'USER_AGENT': f'MestoMostEventScraper/1.0 (+{os.getenv("USER_EMAIL", "noemail@example.com")}; Job learning project)',
        'CONCURRENT_REQUESTS_PER_DOMAIN': 1,
        'DOWNLOAD_DELAY': int(os.getenv("DOWNLOAD_DELAY", "2")),
    }

    def parse(self, response):
        """Extract events from the calendar page"""
        events = response.css('li.u')
        
        for event in events:
            title = event.css('strong a::text').get()
            link = event.css('strong a::attr(href)').get()
            date_location = event.css('.n5-akce-datum strong::text').get()
            description = event.css('.n5-akce-popis::text').get()
            event_type = event.css('.n5-akce-typ a::text').get()
            
            # Clean up description
            if description:
                description = description.strip()
            
            yield {
                'title': title,
                'link': response.urljoin(link) if link else None,
                'date_location': date_location,
                'description': description,
                'event_type': event_type,
            }
        
        # Handle pagination
        next_button = response.css('span.strvpred a.aktivni')
        if next_button:
            next_page = next_button.attrib.get('href')
            if next_page:
                yield scrapy.Request(
                    response.urljoin(next_page),
                    callback=self.parse
                )