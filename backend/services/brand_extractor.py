import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, Optional
import logging
from urllib.parse import urljoin, urlparse
from .ai_service import AIService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BrandExtractor:
    """Service for extracting brand information from websites"""

    def __init__(self):
        self.ai_service = AIService()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

    async def extract_from_url(self, url: str) -> Dict[str, Any]:
        """Extract brand information from a website URL"""

        try:
            # Fetch website content
            html_content = await self._fetch_website(url)

            # Parse HTML
            soup = BeautifulSoup(html_content, 'html.parser')

            # Extract basic info using HTML parsing
            basic_info = self._parse_html_info(soup, url)

            # Use AI to extract detailed brand information
            ai_extracted = await self.ai_service.extract_brand_info(html_content, url)

            # Merge results
            brand_info = {
                **ai_extracted,
                "source_url": url
            }

            # Update logo URL if found in HTML parsing
            if basic_info.get('logo_url') and not brand_info.get('logo_url'):
                brand_info['logo_url'] = basic_info['logo_url']

            logger.info(f"Successfully extracted brand info from {url}")
            return brand_info

        except Exception as e:
            logger.error(f"Error extracting brand info from {url}: {str(e)}")
            raise

    async def _fetch_website(self, url: str) -> str:
        """Fetch website HTML content"""

        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()

            return response.text

        except requests.RequestException as e:
            logger.error(f"Error fetching website {url}: {str(e)}")
            raise

    def _parse_html_info(self, soup: BeautifulSoup, base_url: str) -> Dict[str, Any]:
        """Parse basic brand information from HTML"""

        info = {
            'brand_name': None,
            'description': None,
            'logo_url': None,
            'colors': []
        }

        # Extract title
        title = soup.find('title')
        if title:
            info['brand_name'] = title.get_text().strip()

        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            info['description'] = meta_desc.get('content', '').strip()

        # Try to find logo
        logo_candidates = []

        # Check for common logo patterns
        logo_selectors = [
            'img[alt*="logo" i]',
            'img[class*="logo" i]',
            'img[id*="logo" i]',
            '.logo img',
            '#logo img',
            'header img',
            '.header img',
            '.navbar-brand img'
        ]

        for selector in logo_selectors:
            logos = soup.select(selector)
            if logos:
                logo_candidates.extend(logos)

        # Get first logo candidate
        if logo_candidates:
            logo = logo_candidates[0]
            logo_src = logo.get('src', '')
            if logo_src:
                # Make absolute URL
                info['logo_url'] = urljoin(base_url, logo_src)

        # Extract Open Graph image as fallback
        if not info['logo_url']:
            og_image = soup.find('meta', property='og:image')
            if og_image:
                info['logo_url'] = urljoin(base_url, og_image.get('content', ''))

        return info

    def _extract_colors_from_css(self, soup: BeautifulSoup) -> list:
        """Extract color palette from CSS (basic implementation)"""

        colors = []

        # This is a simplified version - a full implementation would
        # parse CSS files and extract all color values

        # Look for inline styles with colors
        elements_with_style = soup.find_all(style=True)
        for element in elements_with_style[:20]:  # Limit to first 20
            style = element.get('style', '')
            # Simple regex to find hex colors
            import re
            hex_colors = re.findall(r'#[0-9A-Fa-f]{6}', style)
            colors.extend(hex_colors)

        # Remove duplicates and limit
        colors = list(set(colors))[:5]

        return colors

    async def validate_url(self, url: str) -> Dict[str, Any]:
        """Validate if URL is accessible"""

        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url

            response = requests.head(url, headers=self.headers, timeout=5, allow_redirects=True)

            return {
                "is_valid": response.status_code == 200,
                "status_code": response.status_code,
                "final_url": response.url,
                "content_type": response.headers.get('content-type', 'unknown')
            }

        except Exception as e:
            return {
                "is_valid": False,
                "error": str(e)
            }
