from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float


class ResultBase(BaseModel):
    diagnosis_result: Optional[str] = None
    diagnosis_confidence: Optional[float] = None
    detailed_result: Optional[Dict[str, Any]] = None
    explanation_text: Optional[str] = None
    feature_importance: Optional[List[FeatureImportanceItem]] = None


class ResultResponse(ResultBase):
    id: int
    task_id: int
    explanation_chart_path: Optional[str] = None
    processing_log_path: Optional[str] = None
    inference_log_path: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class InferenceRequest(BaseModel):
    task_id: int


class InferenceResponse(BaseModel):
    success: bool
    message: str
    result: Optional[ResultResponse] = None


class ExplanationRequest(BaseModel):
    task_id: int


class ExplanationResponse(BaseModel):
    success: bool
    message: str
    explanation_text: Optional[str] = None
    feature_importance: Optional[List[FeatureImportanceItem]] = None
    chart_url: Optional[str] = None


class ProcessingRequest(BaseModel):
    task_id: int


class ProcessingResponse(BaseModel):
    success: bool
    message: str
    processed_data_path: Optional[str] = None
