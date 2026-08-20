from pathlib import Path

import scrapy


class Spider(scrapy.Spider):
    name = "seznambot"
    start_urls = [
        "https://www.mesto-most.cz/"
    ]
    custom_settings = {
        "ROBOTSTXT_OBEY": False,
    }

    def parse(self, response):
        for link in response.css('a::attr(href)').getall():
            yield {'url': link}
        
        for heading in response.css('h1, h2'):
            yield {'text': heading.css('::text').get()}