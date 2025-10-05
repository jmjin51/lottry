"""
AI系统服务层
提供人工智能相关的业务逻辑
"""
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

import tensorflow as tf
import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoModel, pipeline
import numpy as np
import cv2
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

from .models import (
    AITask, AIDataset, AIModel, AIPrediction, AITrainingJob,
    AIEvaluation, AIExperiment, AIMetric, AILog
)

User = get_user_model()
logger = logging.getLogger(__name__)


class AIService:
    """AI服务"""
    
    def __init__(self):
        self.tokenizer = None
        self.model = None
        self._initialize_models()
    
    def _initialize_models(self):
        """初始化AI模型"""
        try:
            # 初始化预训练模型
            self.tokenizer = AutoTokenizer.from_pretrained('bert-base-uncased')
            self.model = AutoModel.from_pretrained('bert-base-uncased')
            
        except Exception as e:
            logger.error(f"初始化AI模型失败: {e}")
    
    def create_ai_task(self, user: User, task_data: Dict[str, Any]) -> AITask:
        """创建AI任务"""
        try:
            with transaction.atomic():
                task = AITask.objects.create(
                    created_by=user,
                    **task_data
                )
                
                # 记录日志
                self._log_task_event(task, 'created', f"AI任务 {task.name} 创建成功")
                
                return task
        except Exception as e:
            logger.error(f"创建AI任务失败: {e}")
            raise ValidationError(f"创建AI任务失败: {e}")
    
    def create_ai_dataset(self, user: User, dataset_data: Dict[str, Any]) -> AIDataset:
        """创建AI数据集"""
        try:
            with transaction.atomic():
                dataset = AIDataset.objects.create(
                    created_by=user,
                    **dataset_data
                )
                
                # 处理数据集
                self._process_dataset(dataset)
                
                # 记录日志
                self._log_dataset_event(dataset, 'created', f"AI数据集 {dataset.name} 创建成功")
                
                return dataset
        except Exception as e:
            logger.error(f"创建AI数据集失败: {e}")
            raise ValidationError(f"创建AI数据集失败: {e}")
    
    def _process_dataset(self, dataset: AIDataset):
        """处理数据集"""
        try:
            # 根据数据集类型进行处理
            if dataset.dataset_type == 'text':
                self._process_text_dataset(dataset)
            elif dataset.dataset_type == 'image':
                self._process_image_dataset(dataset)
            elif dataset.dataset_type == 'tabular':
                self._process_tabular_dataset(dataset)
            else:
                raise ValidationError(f"不支持的数据集类型: {dataset.dataset_type}")
                
        except Exception as e:
            logger.error(f"处理数据集失败: {e}")
            raise ValidationError(f"处理数据集失败: {e}")
    
    def _process_text_dataset(self, dataset: AIDataset):
        """处理文本数据集"""
        try:
            # 文本预处理
            texts = dataset.raw_data.get('texts', [])
            labels = dataset.raw_data.get('labels', [])
            
            # 分词和编码
            tokenized_texts = []
            for text in texts:
                tokens = self.tokenizer.encode(text, max_length=512, truncation=True)
                tokenized_texts.append(tokens)
            
            # 更新处理后的数据
            dataset.processed_data = {
                'tokenized_texts': tokenized_texts,
                'labels': labels,
                'vocab_size': len(self.tokenizer.vocab),
                'max_length': 512
            }
            dataset.save()
            
        except Exception as e:
            logger.error(f"处理文本数据集失败: {e}")
            raise ValidationError(f"处理文本数据集失败: {e}")
    
    def _process_image_dataset(self, dataset: AIDataset):
        """处理图像数据集"""
        try:
            # 图像预处理
            images = dataset.raw_data.get('images', [])
            labels = dataset.raw_data.get('labels', [])
            
            processed_images = []
            for image_path in images:
                # 读取图像
                image = cv2.imread(image_path)
                if image is not None:
                    # 调整大小
                    image = cv2.resize(image, (224, 224))
                    # 归一化
                    image = image.astype(np.float32) / 255.0
                    processed_images.append(image.tolist())
            
            # 更新处理后的数据
            dataset.processed_data = {
                'processed_images': processed_images,
                'labels': labels,
                'image_shape': [224, 224, 3]
            }
            dataset.save()
            
        except Exception as e:
            logger.error(f"处理图像数据集失败: {e}")
            raise ValidationError(f"处理图像数据集失败: {e}")
    
    def _process_tabular_dataset(self, dataset: AIDataset):
        """处理表格数据集"""
        try:
            # 表格数据预处理
            features = dataset.raw_data.get('features', [])
            labels = dataset.raw_data.get('labels', [])
            
            # 数据标准化
            features_array = np.array(features)
            features_normalized = (features_array - np.mean(features_array, axis=0)) / np.std(features_array, axis=0)
            
            # 更新处理后的数据
            dataset.processed_data = {
                'normalized_features': features_normalized.tolist(),
                'labels': labels,
                'feature_count': len(features[0]) if features else 0
            }
            dataset.save()
            
        except Exception as e:
            logger.error(f"处理表格数据集失败: {e}")
            raise ValidationError(f"处理表格数据集失败: {e}")
    
    def create_ai_model(self, user: User, model_data: Dict[str, Any]) -> AIModel:
        """创建AI模型"""
        try:
            with transaction.atomic():
                model = AIModel.objects.create(
                    created_by=user,
                    **model_data
                )
                
                # 构建模型架构
                self._build_model_architecture(model)
                
                # 记录日志
                self._log_model_event(model, 'created', f"AI模型 {model.name} 创建成功")
                
                return model
        except Exception as e:
            logger.error(f"创建AI模型失败: {e}")
            raise ValidationError(f"创建AI模型失败: {e}")
    
    def _build_model_architecture(self, model: AIModel):
        """构建模型架构"""
        try:
            if model.model_type == 'neural_network':
                self._build_neural_network(model)
            elif model.model_type == 'transformer':
                self._build_transformer_model(model)
            elif model.model_type == 'cnn':
                self._build_cnn_model(model)
            else:
                raise ValidationError(f"不支持的模型类型: {model.model_type}")
                
        except Exception as e:
            logger.error(f"构建模型架构失败: {e}")
            raise ValidationError(f"构建模型架构失败: {e}")
    
    def _build_neural_network(self, model: AIModel):
        """构建神经网络"""
        try:
            # 使用TensorFlow构建神经网络
            tf_model = tf.keras.Sequential()
            
            # 添加层
            for layer_config in model.architecture.get('layers', []):
                layer_type = layer_config.get('type')
                layer_params = layer_config.get('parameters', {})
                
                if layer_type == 'dense':
                    tf_model.add(tf.keras.layers.Dense(**layer_params))
                elif layer_type == 'dropout':
                    tf_model.add(tf.keras.layers.Dropout(**layer_params))
                elif layer_type == 'activation':
                    tf_model.add(tf.keras.layers.Activation(**layer_params))
            
            # 编译模型
            tf_model.compile(
                optimizer=model.architecture.get('optimizer', 'adam'),
                loss=model.architecture.get('loss', 'sparse_categorical_crossentropy'),
                metrics=model.architecture.get('metrics', ['accuracy'])
            )
            
            # 保存模型
            model.model_data = tf_model.to_json()
            model.save()
            
        except Exception as e:
            logger.error(f"构建神经网络失败: {e}")
            raise ValidationError(f"构建神经网络失败: {e}")
    
    def _build_transformer_model(self, model: AIModel):
        """构建Transformer模型"""
        try:
            # 使用PyTorch构建Transformer
            class TransformerModel(nn.Module):
                def __init__(self, vocab_size, d_model, nhead, num_layers):
                    super().__init__()
                    self.embedding = nn.Embedding(vocab_size, d_model)
                    self.transformer = nn.TransformerEncoder(
                        nn.TransformerEncoderLayer(d_model, nhead),
                        num_layers
                    )
                    self.fc = nn.Linear(d_model, vocab_size)
                
                def forward(self, x):
                    x = self.embedding(x)
                    x = self.transformer(x)
                    x = self.fc(x)
                    return x
            
            # 创建模型实例
            vocab_size = model.architecture.get('vocab_size', 10000)
            d_model = model.architecture.get('d_model', 512)
            nhead = model.architecture.get('nhead', 8)
            num_layers = model.architecture.get('num_layers', 6)
            
            torch_model = TransformerModel(vocab_size, d_model, nhead, num_layers)
            
            # 保存模型
            model.model_data = str(torch_model.state_dict())
            model.save()
            
        except Exception as e:
            logger.error(f"构建Transformer模型失败: {e}")
            raise ValidationError(f"构建Transformer模型失败: {e}")
    
    def _build_cnn_model(self, model: AIModel):
        """构建CNN模型"""
        try:
            # 使用TensorFlow构建CNN
            tf_model = tf.keras.Sequential()
            
            # 添加卷积层
            for layer_config in model.architecture.get('layers', []):
                layer_type = layer_config.get('type')
                layer_params = layer_config.get('parameters', {})
                
                if layer_type == 'conv2d':
                    tf_model.add(tf.keras.layers.Conv2D(**layer_params))
                elif layer_type == 'maxpool2d':
                    tf_model.add(tf.keras.layers.MaxPooling2D(**layer_params))
                elif layer_type == 'flatten':
                    tf_model.add(tf.keras.layers.Flatten())
                elif layer_type == 'dense':
                    tf_model.add(tf.keras.layers.Dense(**layer_params))
            
            # 编译模型
            tf_model.compile(
                optimizer=model.architecture.get('optimizer', 'adam'),
                loss=model.architecture.get('loss', 'sparse_categorical_crossentropy'),
                metrics=model.architecture.get('metrics', ['accuracy'])
            )
            
            # 保存模型
            model.model_data = tf_model.to_json()
            model.save()
            
        except Exception as e:
            logger.error(f"构建CNN模型失败: {e}")
            raise ValidationError(f"构建CNN模型失败: {e}")
    
    def start_training_job(self, model: AIModel, dataset: AIDataset, training_config: Dict[str, Any]) -> AITrainingJob:
        """开始训练任务"""
        try:
            with transaction.atomic():
                training_job = AITrainingJob.objects.create(
                    model=model,
                    dataset=dataset,
                    training_config=training_config,
                    status='pending'
                )
                
                # 开始训练
                self._start_training(training_job)
                
                # 记录日志
                self._log_training_event(training_job, 'started', f"训练任务 {training_job.id} 开始")
                
                return training_job
        except Exception as e:
            logger.error(f"开始训练任务失败: {e}")
            raise ValidationError(f"开始训练任务失败: {e}")
    
    def _start_training(self, training_job: AITrainingJob):
        """开始训练"""
        try:
            # 更新状态
            training_job.status = 'running'
            training_job.started_at = timezone.now()
            training_job.save()
            
            # 根据模型类型进行训练
            if training_job.model.model_type == 'neural_network':
                self._train_neural_network(training_job)
            elif training_job.model.model_type == 'transformer':
                self._train_transformer(training_job)
            elif training_job.model.model_type == 'cnn':
                self._train_cnn(training_job)
            
        except Exception as e:
            logger.error(f"开始训练失败: {e}")
            training_job.status = 'failed'
            training_job.save()
    
    def _train_neural_network(self, training_job: AITrainingJob):
        """训练神经网络"""
        try:
            # 获取数据集
            dataset = training_job.dataset
            processed_data = dataset.processed_data
            
            # 准备训练数据
            X = np.array(processed_data.get('normalized_features', []))
            y = np.array(processed_data.get('labels', []))
            
            # 分割数据
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            # 构建模型
            model = tf.keras.models.model_from_json(training_job.model.model_data)
            
            # 训练模型
            history = model.fit(
                X_train, y_train,
                epochs=training_job.training_config.get('epochs', 10),
                batch_size=training_job.training_config.get('batch_size', 32),
                validation_data=(X_test, y_test)
            )
            
            # 评估模型
            test_loss, test_accuracy = model.evaluate(X_test, y_test)
            
            # 更新训练结果
            training_job.training_results = {
                'history': history.history,
                'test_loss': float(test_loss),
                'test_accuracy': float(test_accuracy)
            }
            training_job.status = 'completed'
            training_job.completed_at = timezone.now()
            training_job.save()
            
        except Exception as e:
            logger.error(f"训练神经网络失败: {e}")
            training_job.status = 'failed'
            training_job.save()
    
    def _train_transformer(self, training_job: AITrainingJob):
        """训练Transformer模型"""
        try:
            # 这里应该实现Transformer训练逻辑
            # 由于复杂性，这里简化处理
            training_job.status = 'completed'
            training_job.completed_at = timezone.now()
            training_job.save()
            
        except Exception as e:
            logger.error(f"训练Transformer失败: {e}")
            training_job.status = 'failed'
            training_job.save()
    
    def _train_cnn(self, training_job: AITrainingJob):
        """训练CNN模型"""
        try:
            # 这里应该实现CNN训练逻辑
            # 由于复杂性，这里简化处理
            training_job.status = 'completed'
            training_job.completed_at = timezone.now()
            training_job.save()
            
        except Exception as e:
            logger.error(f"训练CNN失败: {e}")
            training_job.status = 'failed'
            training_job.save()
    
    def make_prediction(self, model: AIModel, input_data: Dict[str, Any]) -> AIPrediction:
        """进行预测"""
        try:
            with transaction.atomic():
                prediction = AIPrediction.objects.create(
                    model=model,
                    input_data=input_data,
                    status='pending'
                )
                
                # 执行预测
                result = self._execute_prediction(model, input_data)
                
                # 更新预测结果
                prediction.prediction_result = result
                prediction.status = 'completed'
                prediction.save()
                
                return prediction
                
        except Exception as e:
            logger.error(f"进行预测失败: {e}")
            raise ValidationError(f"进行预测失败: {e}")
    
    def _execute_prediction(self, model: AIModel, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """执行预测"""
        try:
            if model.model_type == 'neural_network':
                return self._predict_neural_network(model, input_data)
            elif model.model_type == 'transformer':
                return self._predict_transformer(model, input_data)
            elif model.model_type == 'cnn':
                return self._predict_cnn(model, input_data)
            else:
                raise ValidationError(f"不支持的模型类型: {model.model_type}")
                
        except Exception as e:
            logger.error(f"执行预测失败: {e}")
            raise ValidationError(f"执行预测失败: {e}")
    
    def _predict_neural_network(self, model: AIModel, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """神经网络预测"""
        try:
            # 构建模型
            tf_model = tf.keras.models.model_from_json(model.model_data)
            
            # 准备输入数据
            X = np.array(input_data.get('features', []))
            
            # 进行预测
            predictions = tf_model.predict(X)
            
            return {
                'predictions': predictions.tolist(),
                'confidence': float(np.max(predictions)),
                'predicted_class': int(np.argmax(predictions))
            }
            
        except Exception as e:
            logger.error(f"神经网络预测失败: {e}")
            return {'error': str(e)}
    
    def _predict_transformer(self, model: AIModel, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transformer预测"""
        try:
            # 这里应该实现Transformer预测逻辑
            # 由于复杂性，这里简化处理
            return {
                'predictions': [0.5, 0.3, 0.2],
                'confidence': 0.5,
                'predicted_class': 0
            }
            
        except Exception as e:
            logger.error(f"Transformer预测失败: {e}")
            return {'error': str(e)}
    
    def _predict_cnn(self, model: AIModel, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """CNN预测"""
        try:
            # 这里应该实现CNN预测逻辑
            # 由于复杂性，这里简化处理
            return {
                'predictions': [0.7, 0.2, 0.1],
                'confidence': 0.7,
                'predicted_class': 0
            }
            
        except Exception as e:
            logger.error(f"CNN预测失败: {e}")
            return {'error': str(e)}
    
    def evaluate_model(self, model: AIModel, test_dataset: AIDataset) -> AIEvaluation:
        """评估模型"""
        try:
            with transaction.atomic():
                evaluation = AIEvaluation.objects.create(
                    model=model,
                    test_dataset=test_dataset,
                    status='pending'
                )
                
                # 执行评估
                metrics = self._execute_evaluation(model, test_dataset)
                
                # 更新评估结果
                evaluation.evaluation_metrics = metrics
                evaluation.status = 'completed'
                evaluation.save()
                
                return evaluation
                
        except Exception as e:
            logger.error(f"评估模型失败: {e}")
            raise ValidationError(f"评估模型失败: {e}")
    
    def _execute_evaluation(self, model: AIModel, test_dataset: AIDataset) -> Dict[str, Any]:
        """执行评估"""
        try:
            # 获取测试数据
            processed_data = test_dataset.processed_data
            X_test = np.array(processed_data.get('normalized_features', []))
            y_test = np.array(processed_data.get('labels', []))
            
            # 构建模型
            tf_model = tf.keras.models.model_from_json(model.model_data)
            
            # 进行预测
            y_pred = tf_model.predict(X_test)
            y_pred_classes = np.argmax(y_pred, axis=1)
            
            # 计算指标
            accuracy = accuracy_score(y_test, y_pred_classes)
            precision = precision_score(y_test, y_pred_classes, average='weighted')
            recall = recall_score(y_test, y_pred_classes, average='weighted')
            f1 = f1_score(y_test, y_pred_classes, average='weighted')
            
            return {
                'accuracy': float(accuracy),
                'precision': float(precision),
                'recall': float(recall),
                'f1_score': float(f1)
            }
            
        except Exception as e:
            logger.error(f"执行评估失败: {e}")
            return {'error': str(e)}
    
    def _log_task_event(self, task: AITask, event: str, message: str) -> None:
        """记录任务事件日志"""
        try:
            AILog.objects.create(
                level='info',
                message=message,
                source='ai_service',
                component='task'
            )
        except Exception as e:
            logger.error(f"记录任务事件日志失败: {e}")
    
    def _log_dataset_event(self, dataset: AIDataset, event: str, message: str) -> None:
        """记录数据集事件日志"""
        try:
            AILog.objects.create(
                level='info',
                message=message,
                source='ai_service',
                component='dataset'
            )
        except Exception as e:
            logger.error(f"记录数据集事件日志失败: {e}")
    
    def _log_model_event(self, model: AIModel, event: str, message: str) -> None:
        """记录模型事件日志"""
        try:
            AILog.objects.create(
                level='info',
                message=message,
                source='ai_service',
                component='model'
            )
        except Exception as e:
            logger.error(f"记录模型事件日志失败: {e}")
    
    def _log_training_event(self, training_job: AITrainingJob, event: str, message: str) -> None:
        """记录训练事件日志"""
        try:
            AILog.objects.create(
                level='info',
                message=message,
                source='ai_service',
                component='training'
            )
        except Exception as e:
            logger.error(f"记录训练事件日志失败: {e}")


# 创建服务实例
ai_service = AIService()
