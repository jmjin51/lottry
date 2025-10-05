"""
AI系统URL路由配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'models', views.AIModelViewSet, basename='ai-model')
router.register(r'datasets', views.DatasetViewSet, basename='dataset')
router.register(r'predictions', views.PredictionViewSet, basename='prediction')
router.register(r'training-jobs', views.TrainingJobViewSet, basename='training-job')
router.register(r'experiments', views.ExperimentViewSet, basename='experiment')
router.register(r'model-versions', views.ModelVersionViewSet, basename='model-version')
router.register(r'model-evaluations', views.ModelEvaluationViewSet, basename='model-evaluation')
router.register(r'model-deployments', views.ModelDeploymentViewSet, basename='model-deployment')
router.register(r'metrics', views.AIMetricViewSet, basename='ai-metric')
router.register(r'logs', views.AILogViewSet, basename='ai-log')

app_name = 'ai_system'

urlpatterns = [
    # 路由器URL
    path('', include(router.urls)),
    
    # AI模型管理
    path('models/', views.AIModelListView.as_view(), name='model-list'),
    path('models/create/', views.AIModelCreateView.as_view(), name='model-create'),
    path('models/<uuid:model_id>/', views.AIModelDetailView.as_view(), name='model-detail'),
    path('models/<uuid:model_id>/update/', views.AIModelUpdateView.as_view(), name='model-update'),
    path('models/<uuid:model_id>/delete/', views.AIModelDeleteView.as_view(), name='model-delete'),
    path('models/<uuid:model_id>/train/', views.AIModelTrainView.as_view(), name='model-train'),
    path('models/<uuid:model_id>/evaluate/', views.AIModelEvaluateView.as_view(), name='model-evaluate'),
    path('models/<uuid:model_id>/deploy/', views.AIModelDeployView.as_view(), name='model-deploy'),
    path('models/<uuid:model_id>/undeploy/', views.AIModelUndeployView.as_view(), name='model-undeploy'),
    path('models/<uuid:model_id>/predict/', views.AIModelPredictView.as_view(), name='model-predict'),
    path('models/<uuid:model_id>/status/', views.AIModelStatusView.as_view(), name='model-status'),
    path('models/<uuid:model_id>/performance/', views.AIModelPerformanceView.as_view(), name='model-performance'),
    
    # 数据集管理
    path('datasets/', views.DatasetListView.as_view(), name='dataset-list'),
    path('datasets/create/', views.DatasetCreateView.as_view(), name='dataset-create'),
    path('datasets/<uuid:dataset_id>/', views.DatasetDetailView.as_view(), name='dataset-detail'),
    path('datasets/<uuid:dataset_id>/update/', views.DatasetUpdateView.as_view(), name='dataset-update'),
    path('datasets/<uuid:dataset_id>/delete/', views.DatasetDeleteView.as_view(), name='dataset-delete'),
    path('datasets/<uuid:dataset_id>/upload/', views.DatasetUploadView.as_view(), name='dataset-upload'),
    path('datasets/<uuid:dataset_id>/download/', views.DatasetDownloadView.as_view(), name='dataset-download'),
    path('datasets/<uuid:dataset_id>/preprocess/', views.DatasetPreprocessView.as_view(), name='dataset-preprocess'),
    path('datasets/<uuid:dataset_id>/split/', views.DatasetSplitView.as_view(), name='dataset-split'),
    path('datasets/<uuid:dataset_id>/augment/', views.DatasetAugmentView.as_view(), name='dataset-augment'),
    path('datasets/<uuid:dataset_id>/analyze/', views.DatasetAnalyzeView.as_view(), name='dataset-analyze'),
    
    # 预测管理
    path('predictions/', views.PredictionListView.as_view(), name='prediction-list'),
    path('predictions/create/', views.PredictionCreateView.as_view(), name='prediction-create'),
    path('predictions/<uuid:prediction_id>/', views.PredictionDetailView.as_view(), name='prediction-detail'),
    path('predictions/<uuid:prediction_id>/update/', views.PredictionUpdateView.as_view(), name='prediction-update'),
    path('predictions/<uuid:prediction_id>/delete/', views.PredictionDeleteView.as_view(), name='prediction-delete'),
    path('predictions/<uuid:prediction_id>/execute/', views.PredictionExecuteView.as_view(), name='prediction-execute'),
    path('predictions/<uuid:prediction_id>/results/', views.PredictionResultsView.as_view(), name='prediction-results'),
    path('predictions/<uuid:prediction_id>/evaluate/', views.PredictionEvaluateView.as_view(), name='prediction-evaluate'),
    path('predictions/<uuid:prediction_id>/export/', views.PredictionExportView.as_view(), name='prediction-export'),
    
    # 训练任务管理
    path('training-jobs/', views.TrainingJobListView.as_view(), name='training-job-list'),
    path('training-jobs/create/', views.TrainingJobCreateView.as_view(), name='training-job-create'),
    path('training-jobs/<uuid:job_id>/', views.TrainingJobDetailView.as_view(), name='training-job-detail'),
    path('training-jobs/<uuid:job_id>/update/', views.TrainingJobUpdateView.as_view(), name='training-job-update'),
    path('training-jobs/<uuid:job_id>/delete/', views.TrainingJobDeleteView.as_view(), name='training-job-delete'),
    path('training-jobs/<uuid:job_id>/start/', views.TrainingJobStartView.as_view(), name='training-job-start'),
    path('training-jobs/<uuid:job_id>/stop/', views.TrainingJobStopView.as_view(), name='training-job-stop'),
    path('training-jobs/<uuid:job_id>/pause/', views.TrainingJobPauseView.as_view(), name='training-job-pause'),
    path('training-jobs/<uuid:job_id>/resume/', views.TrainingJobResumeView.as_view(), name='training-job-resume'),
    path('training-jobs/<uuid:job_id>/status/', views.TrainingJobStatusView.as_view(), name='training-job-status'),
    path('training-jobs/<uuid:job_id>/logs/', views.TrainingJobLogsView.as_view(), name='training-job-logs'),
    path('training-jobs/<uuid:job_id>/metrics/', views.TrainingJobMetricsView.as_view(), name='training-job-metrics'),
    
    # 实验管理
    path('experiments/', views.ExperimentListView.as_view(), name='experiment-list'),
    path('experiments/create/', views.ExperimentCreateView.as_view(), name='experiment-create'),
    path('experiments/<uuid:experiment_id>/', views.ExperimentDetailView.as_view(), name='experiment-detail'),
    path('experiments/<uuid:experiment_id>/update/', views.ExperimentUpdateView.as_view(), name='experiment-update'),
    path('experiments/<uuid:experiment_id>/delete/', views.ExperimentDeleteView.as_view(), name='experiment-delete'),
    path('experiments/<uuid:experiment_id>/start/', views.ExperimentStartView.as_view(), name='experiment-start'),
    path('experiments/<uuid:experiment_id>/stop/', views.ExperimentStopView.as_view(), name='experiment-stop'),
    path('experiments/<uuid:experiment_id>/status/', views.ExperimentStatusView.as_view(), name='experiment-status'),
    path('experiments/<uuid:experiment_id>/results/', views.ExperimentResultsView.as_view(), name='experiment-results'),
    path('experiments/<uuid:experiment_id>/compare/', views.ExperimentCompareView.as_view(), name='experiment-compare'),
    
    # 模型版本管理
    path('model-versions/', views.ModelVersionListView.as_view(), name='model-version-list'),
    path('model-versions/create/', views.ModelVersionCreateView.as_view(), name='model-version-create'),
    path('model-versions/<uuid:version_id>/', views.ModelVersionDetailView.as_view(), name='model-version-detail'),
    path('model-versions/<uuid:version_id>/update/', views.ModelVersionUpdateView.as_view(), name='model-version-update'),
    path('model-versions/<uuid:version_id>/delete/', views.ModelVersionDeleteView.as_view(), name='model-version-delete'),
    path('model-versions/<uuid:version_id>/deploy/', views.ModelVersionDeployView.as_view(), name='model-version-deploy'),
    path('model-versions/<uuid:version_id>/rollback/', views.ModelVersionRollbackView.as_view(), name='model-version-rollback'),
    
    # 模型评估管理
    path('model-evaluations/', views.ModelEvaluationListView.as_view(), name='model-evaluation-list'),
    path('model-evaluations/create/', views.ModelEvaluationCreateView.as_view(), name='model-evaluation-create'),
    path('model-evaluations/<uuid:evaluation_id>/', views.ModelEvaluationDetailView.as_view(), name='model-evaluation-detail'),
    path('model-evaluations/<uuid:evaluation_id>/update/', views.ModelEvaluationUpdateView.as_view(), name='model-evaluation-update'),
    path('model-evaluations/<uuid:evaluation_id>/delete/', views.ModelEvaluationDeleteView.as_view(), name='model-evaluation-delete'),
    path('model-evaluations/<uuid:evaluation_id>/run/', views.ModelEvaluationRunView.as_view(), name='model-evaluation-run'),
    path('model-evaluations/<uuid:evaluation_id>/results/', views.ModelEvaluationResultsView.as_view(), name='model-evaluation-results'),
    
    # 模型部署管理
    path('model-deployments/', views.ModelDeploymentListView.as_view(), name='model-deployment-list'),
    path('model-deployments/create/', views.ModelDeploymentCreateView.as_view(), name='model-deployment-create'),
    path('model-deployments/<uuid:deployment_id>/', views.ModelDeploymentDetailView.as_view(), name='model-deployment-detail'),
    path('model-deployments/<uuid:deployment_id>/update/', views.ModelDeploymentUpdateView.as_view(), name='model-deployment-update'),
    path('model-deployments/<uuid:deployment_id>/delete/', views.ModelDeploymentDeleteView.as_view(), name='model-deployment-delete'),
    path('model-deployments/<uuid:deployment_id>/start/', views.ModelDeploymentStartView.as_view(), name='model-deployment-start'),
    path('model-deployments/<uuid:deployment_id>/stop/', views.ModelDeploymentStopView.as_view(), name='model-deployment-stop'),
    path('model-deployments/<uuid:deployment_id>/status/', views.ModelDeploymentStatusView.as_view(), name='model-deployment-status'),
    path('model-deployments/<uuid:deployment_id>/scale/', views.ModelDeploymentScaleView.as_view(), name='model-deployment-scale'),
    
    # AI指标管理
    path('metrics/', views.AIMetricListView.as_view(), name='metric-list'),
    path('metrics/<uuid:metric_id>/', views.AIMetricDetailView.as_view(), name='metric-detail'),
    path('metrics/collect/', views.AIMetricCollectView.as_view(), name='metric-collect'),
    path('metrics/analyze/', views.AIMetricAnalyzeView.as_view(), name='metric-analyze'),
    path('metrics/export/', views.AIMetricExportView.as_view(), name='metric-export'),
    
    # AI日志管理
    path('logs/', views.AILogListView.as_view(), name='log-list'),
    path('logs/<uuid:log_id>/', views.AILogDetailView.as_view(), name='log-detail'),
    path('logs/export/', views.AILogExportView.as_view(), name='log-export'),
    path('logs/clear/', views.AILogClearView.as_view(), name='log-clear'),
    
    # 统计和分析
    path('statistics/', views.AIStatisticsView.as_view(), name='ai-statistics'),
    path('statistics/models/', views.AIModelStatsView.as_view(), name='model-stats'),
    path('statistics/datasets/', views.DatasetStatsView.as_view(), name='dataset-stats'),
    path('statistics/training-jobs/', views.TrainingJobStatsView.as_view(), name='training-job-stats'),
    path('statistics/predictions/', views.PredictionStatsView.as_view(), name='prediction-stats'),
    path('statistics/experiments/', views.ExperimentStatsView.as_view(), name='experiment-stats'),
    path('statistics/performance/', views.AIPerformanceStatsView.as_view(), name='performance-stats'),
    
    # AI服务
    path('services/train/', views.AITrainServiceView.as_view(), name='ai-train'),
    path('services/predict/', views.AIPredictServiceView.as_view(), name='ai-predict'),
    path('services/evaluate/', views.AIEvaluateServiceView.as_view(), name='ai-evaluate'),
    path('services/optimize/', views.AIOptimizeServiceView.as_view(), name='ai-optimize'),
    
    # AI工具
    path('tools/dashboard/', views.AIDashboardView.as_view(), name='ai-dashboard'),
    path('tools/visualizer/', views.AIVisualizerView.as_view(), name='ai-visualizer'),
    path('tools/analyzer/', views.AIAnalyzerView.as_view(), name='ai-analyzer'),
    path('tools/optimizer/', views.AIOptimizerView.as_view(), name='ai-optimizer'),
    
    # AI API
    path('api/train/', views.AITrainAPIView.as_view(), name='ai-train-api'),
    path('api/predict/', views.AIPredictAPIView.as_view(), name='ai-predict-api'),
    path('api/evaluate/', views.AIEvaluateAPIView.as_view(), name='ai-evaluate-api'),
    path('api/optimize/', views.AIOptimizeAPIView.as_view(), name='ai-optimize-api'),
]