"""
AI分析引擎
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import json
import logging
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import AIAnalysisTask, AIModel, AIPrediction, AITrainingData, AIInsight

User = get_user_model()
logger = logging.getLogger(__name__)


class AIAnalysisEngine:
    """AI分析引擎"""
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
    
    def create_analysis_task(self, task_data: Dict[str, Any]) -> AIAnalysisTask:
        """创建分析任务"""
        try:
            task = AIAnalysisTask.objects.create(
                name=task_data['name'],
                description=task_data['description'],
                task_type=task_data['task_type'],
                data_source=task_data['data_source'],
                data_config=task_data.get('data_config', {}),
                model_type=task_data['model_type'],
                model_config=task_data.get('model_config', {}),
                hyperparameters=task_data.get('hyperparameters', {}),
                created_by_id=task_data['created_by_id']
            )
            
            logger.info(f"AI分析任务创建成功: {task.id}")
            return task
            
        except Exception as e:
            logger.error(f"创建AI分析任务失败: {e}")
            raise
    
    def execute_analysis_task(self, task_id: str) -> Dict[str, Any]:
        """执行分析任务"""
        try:
            task = AIAnalysisTask.objects.get(id=task_id)
            task.status = 'running'
            task.started_at = timezone.now()
            task.save()
            
            # 根据任务类型执行不同的分析
            if task.task_type == 'prediction':
                results = self._execute_prediction_task(task)
            elif task.task_type == 'classification':
                results = self._execute_classification_task(task)
            elif task.task_type == 'clustering':
                results = self._execute_clustering_task(task)
            elif task.task_type == 'anomaly_detection':
                results = self._execute_anomaly_detection_task(task)
            elif task.task_type == 'recommendation':
                results = self._execute_recommendation_task(task)
            elif task.task_type == 'sentiment_analysis':
                results = self._execute_sentiment_analysis_task(task)
            else:
                raise ValueError(f"不支持的任务类型: {task.task_type}")
            
            # 更新任务结果
            task.status = 'completed'
            task.completed_at = timezone.now()
            task.execution_time = (task.completed_at - task.started_at).total_seconds()
            task.results = results
            task.save()
            
            logger.info(f"AI分析任务执行完成: {task.id}")
            return results
            
        except Exception as e:
            logger.error(f"执行AI分析任务失败: {e}")
            task.status = 'failed'
            task.save()
            raise
    
    def _execute_prediction_task(self, task: AIAnalysisTask) -> Dict[str, Any]:
        """执行预测任务"""
        try:
            # 获取训练数据
            data = self._load_training_data(task.data_source, task.data_config)
            
            # 数据预处理
            X, y = self._preprocess_data(data, task.model_config)
            
            # 分割数据
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # 训练模型
            model = self._create_model(task.model_type, task.hyperparameters)
            model.fit(X_train, y_train)
            
            # 预测
            y_pred = model.predict(X_test)
            
            # 计算指标
            metrics = self._calculate_metrics(y_test, y_pred, task.task_type)
            
            # 保存模型
            model_info = self._save_model(task, model, metrics)
            
            return {
                'model_info': model_info,
                'metrics': metrics,
                'predictions': y_pred.tolist(),
                'feature_importance': self._get_feature_importance(model, X.columns)
            }
            
        except Exception as e:
            logger.error(f"执行预测任务失败: {e}")
            raise
    
    def _execute_classification_task(self, task: AIAnalysisTask) -> Dict[str, Any]:
        """执行分类任务"""
        try:
            # 获取训练数据
            data = self._load_training_data(task.data_source, task.data_config)
            
            # 数据预处理
            X, y = self._preprocess_data(data, task.model_config)
            
            # 分割数据
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # 训练模型
            model = self._create_model(task.model_type, task.hyperparameters)
            model.fit(X_train, y_train)
            
            # 预测
            y_pred = model.predict(X_test)
            y_proba = model.predict_proba(X_test) if hasattr(model, 'predict_proba') else None
            
            # 计算指标
            metrics = self._calculate_metrics(y_test, y_pred, task.task_type)
            
            # 保存模型
            model_info = self._save_model(task, model, metrics)
            
            return {
                'model_info': model_info,
                'metrics': metrics,
                'predictions': y_pred.tolist(),
                'probabilities': y_proba.tolist() if y_proba is not None else None,
                'feature_importance': self._get_feature_importance(model, X.columns)
            }
            
        except Exception as e:
            logger.error(f"执行分类任务失败: {e}")
            raise
    
    def _execute_clustering_task(self, task: AIAnalysisTask) -> Dict[str, Any]:
        """执行聚类任务"""
        try:
            # 获取训练数据
            data = self._load_training_data(task.data_source, task.data_config)
            
            # 数据预处理
            X, _ = self._preprocess_data(data, task.model_config, target_column=None)
            
            # 标准化数据
            X_scaled = self.scaler.fit_transform(X)
            
            # 训练聚类模型
            model = self._create_model(task.model_type, task.hyperparameters)
            clusters = model.fit_predict(X_scaled)
            
            # 计算聚类指标
            metrics = self._calculate_clustering_metrics(X_scaled, clusters)
            
            # 保存模型
            model_info = self._save_model(task, model, metrics)
            
            return {
                'model_info': model_info,
                'metrics': metrics,
                'clusters': clusters.tolist(),
                'cluster_centers': model.cluster_centers_.tolist() if hasattr(model, 'cluster_centers_') else None
            }
            
        except Exception as e:
            logger.error(f"执行聚类任务失败: {e}")
            raise
    
    def _execute_anomaly_detection_task(self, task: AIAnalysisTask) -> Dict[str, Any]:
        """执行异常检测任务"""
        try:
            # 获取训练数据
            data = self._load_training_data(task.data_source, task.data_config)
            
            # 数据预处理
            X, _ = self._preprocess_data(data, task.model_config, target_column=None)
            
            # 标准化数据
            X_scaled = self.scaler.fit_transform(X)
            
            # 训练异常检测模型
            model = self._create_model(task.model_type, task.hyperparameters)
            anomalies = model.fit_predict(X_scaled)
            
            # 计算异常检测指标
            metrics = self._calculate_anomaly_metrics(anomalies)
            
            # 保存模型
            model_info = self._save_model(task, model, metrics)
            
            return {
                'model_info': model_info,
                'metrics': metrics,
                'anomalies': anomalies.tolist(),
                'anomaly_scores': model.decision_function(X_scaled).tolist() if hasattr(model, 'decision_function') else None
            }
            
        except Exception as e:
            logger.error(f"执行异常检测任务失败: {e}")
            raise
    
    def _execute_recommendation_task(self, task: AIAnalysisTask) -> Dict[str, Any]:
        """执行推荐任务"""
        try:
            # 获取用户行为数据
            data = self._load_training_data(task.data_source, task.data_config)
            
            # 构建用户-物品矩阵
            user_item_matrix = self._build_user_item_matrix(data)
            
            # 训练推荐模型
            model = self._create_model(task.model_type, task.hyperparameters)
            model.fit(user_item_matrix)
            
            # 生成推荐
            recommendations = self._generate_recommendations(model, user_item_matrix)
            
            # 计算推荐指标
            metrics = self._calculate_recommendation_metrics(recommendations)
            
            # 保存模型
            model_info = self._save_model(task, model, metrics)
            
            return {
                'model_info': model_info,
                'metrics': metrics,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"执行推荐任务失败: {e}")
            raise
    
    def _execute_sentiment_analysis_task(self, task: AIAnalysisTask) -> Dict[str, Any]:
        """执行情感分析任务"""
        try:
            # 获取文本数据
            data = self._load_training_data(task.data_source, task.data_config)
            
            # 文本预处理
            X, y = self._preprocess_text_data(data, task.model_config)
            
            # 分割数据
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # 训练情感分析模型
            model = self._create_model(task.model_type, task.hyperparameters)
            model.fit(X_train, y_train)
            
            # 预测
            y_pred = model.predict(X_test)
            y_proba = model.predict_proba(X_test) if hasattr(model, 'predict_proba') else None
            
            # 计算指标
            metrics = self._calculate_metrics(y_test, y_pred, task.task_type)
            
            # 保存模型
            model_info = self._save_model(task, model, metrics)
            
            return {
                'model_info': model_info,
                'metrics': metrics,
                'predictions': y_pred.tolist(),
                'probabilities': y_proba.tolist() if y_proba is not None else None
            }
            
        except Exception as e:
            logger.error(f"执行情感分析任务失败: {e}")
            raise
    
    def _load_training_data(self, data_source: str, data_config: Dict[str, Any]) -> pd.DataFrame:
        """加载训练数据"""
        try:
            # 这里应该根据data_source加载实际数据
            # 目前返回模拟数据
            np.random.seed(42)
            n_samples = data_config.get('n_samples', 1000)
            n_features = data_config.get('n_features', 10)
            
            data = pd.DataFrame(
                np.random.randn(n_samples, n_features),
                columns=[f'feature_{i}' for i in range(n_features)]
            )
            
            return data
            
        except Exception as e:
            logger.error(f"加载训练数据失败: {e}")
            raise
    
    def _preprocess_data(self, data: pd.DataFrame, model_config: Dict[str, Any], target_column: str = None) -> Tuple[np.ndarray, np.ndarray]:
        """数据预处理"""
        try:
            # 处理缺失值
            data = data.fillna(data.mean())
            
            # 选择特征
            feature_columns = model_config.get('feature_columns', data.columns.tolist())
            X = data[feature_columns]
            
            # 标准化
            if model_config.get('standardize', True):
                X = self.scaler.fit_transform(X)
            
            # 目标变量
            y = None
            if target_column and target_column in data.columns:
                y = data[target_column].values
                if model_config.get('encode_labels', True):
                    y = self.label_encoder.fit_transform(y)
            
            return X, y
            
        except Exception as e:
            logger.error(f"数据预处理失败: {e}")
            raise
    
    def _preprocess_text_data(self, data: pd.DataFrame, model_config: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
        """文本数据预处理"""
        try:
            # 这里应该实现文本预处理逻辑
            # 目前返回模拟数据
            np.random.seed(42)
            n_samples = len(data)
            n_features = model_config.get('n_features', 100)
            
            X = np.random.randn(n_samples, n_features)
            y = np.random.randint(0, 3, n_samples)  # 0: 负面, 1: 中性, 2: 正面
            
            return X, y
            
        except Exception as e:
            logger.error(f"文本数据预处理失败: {e}")
            raise
    
    def _create_model(self, model_type: str, hyperparameters: Dict[str, Any]):
        """创建模型"""
        try:
            if model_type == 'random_forest':
                return RandomForestClassifier(**hyperparameters)
            elif model_type == 'linear_regression':
                return LinearRegression(**hyperparameters)
            elif model_type == 'logistic_regression':
                return LogisticRegression(**hyperparameters)
            elif model_type == 'kmeans':
                return KMeans(**hyperparameters)
            elif model_type == 'dbscan':
                return DBSCAN(**hyperparameters)
            else:
                raise ValueError(f"不支持的模型类型: {model_type}")
                
        except Exception as e:
            logger.error(f"创建模型失败: {e}")
            raise
    
    def _calculate_metrics(self, y_true, y_pred, task_type: str) -> Dict[str, float]:
        """计算评估指标"""
        try:
            metrics = {}
            
            if task_type in ['classification', 'sentiment_analysis']:
                metrics['accuracy'] = accuracy_score(y_true, y_pred)
                metrics['precision'] = precision_score(y_true, y_pred, average='weighted')
                metrics['recall'] = recall_score(y_true, y_pred, average='weighted')
                metrics['f1_score'] = f1_score(y_true, y_pred, average='weighted')
            elif task_type == 'prediction':
                from sklearn.metrics import mean_squared_error, r2_score
                metrics['mse'] = mean_squared_error(y_true, y_pred)
                metrics['r2_score'] = r2_score(y_true, y_pred)
            
            return metrics
            
        except Exception as e:
            logger.error(f"计算指标失败: {e}")
            return {}
    
    def _calculate_clustering_metrics(self, X, clusters) -> Dict[str, float]:
        """计算聚类指标"""
        try:
            from sklearn.metrics import silhouette_score, calinski_harabasz_score
            
            metrics = {}
            metrics['silhouette_score'] = silhouette_score(X, clusters)
            metrics['calinski_harabasz_score'] = calinski_harabasz_score(X, clusters)
            metrics['n_clusters'] = len(set(clusters))
            
            return metrics
            
        except Exception as e:
            logger.error(f"计算聚类指标失败: {e}")
            return {}
    
    def _calculate_anomaly_metrics(self, anomalies) -> Dict[str, float]:
        """计算异常检测指标"""
        try:
            metrics = {}
            metrics['n_anomalies'] = np.sum(anomalies == -1)
            metrics['anomaly_rate'] = np.sum(anomalies == -1) / len(anomalies)
            
            return metrics
            
        except Exception as e:
            logger.error(f"计算异常检测指标失败: {e}")
            return {}
    
    def _calculate_recommendation_metrics(self, recommendations) -> Dict[str, float]:
        """计算推荐指标"""
        try:
            metrics = {}
            metrics['n_recommendations'] = len(recommendations)
            metrics['avg_recommendations_per_user'] = np.mean([len(recs) for recs in recommendations.values()])
            
            return metrics
            
        except Exception as e:
            logger.error(f"计算推荐指标失败: {e}")
            return {}
    
    def _get_feature_importance(self, model, feature_names) -> Dict[str, float]:
        """获取特征重要性"""
        try:
            if hasattr(model, 'feature_importances_'):
                importance_dict = dict(zip(feature_names, model.feature_importances_))
                return dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
            else:
                return {}
                
        except Exception as e:
            logger.error(f"获取特征重要性失败: {e}")
            return {}
    
    def _build_user_item_matrix(self, data: pd.DataFrame) -> np.ndarray:
        """构建用户-物品矩阵"""
        try:
            # 这里应该根据实际数据构建用户-物品矩阵
            # 目前返回模拟数据
            np.random.seed(42)
            n_users = 100
            n_items = 50
            matrix = np.random.randint(0, 6, (n_users, n_items))  # 0-5评分
            
            return matrix
            
        except Exception as e:
            logger.error(f"构建用户-物品矩阵失败: {e}")
            raise
    
    def _generate_recommendations(self, model, user_item_matrix: np.ndarray) -> Dict[int, List[int]]:
        """生成推荐"""
        try:
            # 这里应该根据模型生成实际推荐
            # 目前返回模拟推荐
            recommendations = {}
            for user_id in range(user_item_matrix.shape[0]):
                # 模拟推荐前5个物品
                recommendations[user_id] = list(range(5))
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成推荐失败: {e}")
            raise
    
    def _save_model(self, task: AIAnalysisTask, model, metrics: Dict[str, float]) -> Dict[str, Any]:
        """保存模型"""
        try:
            # 创建模型记录
            model_record = AIModel.objects.create(
                name=f"{task.name}_model",
                description=f"基于任务 {task.name} 训练的模型",
                model_type=task.model_type,
                version="1.0",
                framework="scikit-learn",
                accuracy=metrics.get('accuracy', 0.0),
                precision=metrics.get('precision', 0.0),
                recall=metrics.get('recall', 0.0),
                f1_score=metrics.get('f1_score', 0.0),
                training_data_size=1000,  # 实际应该从数据中获取
                training_time=task.execution_time,
                features=list(range(10)),  # 实际应该从数据中获取
                created_by=task.created_by
            )
            
            return {
                'model_id': str(model_record.id),
                'model_name': model_record.name,
                'metrics': metrics
            }
            
        except Exception as e:
            logger.error(f"保存模型失败: {e}")
            raise
    
    def generate_insights(self, task_id: str) -> List[AIInsight]:
        """生成AI洞察"""
        try:
            task = AIAnalysisTask.objects.get(id=task_id)
            insights = []
            
            # 基于任务结果生成洞察
            if task.results:
                # 趋势分析洞察
                if task.task_type == 'prediction':
                    insight = AIInsight.objects.create(
                        title=f"{task.name} 预测趋势分析",
                        content=f"基于 {task.model_type} 模型的预测分析显示...",
                        insight_type='trend',
                        data_source=task.data_source,
                        analysis_period="最近30天",
                        insights_data=task.results,
                        importance_score=0.8,
                        confidence_level=0.85,
                        created_by=task.created_by
                    )
                    insights.append(insight)
                
                # 模式识别洞察
                if task.task_type == 'clustering':
                    insight = AIInsight.objects.create(
                        title=f"{task.name} 用户群体分析",
                        content=f"聚类分析发现了 {task.results.get('metrics', {}).get('n_clusters', 0)} 个不同的用户群体...",
                        insight_type='pattern',
                        data_source=task.data_source,
                        analysis_period="最近30天",
                        insights_data=task.results,
                        importance_score=0.7,
                        confidence_level=0.8,
                        created_by=task.created_by
                    )
                    insights.append(insight)
            
            logger.info(f"为任务 {task_id} 生成了 {len(insights)} 个洞察")
            return insights
            
        except Exception as e:
            logger.error(f"生成AI洞察失败: {e}")
            return []
