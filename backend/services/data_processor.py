import os
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional, List
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)

class DataQualityIssue(Enum):
    MISSING_VALUES = 'missing_values'
    INFINITE_VALUES = 'infinite_values'
    OUTLIERS = 'outliers'
    SCALE_INCONSISTENCY = 'scale_inconsistency'
    DIMENSION_MISMATCH = 'dimension_mismatch'
    INVALID_DATA_TYPE = 'invalid_data_type'

class DataProcessor:
    def __init__(self, config):
        self.config = config
        self.imputation_strategies = {
            'mean': self._impute_mean,
            'median': self._impute_median,
            'zero': self._impute_zero,
            'drop': self._drop_missing
        }
    
    def validate_file(self, file_path: str) -> Tuple[bool, List[str]]:
        issues = []
        try:
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()
            
            if ext == '.csv':
                df = pd.read_csv(file_path)
            elif ext in ['.tsv', '.txt']:
                df = pd.read_csv(file_path, sep='\t')
            elif ext == '.json':
                df = pd.read_json(file_path)
            else:
                issues.append(f"不支持的文件格式: {ext}")
                return False, issues
            
            if df.empty:
                issues.append("文件为空")
                return False, issues
            
            data_issues = self._check_data_quality(df)
            issues.extend(data_issues)
            
            return len(issues) == 0, issues
            
        except Exception as e:
            issues.append(f"文件解析错误: {str(e)}")
            return False, issues
    
    def _check_data_quality(self, df: pd.DataFrame) -> List[str]:
        issues = []
        
        missing_count = df.isnull().sum().sum()
        if missing_count > 0:
            total_values = df.size
            missing_ratio = missing_count / total_values
            issues.append({
                'type': DataQualityIssue.MISSING_VALUES.value,
                'count': missing_count,
                'ratio': missing_ratio,
                'message': f"存在 {missing_count} 个缺失值 ({missing_ratio:.2%})"
            })
        
        if np.isinf(df.values).any():
            issues.append({
                'type': DataQualityIssue.INFINITE_VALUES.value,
                'message': "数据中存在无穷大值"
            })
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            col_mean = df[col].mean()
            col_std = df[col].std()
            if col_std > 0:
                z_scores = np.abs((df[col] - col_mean) / col_std)
                outliers = (z_scores > 3).sum()
                if outliers > len(df) * 0.05:
                    issues.append({
                        'type': DataQualityIssue.OUTLIERS.value,
                        'column': col,
                        'outlier_count': outliers,
                        'message': f"列 {col} 存在 {outliers} 个异常值 (Z-score > 3)"
                    })
                    break
        
        return issues
    
    def load_and_clean(self, file_path: str, strategy: str = 'mean') -> pd.DataFrame:
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == '.csv':
            df = pd.read_csv(file_path)
        elif ext in ['.tsv', '.txt']:
            df = pd.read_csv(file_path, sep='\t')
        elif ext == '.json':
            df = pd.read_json(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
        
        df = self._clean_data(df, strategy)
        return df
    
    def _clean_data(self, df: pd.DataFrame, strategy: str) -> pd.DataFrame:
        df = df.replace([np.inf, -np.inf], np.nan)
        
        impute_func = self.imputation_strategies.get(strategy, self._impute_mean)
        df = impute_func(df)
        
        df = self._convert_to_numeric(df)
        
        return df
    
    def _impute_mean(self, df: pd.DataFrame) -> pd.DataFrame:
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())
        return df
    
    def _impute_median(self, df: pd.DataFrame) -> pd.DataFrame:
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
        return df
    
    def _impute_zero(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.fillna(0)
    
    def _drop_missing(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.dropna()
    
    def _convert_to_numeric(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        return df
    
    def normalize(self, df: pd.DataFrame, method: str = 'zscore') -> pd.DataFrame:
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if method == 'zscore':
            df[numeric_cols] = (df[numeric_cols] - df[numeric_cols].mean()) / (df[numeric_cols].std() + 1e-8)
        elif method == 'minmax':
            df[numeric_cols] = (df[numeric_cols] - df[numeric_cols].min()) / (df[numeric_cols].max() - df[numeric_cols].min() + 1e-8)
        elif method == 'robust':
            from sklearn.preprocessing import RobustScaler
            scaler = RobustScaler()
            df[numeric_cols] = scaler.fit_transform(df[numeric_cols])
        
        return df
    
    def align_features(self, dfs: Dict[str, pd.DataFrame], 
                       reference_features: Optional[List[str]] = None) -> Dict[str, pd.DataFrame]:
        if not dfs:
            return {}
        
        if reference_features is None:
            all_features = set()
            for df in dfs.values():
                all_features.update(df.columns.tolist())
            reference_features = sorted(all_features)
        
        aligned_dfs = {}
        for name, df in dfs.items():
            for feat in reference_features:
                if feat not in df.columns:
                    df[feat] = 0
            
            df = df[reference_features]
            aligned_dfs[name] = df
        
        return aligned_dfs
    
    def fuse_multiomics(self, dfs: Dict[str, pd.DataFrame], 
                       fusion_method: str = 'concatenate') -> pd.DataFrame:
        if len(dfs) == 1:
            return next(iter(dfs.values()))
        
        if fusion_method == 'concatenate':
            return pd.concat(dfs.values(), axis=1)
        elif fusion_method == 'average':
            aligned = self.align_features(dfs)
            combined = np.mean([df.values for df in aligned.values()], axis=0)
            return pd.DataFrame(combined, columns=list(aligned.values())[0].columns)
        elif fusion_method == 'weighted':
            aligned = self.align_features(dfs)
            weights = np.ones(len(dfs)) / len(dfs)
            combined = np.average([df.values for df in aligned.values()], axis=0, weights=weights)
            return pd.DataFrame(combined, columns=list(aligned.values())[0].columns)
        
        return pd.concat(dfs.values(), axis=1)
    
    def save_processed_data(self, df: pd.DataFrame, output_path: str) -> None:
        _, ext = os.path.splitext(output_path)
        if ext == '.csv':
            df.to_csv(output_path, index=False)
        elif ext == '.json':
            df.to_json(output_path, orient='records')
        else:
            df.to_csv(output_path, index=False)
    
    def get_data_summary(self, df: pd.DataFrame) -> Dict:
        return {
            'samples': len(df),
            'features': len(df.columns),
            'missing_values': int(df.isnull().sum().sum()),
            'infinite_values': int(np.isinf(df.values).sum()),
            'memory_usage': f"{df.memory_usage().sum() / 1024 / 1024:.2f} MB",
            'feature_types': df.dtypes.value_counts().to_dict(),
            'numeric_stats': df.describe().to_dict() if len(df.select_dtypes(include=[np.number]).columns) > 0 else {}
        }
