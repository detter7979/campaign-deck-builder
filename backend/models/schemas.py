from pydantic import BaseModel, HttpUrl
from typing import Optional, List, Dict, Any
from datetime import datetime


class BrandExtractRequest(BaseModel):
    url: str


class BrandInfo(BaseModel):
    brand_name: str
    description: str
    logo_url: Optional[str] = None
    colors: List[str] = []
    industry: Optional[str] = None
    tagline: Optional[str] = None
    key_values: List[str] = []


class MediaPlanItem(BaseModel):
    platform: str
    format: str
    budget: float
    impressions: Optional[int] = None
    clicks: Optional[int] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    target_audience: Optional[str] = None


class CampaignData(BaseModel):
    campaign_name: str
    objective: str
    target_audience: str
    budget: float
    duration: str
    kpis: List[str]
    media_plan: List[MediaPlanItem]
    creative_strategy: Optional[str] = None
    messaging: Optional[str] = None


class CampaignExtractRequest(BaseModel):
    text: str
    context: Optional[str] = None


class PowerPointRequest(BaseModel):
    campaign_data: CampaignData
    brand_info: Optional[BrandInfo] = None
    template: Optional[str] = "default"


class PowerPointResponse(BaseModel):
    filename: str
    download_url: str
    created_at: datetime


class UploadResponse(BaseModel):
    filename: str
    file_type: str
    size: int
    uploaded_at: datetime


class ErrorResponse(BaseModel):
    detail: str
    error_type: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime
