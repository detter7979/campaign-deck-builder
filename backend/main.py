from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import os
import logging
from datetime import datetime
from dotenv import load_dotenv
import shutil

from models.schemas import (
    BrandExtractRequest,
    BrandInfo,
    CampaignData,
    CampaignExtractRequest,
    PowerPointRequest,
    PowerPointResponse,
    UploadResponse,
    HealthResponse,
    ErrorResponse
)
from services import AIService, ExcelParser, BrandExtractor, PowerPointGenerator

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Soccer Campaign Builder API",
    description="API for building soccer campaign decks with AI",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get base directory (directory containing main.py)
BASE_DIR = Path(__file__).parent

# Create necessary directories with correct paths
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
OUTPUT_DIR.mkdir(exist_ok=True, parents=True)

logger.info(f"Upload directory: {UPLOAD_DIR}")
logger.info(f"Output directory: {OUTPUT_DIR}")

# Mount static files for downloads
app.mount("/downloads", StaticFiles(directory=str(OUTPUT_DIR)), name="downloads")

# Initialize services
try:
    ai_service = AIService()
    excel_parser = ExcelParser()
    brand_extractor = BrandExtractor()
    pptx_generator = PowerPointGenerator(str(OUTPUT_DIR))
    logger.info("All services initialized successfully")
except Exception as e:
    logger.error(f"Error initializing services: {str(e)}")
    raise


@app.on_event("startup")
async def startup_event():
    """Startup event handler"""
    logger.info("=" * 50)
    logger.info("Soccer Campaign Builder API Starting")
    logger.info(f"Version: 1.0.0")
    logger.info(f"Upload Directory: {UPLOAD_DIR}")
    logger.info(f"Output Directory: {OUTPUT_DIR}")
    logger.info(f"API Key configured: {'Yes' if os.getenv('ANTHROPIC_API_KEY') else 'No'}")
    logger.info("=" * 50)


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - health check"""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.now()
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.now()
    )


@app.post("/api/brand/extract", response_model=BrandInfo)
async def extract_brand(request: BrandExtractRequest):
    """Extract brand information from a website URL"""
    try:
        logger.info(f"Extracting brand info from: {request.url}")
        brand_info = await brand_extractor.extract_from_url(request.url)
        return BrandInfo(**brand_info)
    except Exception as e:
        logger.error(f"Error extracting brand: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/brand/validate")
async def validate_brand_url(request: BrandExtractRequest):
    """Validate if a URL is accessible"""
    try:
        validation = await brand_extractor.validate_url(request.url)
        return validation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/campaign/extract", response_model=CampaignData)
async def extract_campaign(request: CampaignExtractRequest):
    """Extract campaign data from text using AI"""
    try:
        logger.info("Extracting campaign data from text")
        campaign_data = await ai_service.extract_campaign_data(
            request.text,
            request.context
        )
        return CampaignData(**campaign_data)
    except Exception as e:
        logger.error(f"Error extracting campaign: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/campaign/creative-suggestions")
async def generate_creative_suggestions(
    campaign_data: CampaignData,
    brand_info: BrandInfo = None
):
    """Generate creative suggestions for a campaign"""
    try:
        logger.info("Generating creative suggestions")
        suggestions = await ai_service.generate_creative_suggestions(
            campaign_data.dict(),
            brand_info.dict() if brand_info else None
        )
        return suggestions
    except Exception as e:
        logger.error(f"Error generating suggestions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload/excel", response_model=UploadResponse)
async def upload_excel(file: UploadFile = File(...)):
    """Upload and parse Excel media plan"""
    try:
        # Validate file type
        if not file.filename.endswith(('.xlsx', '.xls', '.csv')):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Only .xlsx, .xls, and .csv files are supported"
            )

        # Save uploaded file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"Uploaded file: {file.filename}")

        # Get file stats
        file_stats = os.stat(file_path)

        return UploadResponse(
            filename=file.filename,
            file_type=file.content_type or "application/octet-stream",
            size=file_stats.st_size,
            uploaded_at=datetime.now()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/parse/excel")
async def parse_excel(filename: str, sheet_name: str = None):
    """Parse uploaded Excel file"""
    try:
        file_path = UPLOAD_DIR / filename

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")

        logger.info(f"Parsing Excel file: {filename}")
        parsed_data = await excel_parser.parse_media_plan(str(file_path), sheet_name)

        return parsed_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error parsing Excel: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/validate/excel")
async def validate_excel(filename: str):
    """Validate uploaded Excel file structure"""
    try:
        file_path = UPLOAD_DIR / filename

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")

        logger.info(f"Validating Excel file: {filename}")
        validation = await excel_parser.validate_media_plan(str(file_path))

        return validation

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating Excel: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/powerpoint", response_model=PowerPointResponse)
async def generate_powerpoint(request: PowerPointRequest):
    """Generate PowerPoint presentation from campaign data"""
    try:
        logger.info(f"Generating PowerPoint for campaign: {request.campaign_data.campaign_name}")

        filepath = await pptx_generator.generate_campaign_deck(
            request.campaign_data.dict(),
            request.brand_info.dict() if request.brand_info else None,
            request.template
        )

        filename = Path(filepath).name
        download_url = f"/downloads/{filename}"

        return PowerPointResponse(
            filename=filename,
            download_url=download_url,
            created_at=datetime.now()
        )

    except Exception as e:
        logger.error(f"Error generating PowerPoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/downloads/{filename}")
async def download_file(filename: str):
    """Download generated PowerPoint file"""
    try:
        file_path = OUTPUT_DIR / filename

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")

        return FileResponse(
            path=str(file_path),
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading file: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/files/uploads")
async def list_uploads():
    """List all uploaded files"""
    try:
        files = []
        for file_path in UPLOAD_DIR.iterdir():
            if file_path.is_file():
                stats = os.stat(file_path)
                files.append({
                    "filename": file_path.name,
                    "size": stats.st_size,
                    "modified": datetime.fromtimestamp(stats.st_mtime).isoformat()
                })
        return {"files": files}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/files/outputs")
async def list_outputs():
    """List all generated PowerPoint files"""
    try:
        files = []
        for file_path in OUTPUT_DIR.iterdir():
            if file_path.is_file() and file_path.suffix == '.pptx':
                stats = os.stat(file_path)
                files.append({
                    "filename": file_path.name,
                    "size": stats.st_size,
                    "created": datetime.fromtimestamp(stats.st_ctime).isoformat(),
                    "download_url": f"/downloads/{file_path.name}"
                })
        return {"files": files}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/files/uploads/{filename}")
async def delete_upload(filename: str):
    """Delete an uploaded file"""
    try:
        file_path = UPLOAD_DIR / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")

        os.remove(file_path)
        return {"message": f"File {filename} deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/files/outputs/{filename}")
async def delete_output(filename: str):
    """Delete a generated PowerPoint file"""
    try:
        file_path = OUTPUT_DIR / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")

        os.remove(file_path)
        return {"message": f"File {filename} deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "error_type": "HTTPException"}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error_type": str(type(exc).__name__)}
    )


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting server in development mode...")
    logger.info("Make sure ANTHROPIC_API_KEY is set in your .env file")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
