from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime
from pathlib import Path
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PowerPointGenerator:
    """Service for generating PowerPoint presentations from campaign data"""

    def __init__(self, output_dir: str = "backend/outputs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

    async def generate_campaign_deck(
        self,
        campaign_data: Dict[str, Any],
        brand_info: Optional[Dict[str, Any]] = None,
        template: str = "default"
    ) -> str:
        """Generate a PowerPoint presentation for a campaign"""

        try:
            # Create presentation
            prs = Presentation()
            prs.slide_width = Inches(10)
            prs.slide_height = Inches(7.5)

            # Add slides
            self._add_title_slide(prs, campaign_data, brand_info)
            self._add_overview_slide(prs, campaign_data)
            self._add_audience_slide(prs, campaign_data)
            self._add_media_plan_slide(prs, campaign_data)
            self._add_budget_breakdown_slide(prs, campaign_data)
            self._add_kpi_slide(prs, campaign_data)
            if campaign_data.get('creative_strategy'):
                self._add_creative_strategy_slide(prs, campaign_data)
            self._add_timeline_slide(prs, campaign_data)

            # Save presentation
            filename = self._generate_filename(campaign_data.get('campaign_name', 'campaign'))
            filepath = self.output_dir / filename

            prs.save(str(filepath))
            logger.info(f"Generated PowerPoint: {filepath}")

            return str(filepath)

        except Exception as e:
            logger.error(f"Error generating PowerPoint: {str(e)}")
            raise

    def _add_title_slide(self, prs: Presentation, campaign_data: Dict[str, Any], brand_info: Optional[Dict[str, Any]]):
        """Add title slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

        # Add title
        title_box = slide.shapes.add_textbox(Inches(1), Inches(2.5), Inches(8), Inches(1))
        title_frame = title_box.text_frame
        title_frame.text = campaign_data.get('campaign_name', 'Campaign Deck')
        title_frame.paragraphs[0].font.size = Pt(44)
        title_frame.paragraphs[0].font.bold = True
        title_frame.paragraphs[0].font.color.rgb = RGBColor(0, 51, 102)
        title_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Add subtitle
        subtitle_box = slide.shapes.add_textbox(Inches(1), Inches(3.8), Inches(8), Inches(0.6))
        subtitle_frame = subtitle_box.text_frame
        subtitle_text = f"Campaign Strategy & Media Plan"
        if brand_info and brand_info.get('brand_name'):
            subtitle_text = f"{brand_info['brand_name']} - {subtitle_text}"
        subtitle_frame.text = subtitle_text
        subtitle_frame.paragraphs[0].font.size = Pt(24)
        subtitle_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Add date
        date_box = slide.shapes.add_textbox(Inches(1), Inches(6.5), Inches(8), Inches(0.4))
        date_frame = date_box.text_frame
        date_frame.text = datetime.now().strftime("%B %d, %Y")
        date_frame.paragraphs[0].font.size = Pt(14)
        date_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

    def _add_overview_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add campaign overview slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])  # Title and content

        title = slide.shapes.title
        title.text = "Campaign Overview"

        # Content
        content = slide.placeholders[1]
        tf = content.text_frame
        tf.clear()

        # Campaign objective
        p = tf.paragraphs[0]
        p.text = f"Objective: {campaign_data.get('objective', 'N/A')}"
        p.level = 0
        p.font.size = Pt(18)

        # Target audience
        p = tf.add_paragraph()
        p.text = f"Target Audience: {campaign_data.get('target_audience', 'N/A')}"
        p.level = 0
        p.font.size = Pt(18)

        # Budget
        budget = campaign_data.get('budget', 0)
        p = tf.add_paragraph()
        p.text = f"Total Budget: ${budget:,.2f}"
        p.level = 0
        p.font.size = Pt(18)

        # Duration
        p = tf.add_paragraph()
        p.text = f"Campaign Duration: {campaign_data.get('duration', 'N/A')}"
        p.level = 0
        p.font.size = Pt(18)

    def _add_audience_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add target audience slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])

        title = slide.shapes.title
        title.text = "Target Audience"

        content = slide.placeholders[1]
        tf = content.text_frame
        tf.clear()

        p = tf.paragraphs[0]
        p.text = campaign_data.get('target_audience', 'To be defined')
        p.font.size = Pt(20)

        # Add audience insights if available in media plan
        media_plan = campaign_data.get('media_plan', [])
        audiences = set()
        for item in media_plan:
            if item.get('target_audience'):
                audiences.add(item['target_audience'])

        if audiences:
            p = tf.add_paragraph()
            p.text = "\nAudience Segments:"
            p.font.size = Pt(18)
            p.font.bold = True

            for audience in audiences:
                p = tf.add_paragraph()
                p.text = audience
                p.level = 1
                p.font.size = Pt(16)

    def _add_media_plan_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add media plan overview slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])

        title = slide.shapes.title
        title.text = "Media Plan"

        # Add table
        media_plan = campaign_data.get('media_plan', [])
        if not media_plan:
            content = slide.placeholders[1]
            content.text = "No media plan data available"
            return

        rows = min(len(media_plan) + 1, 10)  # Header + data rows, max 10
        cols = 4

        left = Inches(1)
        top = Inches(2)
        width = Inches(8)
        height = Inches(4)

        table = slide.shapes.add_table(rows, cols, left, top, width, height).table

        # Set column widths
        table.columns[0].width = Inches(2.5)
        table.columns[1].width = Inches(2.5)
        table.columns[2].width = Inches(1.5)
        table.columns[3].width = Inches(1.5)

        # Header row
        headers = ['Platform', 'Format', 'Budget', 'Impressions']
        for col_idx, header in enumerate(headers):
            cell = table.cell(0, col_idx)
            cell.text = header
            cell.text_frame.paragraphs[0].font.bold = True
            cell.text_frame.paragraphs[0].font.size = Pt(12)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0, 51, 102)
            cell.text_frame.paragraphs[0].font.color.rgb = RGBColor(255, 255, 255)

        # Data rows
        for row_idx, item in enumerate(media_plan[:9], start=1):  # Max 9 items
            table.cell(row_idx, 0).text = str(item.get('platform', 'N/A'))
            table.cell(row_idx, 1).text = str(item.get('format', 'N/A'))
            table.cell(row_idx, 2).text = f"${item.get('budget', 0):,.0f}"
            impressions = item.get('impressions')
            table.cell(row_idx, 3).text = f"{impressions:,}" if impressions else 'N/A'

            # Format cells
            for col_idx in range(cols):
                cell = table.cell(row_idx, col_idx)
                cell.text_frame.paragraphs[0].font.size = Pt(10)

    def _add_budget_breakdown_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add budget breakdown slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])

        title = slide.shapes.title
        title.text = "Budget Breakdown"

        media_plan = campaign_data.get('media_plan', [])

        if not media_plan:
            return

        # Calculate budget by platform
        platform_budgets = {}
        for item in media_plan:
            platform = item.get('platform', 'Unknown')
            budget = item.get('budget', 0)
            platform_budgets[platform] = platform_budgets.get(platform, 0) + budget

        # Add content
        left = Inches(1)
        top = Inches(2)
        width = Inches(8)
        height = Inches(4.5)

        textbox = slide.shapes.add_textbox(left, top, width, height)
        tf = textbox.text_frame

        total_budget = sum(platform_budgets.values())

        for platform, budget in sorted(platform_budgets.items(), key=lambda x: x[1], reverse=True):
            percentage = (budget / total_budget * 100) if total_budget > 0 else 0

            p = tf.add_paragraph()
            p.text = f"{platform}: ${budget:,.2f} ({percentage:.1f}%)"
            p.font.size = Pt(16)
            p.space_after = Pt(12)

        # Add total
        p = tf.add_paragraph()
        p.text = f"\nTotal Budget: ${total_budget:,.2f}"
        p.font.size = Pt(20)
        p.font.bold = True

    def _add_kpi_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add KPI slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])

        title = slide.shapes.title
        title.text = "Key Performance Indicators (KPIs)"

        kpis = campaign_data.get('kpis', [])

        content = slide.placeholders[1]
        tf = content.text_frame
        tf.clear()

        if kpis:
            for kpi in kpis:
                p = tf.add_paragraph() if tf.paragraphs[0].text else tf.paragraphs[0]
                p.text = kpi
                p.level = 0
                p.font.size = Pt(18)
                p.space_after = Pt(12)
        else:
            tf.text = "KPIs to be defined based on campaign objectives"

    def _add_creative_strategy_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add creative strategy slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])

        title = slide.shapes.title
        title.text = "Creative Strategy"

        content = slide.placeholders[1]
        tf = content.text_frame
        tf.text = campaign_data.get('creative_strategy', '')
        tf.paragraphs[0].font.size = Pt(18)

        if campaign_data.get('messaging'):
            p = tf.add_paragraph()
            p.text = "\nKey Messaging:"
            p.font.size = Pt(18)
            p.font.bold = True

            p = tf.add_paragraph()
            p.text = campaign_data.get('messaging', '')
            p.level = 1
            p.font.size = Pt(16)

    def _add_timeline_slide(self, prs: Presentation, campaign_data: Dict[str, Any]):
        """Add campaign timeline slide"""

        slide = prs.slides.add_slide(prs.slide_layouts[1])

        title = slide.shapes.title
        title.text = "Campaign Timeline"

        content = slide.placeholders[1]
        tf = content.text_frame
        tf.clear()

        p = tf.paragraphs[0]
        p.text = f"Duration: {campaign_data.get('duration', 'To be determined')}"
        p.font.size = Pt(18)

        # Extract timeline from media plan
        media_plan = campaign_data.get('media_plan', [])
        dates = []
        for item in media_plan:
            if item.get('start_date'):
                dates.append(('Start', item['platform'], item['start_date']))
            if item.get('end_date'):
                dates.append(('End', item['platform'], item['end_date']))

        if dates:
            p = tf.add_paragraph()
            p.text = "\nKey Dates:"
            p.font.size = Pt(18)
            p.font.bold = True

            for date_type, platform, date in dates[:10]:  # Limit to 10
                p = tf.add_paragraph()
                p.text = f"{platform} {date_type}: {date}"
                p.level = 1
                p.font.size = Pt(14)

    def _generate_filename(self, campaign_name: str) -> str:
        """Generate unique filename for presentation"""

        # Clean campaign name
        clean_name = "".join(c for c in campaign_name if c.isalnum() or c in (' ', '-', '_'))
        clean_name = clean_name.replace(' ', '_')

        # Add timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        return f"{clean_name}_{timestamp}.pptx"
