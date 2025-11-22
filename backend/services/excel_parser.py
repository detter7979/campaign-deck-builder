import pandas as pd
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExcelParser:
    """Service for parsing Excel media plans and campaign data"""

    def __init__(self):
        self.supported_formats = ['.xlsx', '.xls', '.csv']

    async def parse_media_plan(self, file_path: str, sheet_name: Optional[str] = None) -> Dict[str, Any]:
        """Parse media plan from Excel file"""

        try:
            file_extension = Path(file_path).suffix.lower()

            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")

            # Read Excel file
            if file_extension == '.csv':
                df = pd.read_csv(file_path)
            else:
                if sheet_name:
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
                else:
                    # Read first sheet
                    df = pd.read_excel(file_path)

            logger.info(f"Loaded Excel file with {len(df)} rows and columns: {df.columns.tolist()}")

            # Clean column names
            df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

            # Parse media plan items
            media_plan = self._parse_media_items(df)

            # Calculate summary statistics
            summary = self._calculate_summary(df)

            return {
                "media_plan": media_plan,
                "summary": summary,
                "row_count": len(df),
                "columns": df.columns.tolist()
            }

        except Exception as e:
            logger.error(f"Error parsing Excel file: {str(e)}")
            raise

    def _parse_media_items(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Parse individual media plan items from dataframe"""

        media_items = []

        # Common column name mappings
        column_mappings = {
            'platform': ['platform', 'channel', 'media', 'media_channel'],
            'format': ['format', 'ad_format', 'type', 'ad_type'],
            'budget': ['budget', 'spend', 'cost', 'investment'],
            'impressions': ['impressions', 'imps', 'views'],
            'clicks': ['clicks', 'click'],
            'start_date': ['start_date', 'start', 'begin_date', 'launch_date'],
            'end_date': ['end_date', 'end', 'finish_date', 'completion_date'],
            'target_audience': ['target_audience', 'audience', 'target', 'demographic']
        }

        # Find actual column names
        actual_columns = {}
        for key, possible_names in column_mappings.items():
            for col in df.columns:
                if col in possible_names:
                    actual_columns[key] = col
                    break

        logger.info(f"Mapped columns: {actual_columns}")

        for idx, row in df.iterrows():
            item = {}

            # Extract data using mapped columns
            if 'platform' in actual_columns:
                item['platform'] = str(row[actual_columns['platform']])
            else:
                item['platform'] = f"Platform {idx + 1}"

            if 'format' in actual_columns:
                item['format'] = str(row[actual_columns['format']])
            else:
                item['format'] = "Standard"

            if 'budget' in actual_columns:
                budget_val = row[actual_columns['budget']]
                item['budget'] = float(budget_val) if pd.notna(budget_val) else 0.0
            else:
                item['budget'] = 0.0

            if 'impressions' in actual_columns:
                imp_val = row[actual_columns['impressions']]
                item['impressions'] = int(imp_val) if pd.notna(imp_val) else None
            else:
                item['impressions'] = None

            if 'clicks' in actual_columns:
                click_val = row[actual_columns['clicks']]
                item['clicks'] = int(click_val) if pd.notna(click_val) else None
            else:
                item['clicks'] = None

            if 'start_date' in actual_columns:
                date_val = row[actual_columns['start_date']]
                item['start_date'] = str(date_val) if pd.notna(date_val) else None
            else:
                item['start_date'] = None

            if 'end_date' in actual_columns:
                date_val = row[actual_columns['end_date']]
                item['end_date'] = str(date_val) if pd.notna(date_val) else None
            else:
                item['end_date'] = None

            if 'target_audience' in actual_columns:
                item['target_audience'] = str(row[actual_columns['target_audience']])
            else:
                item['target_audience'] = None

            # Only add items with valid platform
            if pd.notna(item['platform']) and item['platform'] != 'nan':
                media_items.append(item)

        return media_items

    def _calculate_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate summary statistics from media plan"""

        summary = {
            "total_rows": len(df),
            "total_budget": 0.0,
            "total_impressions": 0,
            "total_clicks": 0,
            "platforms": []
        }

        # Find budget column
        budget_cols = [col for col in df.columns if any(b in col for b in ['budget', 'spend', 'cost'])]
        if budget_cols:
            budget_col = budget_cols[0]
            summary['total_budget'] = float(df[budget_col].sum()) if budget_col in df.columns else 0.0

        # Find impressions column
        imp_cols = [col for col in df.columns if any(i in col for i in ['impression', 'imps', 'views'])]
        if imp_cols:
            imp_col = imp_cols[0]
            summary['total_impressions'] = int(df[imp_col].sum()) if imp_col in df.columns else 0

        # Find clicks column
        click_cols = [col for col in df.columns if 'click' in col]
        if click_cols:
            click_col = click_cols[0]
            summary['total_clicks'] = int(df[click_col].sum()) if click_col in df.columns else 0

        # Get unique platforms
        platform_cols = [col for col in df.columns if any(p in col for p in ['platform', 'channel', 'media'])]
        if platform_cols:
            platform_col = platform_cols[0]
            summary['platforms'] = df[platform_col].unique().tolist()

        return summary

    async def validate_media_plan(self, file_path: str) -> Dict[str, Any]:
        """Validate media plan structure and data quality"""

        try:
            data = await self.parse_media_plan(file_path)

            validation = {
                "is_valid": True,
                "errors": [],
                "warnings": []
            }

            # Check if we have any media items
            if len(data['media_plan']) == 0:
                validation['is_valid'] = False
                validation['errors'].append("No valid media plan items found")

            # Check for required data
            media_plan = data['media_plan']
            for idx, item in enumerate(media_plan):
                if item.get('budget', 0) <= 0:
                    validation['warnings'].append(f"Row {idx + 1}: Budget is zero or negative")

                if not item.get('platform'):
                    validation['errors'].append(f"Row {idx + 1}: Missing platform")

            if validation['errors']:
                validation['is_valid'] = False

            return validation

        except Exception as e:
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": []
            }
