import os
import logging
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
import json
from datetime import datetime
import base64
from io import BytesIO

logger = logging.getLogger(__name__)

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    logger.warning("Matplotlib not installed. Visualizations disabled.")

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False
    logger.warning("SHAP not installed. Feature importance will use fallback method.")

class ResultExplainer:
    def __init__(self, config):
        self.config = config
        os.makedirs(config.RESULT_FOLDER, exist_ok=True)
    
    def explain(self, model, processed_data: Dict[str, pd.DataFrame],
                inference_results: Dict[str, Any],
                method: str = 'auto') -> Dict[str, Any]:
        method = method.lower()
        
        if method == 'auto':
            if SHAP_AVAILABLE:
                method = 'shap'
            else:
                method = 'attention'
        
        if method == 'shap' and SHAP_AVAILABLE:
            return self._explain_shap(model, processed_data, inference_results)
        elif method == 'attention':
            return self._explain_attention(model, processed_data, inference_results)
        else:
            return self._explain_basic(processed_data, inference_results)
    
    def _explain_shap(self, model, processed_data: Dict[str, pd.DataFrame],
                      inference_results: Dict[str, Any]) -> Dict[str, Any]:
        try:
            combined_df = pd.concat(processed_data.values(), axis=1)
            numeric_cols = combined_df.select_dtypes(include=[np.number]).columns
            X = combined_df[numeric_cols].values.astype(np.float32)
            
            def predict_func(x):
                import torch
                modalities = {}
                start_idx = 0
                for modality_name, df in processed_data.items():
                    mod_cols = df.select_dtypes(include=[np.number]).columns
                    mod_size = len(mod_cols)
                    modalities[modality_name] = torch.tensor(
                        x[:, start_idx:start_idx+mod_size], 
                        dtype=torch.float32
                    )
                    start_idx += mod_size
                
                model.eval()
                with torch.no_grad():
                    logits = model(modalities)
                    probs = torch.softmax(logits, dim=1)
                    return probs.numpy()
            
            explainer = shap.KernelExplainer(predict_func, shap.sample(X, min(100, len(X))))
            shap_values = explainer.shap_values(X[:min(50, len(X))], nsamples=100)
            
            feature_names = list(numeric_cols)
            
            if isinstance(shap_values, list):
                shap_values_class = shap_values[1]
            else:
                shap_values_class = shap_values
            
            mean_abs_shap = np.mean(np.abs(shap_values_class), axis=0)
            top_indices = np.argsort(mean_abs_shap)[::-1][:20]
            
            top_features = [
                {
                    'feature': feature_names[i],
                    'importance': float(mean_abs_shap[i]),
                    'shap_values': shap_values_class[:, i].tolist()[:10]
                }
                for i in top_indices
            ]
            
            visualization = self._create_shap_visualization(
                shap_values_class, X[:min(50, len(X))], feature_names, top_indices
            )
            
            return {
                'method': 'shap',
                'top_features': top_features,
                'visualization': visualization,
                'summary': {
                    'total_features': len(feature_names),
                    'top_features_count': len(top_features),
                    'max_importance': float(mean_abs_shap[top_indices[0]]) if len(top_indices) > 0 else 0
                }
            }
            
        except Exception as e:
            logger.error(f"SHAP explanation failed: {e}")
            return self._explain_basic(processed_data, inference_results)
    
    def _explain_attention(self, model, processed_data: Dict[str, pd.DataFrame],
                           inference_results: Dict[str, Any]) -> Dict[str, Any]:
        try:
            combined_df = pd.concat(processed_data.values(), axis=1)
            numeric_cols = combined_df.select_dtypes(include=[np.number]).columns
            
            feature_importance = {}
            for col in numeric_cols:
                values = combined_df[col].values
                corr = np.abs(np.corrcoef(values, inference_results['predictions'])[0, 1]) if len(values) > 1 else 0
                feature_importance[col] = corr if not np.isnan(corr) else 0
            
            sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:20]
            
            top_features = [
                {
                    'feature': name,
                    'importance': float(score),
                    'mean_value': float(combined_df[name].mean()),
                    'std_value': float(combined_df[name].std())
                }
                for name, score in sorted_features
            ]
            
            visualization = self._create_attention_visualization(top_features)
            
            return {
                'method': 'attention/correlation',
                'top_features': top_features,
                'visualization': visualization,
                'summary': {
                    'total_features': len(numeric_cols),
                    'top_features_count': len(top_features),
                    'max_importance': float(sorted_features[0][1]) if sorted_features else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Attention explanation failed: {e}")
            return self._explain_basic(processed_data, inference_results)
    
    def _explain_basic(self, processed_data: Dict[str, pd.DataFrame],
                       inference_results: Dict[str, Any]) -> Dict[str, Any]:
        combined_df = pd.concat(processed_data.values(), axis=1)
        numeric_cols = combined_df.select_dtypes(include=[np.number]).columns
        
        stats = []
        for col in numeric_cols:
            col_data = combined_df[col]
            stats.append({
                'feature': col,
                'mean': float(col_data.mean()),
                'std': float(col_data.std()),
                'variance': float(col_data.var()),
                'non_zero_ratio': float((col_data != 0).sum() / len(col_data))
            })
        
        sorted_features = sorted(stats, key=lambda x: x['variance'], reverse=True)[:20]
        
        top_features = [
            {
                'feature': f['feature'],
                'importance': f['variance'],
                'mean_value': f['mean'],
                'std_value': f['std'],
                'non_zero_ratio': f['non_zero_ratio']
            }
            for f in sorted_features
        ]
        
        visualization = self._create_basic_visualization(top_features)
        
        return {
            'method': 'basic_variance',
            'top_features': top_features,
            'visualization': visualization,
            'summary': {
                'total_features': len(numeric_cols),
                'top_features_count': len(top_features),
                'note': 'Using variance-based importance (SHAP not available)'
            }
        }
    
    def _create_shap_visualization(self, shap_values, X, feature_names, top_indices):
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        try:
            fig, axes = plt.subplots(1, 2, figsize=(14, 6))
            
            top_feature_names = [feature_names[i] for i in top_indices[:10]]
            top_shap = shap_values[:, top_indices[:10]]
            top_X = X[:, top_indices[:10]]
            
            ax1 = axes[0]
            y_pos = np.arange(len(top_feature_names))
            mean_abs = np.mean(np.abs(top_shap), axis=0)
            ax1.barh(y_pos, mean_abs, color='#1f77b4')
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(top_feature_names, fontsize=8)
            ax1.set_xlabel('Mean |SHAP Value|')
            ax1.set_title('Top 10 Feature Importance (SHAP)')
            ax1.invert_yaxis()
            
            ax2 = axes[1]
            for i, feat_name in enumerate(top_feature_names[:5]):
                feat_shap = top_shap[:, i]
                feat_x = top_X[:, i]
                ax2.scatter(feat_x, feat_shap, alpha=0.5, label=feat_name[:15], s=10)
            ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
            ax2.set_xlabel('Feature Value')
            ax2.set_ylabel('SHAP Value')
            ax2.set_title('SHAP Value Distribution (Top 5)')
            ax2.legend(fontsize=7)
            
            plt.tight_layout()
            
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            plt.close(fig)
            
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return {
                'type': 'png',
                'data': image_base64,
                'charts': ['feature_importance', 'shap_scatter']
            }
            
        except Exception as e:
            logger.error(f"Failed to create SHAP visualization: {e}")
            return None
    
    def _create_attention_visualization(self, top_features):
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        try:
            fig, ax = plt.subplots(figsize=(12, 8))
            
            features = [f['feature'][:20] for f in top_features[:15]]
            importances = [f['importance'] for f in top_features[:15]]
            
            y_pos = np.arange(len(features))
            colors = plt.cm.Reds(np.linspace(0.3, 0.9, len(features)))
            
            ax.barh(y_pos, importances, color=colors)
            ax.set_yticks(y_pos)
            ax.set_yticklabels(features, fontsize=9)
            ax.set_xlabel('Importance (Correlation)')
            ax.set_title('Top Feature Importance')
            ax.invert_yaxis()
            
            for i, v in enumerate(importances):
                ax.text(v + 0.01, i, f'{v:.3f}', va='center', fontsize=8)
            
            plt.tight_layout()
            
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            plt.close(fig)
            
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return {
                'type': 'png',
                'data': image_base64,
                'charts': ['feature_importance']
            }
            
        except Exception as e:
            logger.error(f"Failed to create attention visualization: {e}")
            return None
    
    def _create_basic_visualization(self, top_features):
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        try:
            fig, axes = plt.subplots(1, 2, figsize=(14, 6))
            
            features = [f['feature'][:15] for f in top_features[:10]]
            variances = [f['importance'] for f in top_features[:10]]
            
            ax1 = axes[0]
            y_pos = np.arange(len(features))
            ax1.barh(y_pos, variances, color='#2ca02c')
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(features, fontsize=9)
            ax1.set_xlabel('Variance')
            ax1.set_title('Top Features by Variance')
            ax1.invert_yaxis()
            
            ax2 = axes[1]
            non_zero_ratios = [f.get('non_zero_ratio', 1) for f in top_features[:10]]
            x_pos = np.arange(len(features))
            ax2.bar(x_pos, non_zero_ratios, color='#ff7f0e')
            ax2.set_xticks(x_pos)
            ax2.set_xticklabels(features, rotation=45, ha='right', fontsize=8)
            ax2.set_ylabel('Non-zero Ratio')
            ax2.set_title('Feature Sparsity')
            ax2.set_ylim(0, 1.1)
            
            plt.tight_layout()
            
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            plt.close(fig)
            
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return {
                'type': 'png',
                'data': image_base64,
                'charts': ['variance', 'sparsity']
            }
            
        except Exception as e:
            logger.error(f"Failed to create basic visualization: {e}")
            return None
    
    def save_explanation(self, explanation: Dict[str, Any], task_id: int) -> str:
        explanation_data = {
            'task_id': task_id,
            'timestamp': datetime.now().isoformat(),
            'explanation': {
                'method': explanation.get('method'),
                'top_features': explanation.get('top_features', []),
                'summary': explanation.get('summary', {})
            }
        }
        
        explanation_path = os.path.join(self.config.RESULT_FOLDER, f'explanation_{task_id}.json')
        
        with open(explanation_path, 'w', encoding='utf-8') as f:
            json.dump(explanation_data, f, indent=2, ensure_ascii=False)
        
        if explanation.get('visualization'):
            viz_path = os.path.join(self.config.RESULT_FOLDER, f'visualization_{task_id}.png')
            try:
                viz_data = base64.b64decode(explanation['visualization']['data'])
                with open(viz_path, 'wb') as f:
                    f.write(viz_data)
            except Exception as e:
                logger.error(f"Failed to save visualization: {e}")
        
        logger.info(f"Explanation saved to {explanation_path}")
        return explanation_path
