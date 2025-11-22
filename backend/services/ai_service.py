import os
import json
from anthropic import Anthropic
from typing import Dict, Any, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIService:
    """Service for interacting with Claude AI API"""

    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set")
        self.client = Anthropic(api_key=api_key)
        self.model = "claude-3-5-sonnet-20241022"

    async def extract_campaign_data(self, text: str, context: Optional[str] = None) -> Dict[str, Any]:
        """Extract structured campaign data from text using Claude"""

        prompt = f"""Analyze the following campaign information and extract structured data.

Campaign Information:
{text}

{f'Additional Context: {context}' if context else ''}

Please extract and return a JSON object with the following structure:
{{
    "campaign_name": "string",
    "objective": "string (awareness/consideration/conversion)",
    "target_audience": "string",
    "budget": number,
    "duration": "string",
    "kpis": ["string"],
    "media_plan": [
        {{
            "platform": "string",
            "format": "string",
            "budget": number,
            "impressions": number or null,
            "clicks": number or null,
            "start_date": "string or null",
            "end_date": "string or null",
            "target_audience": "string or null"
        }}
    ],
    "creative_strategy": "string or null",
    "messaging": "string or null"
}}

Return ONLY the JSON object, no additional text."""

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text
            logger.info(f"Claude response: {response_text}")

            # Parse JSON from response
            campaign_data = json.loads(response_text)
            return campaign_data

        except Exception as e:
            logger.error(f"Error extracting campaign data: {str(e)}")
            raise

    async def extract_brand_info(self, html_content: str, url: str) -> Dict[str, Any]:
        """Extract brand information from website HTML using Claude"""

        prompt = f"""Analyze the following website content and extract brand information.

URL: {url}

Website Content (first 5000 chars):
{html_content[:5000]}

Please extract and return a JSON object with the following structure:
{{
    "brand_name": "string",
    "description": "string (brief brand description)",
    "logo_url": "string or null (full URL to logo image)",
    "colors": ["hex color codes if identifiable"],
    "industry": "string or null",
    "tagline": "string or null",
    "key_values": ["string (brand values/pillars)"]
}}

Return ONLY the JSON object, no additional text."""

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text
            logger.info(f"Claude brand extraction response: {response_text}")

            # Parse JSON from response
            brand_data = json.loads(response_text)
            return brand_data

        except Exception as e:
            logger.error(f"Error extracting brand info: {str(e)}")
            raise

    async def generate_creative_suggestions(self, campaign_data: Dict[str, Any], brand_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate creative campaign suggestions based on campaign and brand data"""

        brand_context = ""
        if brand_info:
            brand_context = f"""
Brand Information:
- Name: {brand_info.get('brand_name', 'N/A')}
- Industry: {brand_info.get('industry', 'N/A')}
- Values: {', '.join(brand_info.get('key_values', []))}
- Tagline: {brand_info.get('tagline', 'N/A')}
"""

        prompt = f"""Based on the following campaign and brand information, suggest creative strategies and messaging.

Campaign:
- Name: {campaign_data.get('campaign_name', 'N/A')}
- Objective: {campaign_data.get('objective', 'N/A')}
- Target Audience: {campaign_data.get('target_audience', 'N/A')}
- Budget: ${campaign_data.get('budget', 0):,.2f}

{brand_context}

Please provide creative suggestions in the following JSON format:
{{
    "creative_concepts": ["concept 1", "concept 2", "concept 3"],
    "messaging_themes": ["theme 1", "theme 2"],
    "content_ideas": {{
        "video": ["idea 1", "idea 2"],
        "social": ["idea 1", "idea 2"],
        "display": ["idea 1", "idea 2"]
    }},
    "call_to_action_suggestions": ["cta 1", "cta 2", "cta 3"]
}}

Return ONLY the JSON object, no additional text."""

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=3072,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text
            logger.info(f"Claude creative suggestions: {response_text}")

            # Parse JSON from response
            suggestions = json.loads(response_text)
            return suggestions

        except Exception as e:
            logger.error(f"Error generating creative suggestions: {str(e)}")
            raise
