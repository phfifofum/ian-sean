"""
Source Configuration for Data Acquisition
Curated list of sources for MVP testing
"""
from typing import List

class DataAcquisitionSources:
    """Curated list of sources for MVP testing"""
    
    STARTER_SOURCES = [
        {
            "domain": "bbc.com", 
            "name": "BBC News",
            "rss_feeds": [
                "https://feeds.bbci.co.uk/news/world/rss.xml",
                "https://feeds.bbci.co.uk/news/business/rss.xml"
            ],
            "category": "mainstream_news",
            "authority_score": 90
        },
        {
            "domain": "metalsdaily.com",
            "name": "Metal Daily",
            "rss_feeds": [],
            "category": "precious_metals",
            "authority_score": 75,
            "metadata": {
                "specialization": "precious_metals_aggregator",
                "redirect_pattern": "/link/",
                "source_type": "news_aggregator",
                "primary_topics": ["gold", "silver", "platinum", "precious metals", "bullion"],
                "ingestion_method": "redirect_resolution",
                "notes": "Aggregates precious metals news from major sources via JavaScript redirects"
            }
        }
    ]
    
    @classmethod
    def get_sources(cls) -> List[dict]:
        """Get curated sources for data acquisition"""
        return cls.STARTER_SOURCES.copy()