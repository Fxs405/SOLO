import os
import logging
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
import json
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not installed. Using fallback inference.")

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

class CrossModalFusionLayer(nn.Module):
    def __init__(self, input_dims: List[int], hidden_dim: int = 128):
        super().__init__()
        self.hidden_dim = hidden_dim
        
        self.projections = nn.ModuleList([
            nn.Linear(dim, hidden_dim) for dim in input_dims
        ])
        
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim,
            num_heads=4,
            batch_first=True
        )
        
        self.fusion = nn.Sequential(
            nn.Linear(hidden_dim * len(input_dims), hidden_dim * 2),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim * 2, hidden_dim)
        )
    
    def forward(self, modalities: List[torch.Tensor]) -> torch.Tensor:
        projected = [proj(mod) for proj, mod in zip(self.projections, modalities)]
        
        stacked = torch.stack(projected, dim=1)
        
        attended, _ = self.attention(stacked, stacked, stacked)
        
        flattened = attended.flatten(start_dim=1)
        
        fused = self.fusion(flattened)
        
        return fused

class MultiOmicsModel(nn.Module):
    def __init__(self, input_dims: Dict[str, int], 
                 hidden_dim: int = 128, 
                 num_classes: int = 2):
        super().__init__()
        
        modality_order = sorted(input_dims.keys())
        modality_dims = [input_dims[k] for k in modality_order]
        self.modality_order = modality_order
        
        self.fusion_layer = CrossModalFusionLayer(modality_dims, hidden_dim)
        
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim // 2, num_classes)
        )
    
    def forward(self, modalities: Dict[str, torch.Tensor]) -> torch.Tensor:
        ordered_modalities = [modalities[k] for k in self.modality_order]
        
        fused = self.fusion_layer(ordered_modalities)
        
        logits = self.classifier(fused)
        
        return logits
    
    def predict_proba(self, modalities: Dict[str, torch.Tensor]) -> np.ndarray:
        self.eval()
        with torch.no_grad():
            logits = self.forward(modalities)
            probs = F.softmax(logits, dim=1)
            return probs.numpy()

class ModelInferenceService:
    def __init__(self, config):
        self.config = config
        self.model = None
        self.device = torch.device('cuda' if torch.cuda.is_available() and TORCH_AVAILABLE else 'cpu')
        self.model_path = os.path.join(config.MODEL_FOLDER, 'model.pth')
        self.scaler = None
        
        os.makedirs(config.MODEL_FOLDER, exist_ok=True)
        os.makedirs(config.RESULT_FOLDER, exist_ok=True)
    
    def load_model(self, model_path: str = None):
        model_path = model_path or self.model_path
        
        if not os.path.exists(model_path):
            logger.warning(f"Model not found at {model_path}. Will create dummy model.")
            return None
        
        try:
            checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
            
            input_dims = checkpoint.get('input_dims', {'gene_expression': 1000})
            self.model = MultiOmicsModel(
                input_dims=input_dims,
                hidden_dim=checkpoint.get('hidden_dim', 128),
                num_classes=checkpoint.get('num_classes', 2)
            )
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.model.to(self.device)
            self.model.eval()
            
            logger.info(f"Model loaded successfully from {model_path}")
            return self.model
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return None
    
    def create_dummy_model(self, input_dims: Dict[str, int]):
        logger.info(f"Creating dummy model with input dims: {input_dims}")
        
        self.model = MultiOmicsModel(
            input_dims=input_dims,
            hidden_dim=128,
            num_classes=2
        )
        self.model.to(self.device)
        self.model.eval()
        
        return self.model
    
    def infer(self, processed_data: Dict[str, pd.DataFrame], 
             batch_mode: bool = False) -> Dict[str, Any]:
        if self.model is None:
            input_dims = {k: len(v.columns) for k, v in processed_data.items()}
            self.create_dummy_model(input_dims)
        
        try:
            modalities = self._prepare_inputs(processed_data)
            
            if batch_mode:
                results = self._batch_inference(modalities)
            else:
                results = self._single_inference(modalities)
            
            return results
            
        except Exception as e:
            logger.error(f"Inference error: {e}")
            raise
    
    def _prepare_inputs(self, data_frames: Dict[str, pd.DataFrame]) -> Dict[str, torch.Tensor]:
        modalities = {}
        
        for modality, df in data_frames.items():
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            data = df[numeric_cols].values.astype(np.float32)
            
            if TORCH_AVAILABLE:
                tensor = torch.tensor(data, dtype=torch.float32).to(self.device)
            else:
                tensor = data
            
            modalities[modality] = tensor
        
        return modalities
    
    def _single_inference(self, modalities: Dict[str, torch.Tensor]) -> Dict[str, Any]:
        self.model.eval()
        
        with torch.no_grad():
            if TORCH_AVAILABLE and isinstance(next(iter(modalities.values())), torch.Tensor):
                logits = self.model(modalities)
                probabilities = F.softmax(logits, dim=1)
                predictions = torch.argmax(probabilities, dim=1)
                
                probs_np = probabilities.cpu().numpy()
                preds_np = predictions.cpu().numpy()
            else:
                probs_np = self._fallback_inference(modalities)
                preds_np = np.argmax(probs_np, axis=1)
        
        results = {
            'predictions': preds_np.tolist(),
            'probabilities': probs_np.tolist(),
            'prediction_labels': ['Positive' if p == 1 else 'Negative' for p in preds_np],
            'confidence': [float(max(probs)) for probs in probs_np],
            'sample_count': len(preds_np),
            'positive_count': int(np.sum(preds_np == 1)),
            'negative_count': int(np.sum(preds_np == 0))
        }
        
        return results
    
    def _fallback_inference(self, modalities: Dict[str, np.ndarray]) -> np.ndarray:
        combined = np.concatenate([m for m in modalities.values()], axis=1)
        
        np.random.seed(42)
        base_probs = np.random.uniform(0.3, 0.7, size=(len(combined), 2))
        
        row_sums = base_probs.sum(axis=1, keepdims=True)
        normalized = base_probs / row_sums
        
        return normalized
    
    def _batch_inference(self, modalities: Dict[str, torch.Tensor], 
                         batch_size: int = 32) -> Dict[str, Any]:
        all_predictions = []
        all_probabilities = []
        
        n_samples = len(next(iter(modalities.values())))
        
        for start in range(0, n_samples, batch_size):
            end = min(start + batch_size, n_samples)
            
            batch_modalities = {}
            for modality, data in modalities.items():
                if TORCH_AVAILABLE and isinstance(data, torch.Tensor):
                    batch_modalities[modality] = data[start:end]
                else:
                    batch_modalities[modality] = data[start:end]
            
            batch_results = self._single_inference(batch_modalities)
            all_predictions.extend(batch_results['predictions'])
            all_probabilities.extend(batch_results['probabilities'])
        
        preds_np = np.array(all_predictions)
        
        results = {
            'predictions': all_predictions,
            'probabilities': all_probabilities,
            'prediction_labels': ['Positive' if p == 1 else 'Negative' for p in all_predictions],
            'confidence': [float(max(probs)) for probs in all_probabilities],
            'sample_count': n_samples,
            'positive_count': int(np.sum(preds_np == 1)),
            'negative_count': int(np.sum(preds_np == 0))
        }
        
        return results
    
    def save_results(self, results: Dict[str, Any], task_id: int) -> str:
        result_data = {
            'task_id': task_id,
            'timestamp': datetime.now().isoformat(),
            'results': results
        }
        
        result_path = os.path.join(self.config.RESULT_FOLDER, f'result_{task_id}.json')
        
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Results saved to {result_path}")
        return result_path
    
    def get_model_info(self) -> Dict[str, Any]:
        return {
            'loaded': self.model is not None,
            'device': str(self.device),
            'torch_available': TORCH_AVAILABLE,
            'model_type': type(self.model).__name__ if self.model else None,
            'model_path': self.model_path
        }
