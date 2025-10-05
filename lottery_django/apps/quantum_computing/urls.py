"""
量子计算URL路由配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'processors', views.QuantumProcessorViewSet, basename='quantum-processor')
router.register(r'algorithms', views.QuantumAlgorithmViewSet, basename='quantum-algorithm')
router.register(r'circuits', views.QuantumCircuitViewSet, basename='quantum-circuit')
router.register(r'jobs', views.QuantumJobViewSet, basename='quantum-job')
router.register(r'gates', views.QuantumGateViewSet, basename='quantum-gate')
router.register(r'states', views.QuantumStateViewSet, basename='quantum-state')
router.register(r'errors', views.QuantumErrorViewSet, basename='quantum-error')
router.register(r'metrics', views.QuantumMetricViewSet, basename='quantum-metric')
router.register(r'logs', views.QuantumLogViewSet, basename='quantum-log')

app_name = 'quantum_computing'

urlpatterns = [
    # 路由器URL
    path('', include(router.urls)),
    
    # 量子处理器管理
    path('processors/', views.QuantumProcessorListView.as_view(), name='processor-list'),
    path('processors/create/', views.QuantumProcessorCreateView.as_view(), name='processor-create'),
    path('processors/<uuid:processor_id>/', views.QuantumProcessorDetailView.as_view(), name='processor-detail'),
    path('processors/<uuid:processor_id>/update/', views.QuantumProcessorUpdateView.as_view(), name='processor-update'),
    path('processors/<uuid:processor_id>/delete/', views.QuantumProcessorDeleteView.as_view(), name='processor-delete'),
    path('processors/<uuid:processor_id>/status/', views.QuantumProcessorStatusView.as_view(), name='processor-status'),
    path('processors/<uuid:processor_id>/capabilities/', views.QuantumProcessorCapabilitiesView.as_view(), name='processor-capabilities'),
    
    # 量子算法管理
    path('algorithms/', views.QuantumAlgorithmListView.as_view(), name='algorithm-list'),
    path('algorithms/create/', views.QuantumAlgorithmCreateView.as_view(), name='algorithm-create'),
    path('algorithms/<uuid:algorithm_id>/', views.QuantumAlgorithmDetailView.as_view(), name='algorithm-detail'),
    path('algorithms/<uuid:algorithm_id>/update/', views.QuantumAlgorithmUpdateView.as_view(), name='algorithm-update'),
    path('algorithms/<uuid:algorithm_id>/delete/', views.QuantumAlgorithmDeleteView.as_view(), name='algorithm-delete'),
    path('algorithms/<uuid:algorithm_id>/execute/', views.QuantumAlgorithmExecuteView.as_view(), name='algorithm-execute'),
    path('algorithms/<uuid:algorithm_id>/optimize/', views.QuantumAlgorithmOptimizeView.as_view(), name='algorithm-optimize'),
    
    # 量子电路管理
    path('circuits/', views.QuantumCircuitListView.as_view(), name='circuit-list'),
    path('circuits/create/', views.QuantumCircuitCreateView.as_view(), name='circuit-create'),
    path('circuits/<uuid:circuit_id>/', views.QuantumCircuitDetailView.as_view(), name='circuit-detail'),
    path('circuits/<uuid:circuit_id>/update/', views.QuantumCircuitUpdateView.as_view(), name='circuit-update'),
    path('circuits/<uuid:circuit_id>/delete/', views.QuantumCircuitDeleteView.as_view(), name='circuit-delete'),
    path('circuits/<uuid:circuit_id>/simulate/', views.QuantumCircuitSimulateView.as_view(), name='circuit-simulate'),
    path('circuits/<uuid:circuit_id>/optimize/', views.QuantumCircuitOptimizeView.as_view(), name='circuit-optimize'),
    path('circuits/<uuid:circuit_id>/gates/', views.QuantumCircuitGatesView.as_view(), name='circuit-gates'),
    
    # 量子任务管理
    path('jobs/', views.QuantumJobListView.as_view(), name='job-list'),
    path('jobs/create/', views.QuantumJobCreateView.as_view(), name='job-create'),
    path('jobs/<uuid:job_id>/', views.QuantumJobDetailView.as_view(), name='job-detail'),
    path('jobs/<uuid:job_id>/update/', views.QuantumJobUpdateView.as_view(), name='job-update'),
    path('jobs/<uuid:job_id>/delete/', views.QuantumJobDeleteView.as_view(), name='job-delete'),
    path('jobs/<uuid:job_id>/start/', views.QuantumJobStartView.as_view(), name='job-start'),
    path('jobs/<uuid:job_id>/stop/', views.QuantumJobStopView.as_view(), name='job-stop'),
    path('jobs/<uuid:job_id>/status/', views.QuantumJobStatusView.as_view(), name='job-status'),
    path('jobs/<uuid:job_id>/results/', views.QuantumJobResultsView.as_view(), name='job-results'),
    
    # 量子门管理
    path('gates/', views.QuantumGateListView.as_view(), name='gate-list'),
    path('gates/create/', views.QuantumGateCreateView.as_view(), name='gate-create'),
    path('gates/<uuid:gate_id>/', views.QuantumGateDetailView.as_view(), name='gate-detail'),
    path('gates/<uuid:gate_id>/update/', views.QuantumGateUpdateView.as_view(), name='gate-update'),
    path('gates/<uuid:gate_id>/delete/', views.QuantumGateDeleteView.as_view(), name='gate-delete'),
    path('gates/<uuid:gate_id>/apply/', views.QuantumGateApplyView.as_view(), name='gate-apply'),
    
    # 量子状态管理
    path('states/', views.QuantumStateListView.as_view(), name='state-list'),
    path('states/<uuid:state_id>/', views.QuantumStateDetailView.as_view(), name='state-detail'),
    path('states/<uuid:state_id>/measure/', views.QuantumStateMeasureView.as_view(), name='state-measure'),
    path('states/<uuid:state_id>/entangle/', views.QuantumStateEntangleView.as_view(), name='state-entangle'),
    
    # 量子错误管理
    path('errors/', views.QuantumErrorListView.as_view(), name='error-list'),
    path('errors/<uuid:error_id>/', views.QuantumErrorDetailView.as_view(), name='error-detail'),
    path('errors/<uuid:error_id>/resolve/', views.QuantumErrorResolveView.as_view(), name='error-resolve'),
    path('errors/<uuid:error_id>/mitigate/', views.QuantumErrorMitigateView.as_view(), name='error-mitigate'),
    
    # 量子指标管理
    path('metrics/', views.QuantumMetricListView.as_view(), name='metric-list'),
    path('metrics/<uuid:metric_id>/', views.QuantumMetricDetailView.as_view(), name='metric-detail'),
    path('metrics/collect/', views.QuantumMetricCollectView.as_view(), name='metric-collect'),
    path('metrics/analyze/', views.QuantumMetricAnalyzeView.as_view(), name='metric-analyze'),
    
    # 量子日志管理
    path('logs/', views.QuantumLogListView.as_view(), name='log-list'),
    path('logs/<uuid:log_id>/', views.QuantumLogDetailView.as_view(), name='log-detail'),
    path('logs/export/', views.QuantumLogExportView.as_view(), name='log-export'),
    path('logs/clear/', views.QuantumLogClearView.as_view(), name='log-clear'),
    
    # 统计和分析
    path('statistics/', views.QuantumStatisticsView.as_view(), name='quantum-statistics'),
    path('statistics/processors/', views.QuantumProcessorStatsView.as_view(), name='processor-stats'),
    path('statistics/algorithms/', views.QuantumAlgorithmStatsView.as_view(), name='algorithm-stats'),
    path('statistics/jobs/', views.QuantumJobStatsView.as_view(), name='job-stats'),
    path('statistics/performance/', views.QuantumPerformanceStatsView.as_view(), name='performance-stats'),
    
    # 量子计算服务
    path('services/execute/', views.QuantumExecuteServiceView.as_view(), name='quantum-execute'),
    path('services/simulate/', views.QuantumSimulateServiceView.as_view(), name='quantum-simulate'),
    path('services/optimize/', views.QuantumOptimizeServiceView.as_view(), name='quantum-optimize'),
    path('services/analyze/', views.QuantumAnalyzeServiceView.as_view(), name='quantum-analyze'),
    
    # 量子计算工具
    path('tools/visualizer/', views.QuantumVisualizerView.as_view(), name='quantum-visualizer'),
    path('tools/optimizer/', views.QuantumOptimizerView.as_view(), name='quantum-optimizer'),
    path('tools/analyzer/', views.QuantumAnalyzerView.as_view(), name='quantum-analyzer'),
    path('tools/validator/', views.QuantumValidatorView.as_view(), name='quantum-validator'),
    
    # 量子计算API
    path('api/execute/', views.QuantumExecuteAPIView.as_view(), name='quantum-execute-api'),
    path('api/simulate/', views.QuantumSimulateAPIView.as_view(), name='quantum-simulate-api'),
    path('api/optimize/', views.QuantumOptimizeAPIView.as_view(), name='quantum-optimize-api'),
    path('api/analyze/', views.QuantumAnalyzeAPIView.as_view(), name='quantum-analyze-api'),
]