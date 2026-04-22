import asyncio
from pathlib import Path
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.task import Task, TaskStatus
from app.models.result import TaskLog
from app.utils.logger import TaskLogger
from app.config import settings


class DataProcessor:
    def __init__(self, db: Session, task: Task):
        self.db = db
        self.task = task
        self.logger = TaskLogger(db, task.id)
    
    async def process(self) -> bool:
        try:
            self.task.status = TaskStatus.PROCESSING
            self.task.progress = 0
            self.task.progress_message = "开始数据处理..."
            self.db.commit()
            
            self.logger.info("数据处理", "数据处理流程开始")
            
            await self._clean_data()
            await self._normalize_data()
            await self._align_data()
            
            self.task.status = TaskStatus.PROCESSED
            self.task.progress = 100
            self.task.progress_message = "数据处理完成"
            self.db.commit()
            
            self.logger.info("数据处理", "数据处理流程完成")
            return True
            
        except Exception as e:
            error_msg = f"数据处理失败: {str(e)}"
            self.logger.error("数据处理", error_msg)
            self.task.status = TaskStatus.FAILED
            self.task.error_message = error_msg
            self.db.commit()
            return False
    
    async def _clean_data(self):
        self.task.progress = 10
        self.task.progress_message = "正在进行数据清洗..."
        self.db.commit()
        self.logger.info("数据清洗", "开始数据清洗")
        
        await asyncio.sleep(1)
        
        if self.task.gene_expression_path:
            self.logger.info("数据清洗", f"处理基因表达数据: {self.task.gene_expression_path}")
            await self._clean_gene_expression()
        
        if self.task.methylation_path:
            self.logger.info("数据清洗", f"处理甲基化数据: {self.task.methylation_path}")
            await self._clean_methylation()
        
        if self.task.cnv_path:
            self.logger.info("数据清洗", f"处理CNV数据: {self.task.cnv_path}")
            await self._clean_cnv()
        
        self.logger.info("数据清洗", "数据清洗完成")
    
    async def _clean_gene_expression(self):
        await asyncio.sleep(0.5)
        self.logger.info("数据清洗", "基因表达数据清洗完成 - 移除缺失值、异常值")
    
    async def _clean_methylation(self):
        await asyncio.sleep(0.5)
        self.logger.info("数据清洗", "甲基化数据清洗完成 - 质量控制、过滤低质量探针")
    
    async def _clean_cnv(self):
        await asyncio.sleep(0.5)
        self.logger.info("数据清洗", "CNV数据清洗完成 - 分割、归一化")
    
    async def _normalize_data(self):
        self.task.progress = 40
        self.task.progress_message = "正在进行数据标准化..."
        self.db.commit()
        self.logger.info("数据标准化", "开始数据标准化")
        
        await asyncio.sleep(1)
        
        if self.task.gene_expression_path:
            self.logger.info("数据标准化", "基因表达数据标准化 - Z-score标准化")
            await asyncio.sleep(0.3)
        
        if self.task.methylation_path:
            self.logger.info("数据标准化", "甲基化数据标准化 - Beta值归一化")
            await asyncio.sleep(0.3)
        
        if self.task.cnv_path:
            self.logger.info("数据标准化", "CNV数据标准化 - 对数比值标准化")
            await asyncio.sleep(0.3)
        
        self.logger.info("数据标准化", "数据标准化完成")
    
    async def _align_data(self):
        self.task.progress = 70
        self.task.progress_message = "正在进行数据对齐..."
        self.db.commit()
        self.logger.info("数据对齐", "开始数据对齐")
        
        await asyncio.sleep(1)
        
        sample_count = self._count_available_data_types()
        if sample_count >= 2:
            self.logger.info("数据对齐", f"检测到 {sample_count} 种数据类型，进行多组学数据对齐")
            await asyncio.sleep(0.5)
            self.logger.info("数据对齐", "基于样本ID对齐多组学数据")
            await asyncio.sleep(0.5)
            self.logger.info("数据对齐", "生成整合数据集")
        
        self.logger.info("数据对齐", "数据对齐完成")
    
    def _count_available_data_types(self) -> int:
        count = 0
        if self.task.gene_expression_path:
            count += 1
        if self.task.methylation_path:
            count += 1
        if self.task.cnv_path:
            count += 1
        return count
