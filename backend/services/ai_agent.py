import logging
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass
import json
import numpy as np

logger = logging.getLogger(__name__)

class DecisionType(Enum):
    RULE_BASED = 'rule_based'
    LLM_BASED = 'llm_based'
    HYBRID = 'hybrid'

class AgentAction(Enum):
    IMPUTE_MEAN = 'impute_mean'
    IMPUTE_MEDIAN = 'impute_median'
    IMPUTE_ZERO = 'impute_zero'
    DROP_MISSING = 'drop_missing'
    NORMALIZE_ZSCORE = 'normalize_zscore'
    NORMALIZE_MINMAX = 'normalize_minmax'
    FUSE_CONCATENATE = 'fuse_concatenate'
    FUSE_AVERAGE = 'fuse_average'
    RETRY = 'retry'
    ROLLBACK = 'rollback'
    NOTIFY_USER = 'notify_user'
    ABORT = 'abort'

@dataclass
class AgentDecision:
    action: AgentAction
    confidence: float
    reasoning: str
    decision_type: DecisionType
    parameters: Dict[str, Any] = None

class AIAgent:
    def __init__(self, config):
        self.config = config
        self.rules_engine = RulesEngine()
        self.use_llm = False
        self.llm_client = None
    
    def analyze_data_state(self, data_summary: Dict, issues: List[Dict] = None) -> AgentDecision:
        issues = issues or []
        
        rule_decision = self.rules_engine.evaluate(data_summary, issues)
        
        if self.use_llm and self.llm_client:
            llm_decision = self._get_llm_decision(data_summary, issues)
            final_decision = self._blend_decisions(rule_decision, llm_decision)
        else:
            final_decision = rule_decision
        
        logger.info(f"Agent Decision: {final_decision.action.value}, Confidence: {final_decision.confidence:.2f}")
        return final_decision
    
    def select_processing_strategy(self, data_summary: Dict, 
                                   data_types: List[str]) -> Dict[str, Any]:
        strategy = {
            'imputation': 'mean',
            'normalization': 'zscore',
            'fusion': 'concatenate',
            'reasoning': []
        }
        
        missing_ratio = data_summary.get('missing_values', 0) / (data_summary.get('samples', 1) * data_summary.get('features', 1))
        
        if missing_ratio < 0.05:
            strategy['imputation'] = 'mean'
            strategy['reasoning'].append("缺失率 < 5%，使用均值填充")
        elif missing_ratio < 0.2:
            strategy['imputation'] = 'median'
            strategy['reasoning'].append("缺失率 5%-20%，使用中位数填充")
        else:
            strategy['imputation'] = 'drop'
            strategy['reasoning'].append("缺失率 > 20%，删除缺失行")
        
        if len(data_types) > 1:
            strategy['fusion'] = 'concatenate'
            strategy['reasoning'].append("多组学数据，使用拼接融合")
        
        return strategy
    
    def handle_error(self, error_context: Dict, retry_count: int, 
                     max_retries: int) -> AgentDecision:
        error_type = error_context.get('type', 'unknown')
        error_message = error_context.get('message', '')
        
        rules = {
            'data_error': {
                'max_retries': 2,
                'action': AgentAction.ROLLBACK,
                'reasoning': "数据错误，回退到上一状态"
            },
            'network_error': {
                'max_retries': 5,
                'action': AgentAction.RETRY,
                'reasoning': "网络错误，重试"
            },
            'resource_error': {
                'max_retries': 3,
                'action': AgentAction.RETRY,
                'reasoning': "资源不足，等待后重试"
            },
            'unknown': {
                'max_retries': max_retries,
                'action': AgentAction.ABORT,
                'reasoning': "未知错误，中止任务"
            }
        }
        
        rule = rules.get(error_type, rules['unknown'])
        
        if retry_count < rule['max_retries']:
            return AgentDecision(
                action=AgentAction.RETRY,
                confidence=0.8,
                reasoning=f"{rule['reasoning']}（重试 {retry_count + 1}/{rule['max_retries']}）",
                decision_type=DecisionType.RULE_BASED,
                parameters={'delay': min(retry_count * 2, 10)}
            )
        else:
            return AgentDecision(
                action=rule['action'],
                confidence=0.9,
                reasoning=f"已达到最大重试次数，{rule['reasoning']}",
                decision_type=DecisionType.RULE_BASED
            )
    
    def _get_llm_decision(self, data_summary: Dict, issues: List[Dict]) -> AgentDecision:
        prompt = self._build_prompt(data_summary, issues)
        
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "你是一个生物信息学数据处理专家。根据数据状态建议最佳处理策略。"},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            
            return AgentDecision(
                action=AgentAction[result.get('action', 'IMPUTE_MEAN')],
                confidence=result.get('confidence', 0.7),
                reasoning=result.get('reasoning', 'LLM决策'),
                decision_type=DecisionType.LLM_BASED,
                parameters=result.get('parameters', {})
            )
        except Exception as e:
            logger.warning(f"LLM调用失败，使用规则引擎: {e}")
            return self.rules_engine.evaluate(data_summary, issues)
    
    def _build_prompt(self, data_summary: Dict, issues: List[Dict]) -> str:
        prompt = f"""请分析以下数据状态并建议最佳处理策略：

数据摘要：
- 样本数: {data_summary.get('samples', 0)}
- 特征数: {data_summary.get('features', 0)}
- 缺失值: {data_summary.get('missing_values', 0)}
- 内存使用: {data_summary.get('memory_usage', '0 MB')}

数据问题：
"""
        for i, issue in enumerate(issues, 1):
            prompt += f"{i}. {issue.get('type', 'unknown')}: {issue.get('message', '')}\n"
        
        prompt += """
请以JSON格式返回决策：
{
    "action": "IMPUTE_MEAN",  // 可选: IMPUTE_MEAN, IMPUTE_MEDIAN, IMPUTE_ZERO, DROP_MISSING, NORMALIZE_ZSCORE, NORMALIZE_MINMAX, FUSE_CONCATENATE, FUSE_AVERAGE, RETRY, ROLLBACK, ABORT
    "confidence": 0.85,  // 0-1之间的置信度
    "reasoning": "详细说明决策原因",
    "parameters": {"key": "value"}  // 可选参数
}
"""
        return prompt
    
    def _blend_decisions(self, rule_decision: AgentDecision, 
                         llm_decision: AgentDecision) -> AgentDecision:
        if rule_decision.action == llm_decision.action:
            return AgentDecision(
                action=rule_decision.action,
                confidence=max(rule_decision.confidence, llm_decision.confidence),
                reasoning=f"规则引擎和LLM一致: {rule_decision.reasoning} | {llm_decision.reasoning}",
                decision_type=DecisionType.HYBRID
            )
        
        if llm_decision.confidence > rule_decision.confidence + 0.2:
            return llm_decision
        
        return rule_decision

class RulesEngine:
    def evaluate(self, data_summary: Dict, issues: List[Dict]) -> AgentDecision:
        if not issues:
            return AgentDecision(
                action=AgentAction.NORMALIZE_ZSCORE,
                confidence=0.9,
                reasoning="数据质量良好，进行标准化",
                decision_type=DecisionType.RULE_BASED
            )
        
        priority_actions = []
        
        for issue in issues:
            issue_type = issue.get('type', '')
            
            if issue_type == 'missing_values':
                ratio = issue.get('ratio', 0)
                if ratio < 0.05:
                    priority_actions.append((
                        AgentAction.IMPUTE_MEAN,
                        0.85,
                        f"缺失率 {ratio:.2%} < 5%，使用均值填充"
                    ))
                elif ratio < 0.2:
                    priority_actions.append((
                        AgentAction.IMPUTE_MEDIAN,
                        0.8,
                        f"缺失率 {ratio:.2%}，使用中位数填充"
                    ))
                else:
                    priority_actions.append((
                        AgentAction.DROP_MISSING,
                        0.7,
                        f"缺失率 {ratio:.2%} > 20%，考虑删除缺失行"
                    ))
            
            elif issue_type == 'infinite_values':
                priority_actions.append((
                    AgentAction.IMPUTE_ZERO,
                    0.8,
                    "存在无穷大值，替换为0"
                ))
            
            elif issue_type == 'outliers':
                priority_actions.append((
                    AgentAction.NORMALIZE_MINMAX,
                    0.75,
                    "存在异常值，使用min-max标准化降低影响"
                ))
        
        if priority_actions:
            priority_actions.sort(key=lambda x: x[1], reverse=True)
            action, confidence, reasoning = priority_actions[0]
            
            return AgentDecision(
                action=action,
                confidence=confidence,
                reasoning=reasoning,
                decision_type=DecisionType.RULE_BASED
            )
        
        return AgentDecision(
            action=AgentAction.NORMALIZE_ZSCORE,
            confidence=0.8,
            reasoning="默认使用Z-score标准化",
            decision_type=DecisionType.RULE_BASED
        )
