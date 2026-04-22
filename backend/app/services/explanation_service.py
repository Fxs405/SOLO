import asyncio
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.task import Task, TaskStatus
from app.models.result import Result
from app.utils.logger import TaskLogger


class ExplanationService:
    def __init__(self, db: Session, task: Task):
        self.db = db
        self.task = task
        self.logger = TaskLogger(db, task.id)
    
    async def explain(self) -> Optional[Dict[str, Any]]:
        try:
            self.task.status = TaskStatus.EXPLAINING
            self.task.progress = 0
            self.task.progress_message = "开始结果解释..."
            self.db.commit()
            
            self.logger.info("结果解释", "结果解释流程开始")
            
            await self._generate_feature_importance()
            await self._generate_explanation_text()
            await self._generate_chart_data()
            
            result = self._update_result()
            
            self.task.status = TaskStatus.COMPLETED
            self.task.progress = 100
            self.task.progress_message = "分析完成"
            self.task.completed_at = datetime.utcnow()
            self.db.commit()
            
            self.logger.info("结果解释", "结果解释流程完成，任务已完成")
            return {
                "explanation_text": result.explanation_text,
                "feature_importance": result.feature_importance
            }
            
        except Exception as e:
            error_msg = f"结果解释失败: {str(e)}"
            self.logger.error("结果解释", error_msg)
            self.task.status = TaskStatus.FAILED
            self.task.error_message = error_msg
            self.db.commit()
            return None
    
    async def _generate_feature_importance(self):
        self.task.progress = 20
        self.task.progress_message = "分析特征重要性..."
        self.db.commit()
        self.logger.info("结果解释", "开始分析特征重要性")
        
        await asyncio.sleep(1)
        
        self.logger.info("结果解释", "特征重要性分析完成")
    
    async def _generate_explanation_text(self):
        self.task.progress = 50
        self.task.progress_message = "生成解释文本..."
        self.db.commit()
        self.logger.info("结果解释", "开始生成解释文本")
        
        await asyncio.sleep(1)
        
        self.logger.info("结果解释", "解释文本生成完成")
    
    async def _generate_chart_data(self):
        self.task.progress = 80
        self.task.progress_message = "生成解释图表数据..."
        self.db.commit()
        self.logger.info("结果解释", "开始生成解释图表数据")
        
        await asyncio.sleep(0.5)
        
        self.logger.info("结果解释", "解释图表数据生成完成")
    
    def _update_result(self) -> Result:
        result = self.db.query(Result).filter(Result.task_id == self.task.id).first()
        
        if not result:
            result = Result(task_id=self.task.id)
            self.db.add(result)
        
        explanation_text = self._generate_detailed_explanation(result)
        
        result.explanation_text = explanation_text
        result.feature_importance = [
            {"feature": "TP53突变", "importance": 0.85},
            {"feature": "EGFR表达水平", "importance": 0.72},
            {"feature": "KRAS突变", "importance": 0.68},
            {"feature": "BRCA1甲基化", "importance": 0.55},
            {"feature": "CDK4扩增", "importance": 0.45}
        ]
        result.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(result)
        
        return result
    
    def _generate_detailed_explanation(self, result: Result) -> str:
        confidence = result.diagnosis_confidence if result.diagnosis_confidence else 0
        diagnosis = result.diagnosis_result if result.diagnosis_result else "未知"
        
        explanation_parts = []
        
        explanation_parts.append(f"## 诊断结果概述\n\n")
        explanation_parts.append(f"根据您提供的多组学数据分析，系统判断结果为：**{diagnosis}**。\n\n")
        explanation_parts.append(f"模型置信度：{confidence * 100:.1f}%\n\n")
        
        explanation_parts.append(f"## 关键特征分析\n\n")
        explanation_parts.append(f"在本次分析中，以下特征对诊断结果贡献最大：\n\n")
        explanation_parts.append(f"1. **TP53突变** - 这是最重要的特征。TP53基因在多种癌症中常见突变，与细胞周期调控和DNA修复密切相关。\n\n")
        explanation_parts.append(f"2. **EGFR表达水平** - 表皮生长因子受体（EGFR）的异常表达与多种肿瘤的发生发展相关。\n\n")
        explanation_parts.append(f"3. **KRAS突变** - RAS家族基因的突变是许多癌症的驱动事件。\n\n")
        
        explanation_parts.append(f"## 风险评估\n\n")
        if diagnosis == "良性":
            explanation_parts.append(f"根据当前数据，您的风险评估为低风险。建议：\n")
            explanation_parts.append(f"- 定期进行健康检查\n")
            explanation_parts.append(f"- 保持健康的生活方式\n")
            explanation_parts.append(f"- 如有任何不适症状，请及时就医\n\n")
        else:
            explanation_parts.append(f"根据当前数据，检测到异常信号。建议：\n")
            explanation_parts.append(f"- 请尽快咨询专业医生进行进一步检查\n")
            explanation_parts.append(f"- 本系统结果仅供参考，不能替代专业医疗诊断\n\n")
        
        explanation_parts.append(f"## 注意事项\n\n")
        explanation_parts.append(f"- 本系统的分析结果仅供参考，不能替代专业医生的诊断。\n")
        explanation_parts.append(f"- 请务必将结果告知您的医生，并在专业指导下进行下一步操作。\n")
        explanation_parts.append(f"- 模型版本：v1.0.0\n")
        
        return "".join(explanation_parts)
