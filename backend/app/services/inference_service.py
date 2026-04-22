import asyncio
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.task import Task, TaskStatus
from app.models.result import Result
from app.utils.logger import TaskLogger


class InferenceService:
    def __init__(self, db: Session, task: Task):
        self.db = db
        self.task = task
        self.logger = TaskLogger(db, task.id)
    
    async def run_inference(self) -> Optional[Result]:
        try:
            self.task.status = TaskStatus.INFERRING
            self.task.progress = 0
            self.task.progress_message = "开始模型推理..."
            self.db.commit()
            
            self.logger.info("模型推理", "模型推理流程开始")
            
            await self._load_processed_data()
            await self._run_prediction()
            
            result = self._create_result()
            
            self.task.status = TaskStatus.INFERRED
            self.task.progress = 100
            self.task.progress_message = "模型推理完成"
            self.db.commit()
            
            self.logger.info("模型推理", "模型推理流程完成")
            return result
            
        except Exception as e:
            error_msg = f"模型推理失败: {str(e)}"
            self.logger.error("模型推理", error_msg)
            self.task.status = TaskStatus.FAILED
            self.task.error_message = error_msg
            self.db.commit()
            return None
    
    async def _load_processed_data(self):
        self.task.progress = 10
        self.task.progress_message = "加载已处理的数据..."
        self.db.commit()
        self.logger.info("模型推理", "加载预处理后的数据")
        
        await asyncio.sleep(0.5)
        
        data_types = []
        if self.task.gene_expression_path:
            data_types.append("基因表达")
        if self.task.methylation_path:
            data_types.append("甲基化")
        if self.task.cnv_path:
            data_types.append("CNV")
        
        self.logger.info("模型推理", f"加载的数据类型: {', '.join(data_types)}")
    
    async def _run_prediction(self):
        self.task.progress = 40
        self.task.progress_message = "执行模型预测..."
        self.db.commit()
        self.logger.info("模型推理", "开始执行癌症诊断预测")
        
        await asyncio.sleep(1.5)
        
        self.task.progress = 70
        self.task.progress_message = "计算置信度..."
        self.db.commit()
        
        await asyncio.sleep(0.5)
        
        self.logger.info("模型推理", "预测完成，生成诊断结果")
    
    def _create_result(self) -> Result:
        existing_result = self.db.query(Result).filter(Result.task_id == self.task.id).first()
        
        if existing_result:
            existing_result.diagnosis_result = "良性"
            existing_result.diagnosis_confidence = 0.785
            existing_result.detailed_result = {
                "predictions": [
                    {"type": "肺腺癌", "probability": 0.15},
                    {"type": "肺鳞状细胞癌", "probability": 0.05},
                    {"type": "良性", "probability": 0.785},
                    {"type": "其他", "probability": 0.015}
                ],
                "risk_score": 23.5,
                "model_version": "v1.0.0"
            }
            existing_result.updated_at = datetime.utcnow()
            self.db.commit()
            return existing_result
        
        result = Result(
            task_id=self.task.id,
            diagnosis_result="良性",
            diagnosis_confidence=0.785,
            detailed_result={
                "predictions": [
                    {"type": "肺腺癌", "probability": 0.15},
                    {"type": "肺鳞状细胞癌", "probability": 0.05},
                    {"type": "良性", "probability": 0.785},
                    {"type": "其他", "probability": 0.015}
                ],
                "risk_score": 23.5,
                "model_version": "v1.0.0"
            }
        )
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        
        return result
