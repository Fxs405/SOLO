export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface Token {
  access_token: string;
  token_type: string;
  user: User;
}

export interface LoginForm {
  username: string;
  password: string;
}

export interface RegisterForm {
  username: string;
  email: string;
  full_name?: string;
  password: string;
}

export type TaskStatus = 
  | 'pending'
  | 'uploaded'
  | 'processing'
  | 'processed'
  | 'inferring'
  | 'inferred'
  | 'explaining'
  | 'completed'
  | 'failed'
  | 'retrying';

export type DataType = 'gene_expression' | 'methylation' | 'cnv';

export interface Task {
  id: number;
  user_id: number;
  task_name: string;
  description: string | null;
  status: TaskStatus;
  current_stage: string | null;
  gene_expression_path: string | null;
  methylation_path: string | null;
  cnv_path: string | null;
  error_message: string | null;
  retry_count: number;
  progress: number;
  progress_message: string | null;
  created_at: string;
  updated_at: string | null;
  completed_at: string | null;
}

export interface TaskLog {
  id: number;
  task_id: number;
  stage: string;
  message: string;
  log_level: string;
  created_at: string;
}

export interface FeatureImportance {
  feature: string;
  importance: number;
}

export interface Result {
  id: number;
  task_id: number;
  diagnosis_result: string | null;
  diagnosis_confidence: number | null;
  detailed_result: any;
  explanation_text: string | null;
  explanation_chart_path: string | null;
  feature_importance: FeatureImportance[] | null;
  processing_log_path: string | null;
  inference_log_path: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface TaskOverview {
  task: Task;
  data_info: {
    data_types: string[];
    gene_expression_loaded: boolean;
    methylation_loaded: boolean;
    cnv_loaded: boolean;
  };
  result: {
    diagnosis_result: string | null;
    diagnosis_confidence: number | null;
    detailed_result: any;
    explanation_text: string | null;
    feature_importance: FeatureImportance[] | null;
    created_at: string;
  } | null;
}

export interface DashboardStats {
  users: {
    total: number;
    active: number;
    admin: number;
  };
  tasks: {
    total: number;
    completed: number;
    failed: number;
    processing: number;
    status_distribution: Record<string, number>;
  };
  recent_tasks: {
    id: number;
    name: string;
    status: string;
    user_id: number;
    created_at: string;
  }[];
}

export interface ApiResponse<T = any> {
  success: boolean;
  message: string;
  data?: T;
}
