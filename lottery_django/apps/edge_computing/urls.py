"""
边缘计算URL路由配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'nodes', views.EdgeNodeViewSet, basename='edge-node')
router.register(r'applications', views.EdgeApplicationViewSet, basename='edge-application')
router.register(r'tasks', views.EdgeTaskViewSet, basename='edge-task')
router.register(r'models', views.EdgeModelViewSet, basename='edge-model')
router.register(r'data', views.EdgeDataViewSet, basename='edge-data')
router.register(r'networks', views.EdgeNetworkViewSet, basename='edge-network')
router.register(r'connections', views.EdgeConnectionViewSet, basename='edge-connection')
router.register(r'metrics', views.EdgeMetricViewSet, basename='edge-metric')
router.register(r'logs', views.EdgeLogViewSet, basename='edge-log')

app_name = 'edge_computing'

urlpatterns = [
    # 路由器URL
    path('', include(router.urls)),
    
    # 边缘节点管理
    path('nodes/', views.EdgeNodeListView.as_view(), name='node-list'),
    path('nodes/create/', views.EdgeNodeCreateView.as_view(), name='node-create'),
    path('nodes/<uuid:node_id>/', views.EdgeNodeDetailView.as_view(), name='node-detail'),
    path('nodes/<uuid:node_id>/update/', views.EdgeNodeUpdateView.as_view(), name='node-update'),
    path('nodes/<uuid:node_id>/delete/', views.EdgeNodeDeleteView.as_view(), name='node-delete'),
    path('nodes/<uuid:node_id>/status/', views.EdgeNodeStatusView.as_view(), name='node-status'),
    path('nodes/<uuid:node_id>/connect/', views.EdgeNodeConnectView.as_view(), name='node-connect'),
    path('nodes/<uuid:node_id>/disconnect/', views.EdgeNodeDisconnectView.as_view(), name='node-disconnect'),
    path('nodes/<uuid:node_id>/configure/', views.EdgeNodeConfigureView.as_view(), name='node-configure'),
    path('nodes/<uuid:node_id>/diagnose/', views.EdgeNodeDiagnoseView.as_view(), name='node-diagnose'),
    
    # 边缘应用管理
    path('applications/', views.EdgeApplicationListView.as_view(), name='application-list'),
    path('applications/create/', views.EdgeApplicationCreateView.as_view(), name='application-create'),
    path('applications/<uuid:application_id>/', views.EdgeApplicationDetailView.as_view(), name='application-detail'),
    path('applications/<uuid:application_id>/update/', views.EdgeApplicationUpdateView.as_view(), name='application-update'),
    path('applications/<uuid:application_id>/delete/', views.EdgeApplicationDeleteView.as_view(), name='application-delete'),
    path('applications/<uuid:application_id>/deploy/', views.EdgeApplicationDeployView.as_view(), name='application-deploy'),
    path('applications/<uuid:application_id>/start/', views.EdgeApplicationStartView.as_view(), name='application-start'),
    path('applications/<uuid:application_id>/stop/', views.EdgeApplicationStopView.as_view(), name='application-stop'),
    path('applications/<uuid:application_id>/restart/', views.EdgeApplicationRestartView.as_view(), name='application-restart'),
    path('applications/<uuid:application_id>/status/', views.EdgeApplicationStatusView.as_view(), name='application-status'),
    path('applications/<uuid:application_id>/logs/', views.EdgeApplicationLogsView.as_view(), name='application-logs'),
    
    # 边缘任务管理
    path('tasks/', views.EdgeTaskListView.as_view(), name='task-list'),
    path('tasks/create/', views.EdgeTaskCreateView.as_view(), name='task-create'),
    path('tasks/<uuid:task_id>/', views.EdgeTaskDetailView.as_view(), name='task-detail'),
    path('tasks/<uuid:task_id>/update/', views.EdgeTaskUpdateView.as_view(), name='task-update'),
    path('tasks/<uuid:task_id>/delete/', views.EdgeTaskDeleteView.as_view(), name='task-delete'),
    path('tasks/<uuid:task_id>/start/', views.EdgeTaskStartView.as_view(), name='task-start'),
    path('tasks/<uuid:task_id>/stop/', views.EdgeTaskStopView.as_view(), name='task-stop'),
    path('tasks/<uuid:task_id>/pause/', views.EdgeTaskPauseView.as_view(), name='task-pause'),
    path('tasks/<uuid:task_id>/resume/', views.EdgeTaskResumeView.as_view(), name='task-resume'),
    path('tasks/<uuid:task_id>/status/', views.EdgeTaskStatusView.as_view(), name='task-status'),
    path('tasks/<uuid:task_id>/results/', views.EdgeTaskResultsView.as_view(), name='task-results'),
    path('tasks/<uuid:task_id>/logs/', views.EdgeTaskLogsView.as_view(), name='task-logs'),
    
    # 边缘模型管理
    path('models/', views.EdgeModelListView.as_view(), name='model-list'),
    path('models/create/', views.EdgeModelCreateView.as_view(), name='model-create'),
    path('models/<uuid:model_id>/', views.EdgeModelDetailView.as_view(), name='model-detail'),
    path('models/<uuid:model_id>/update/', views.EdgeModelUpdateView.as_view(), name='model-update'),
    path('models/<uuid:model_id>/delete/', views.EdgeModelDeleteView.as_view(), name='model-delete'),
    path('models/<uuid:model_id>/deploy/', views.EdgeModelDeployView.as_view(), name='model-deploy'),
    path('models/<uuid:model_id>/undeploy/', views.EdgeModelUndeployView.as_view(), name='model-undeploy'),
    path('models/<uuid:model_id>/inference/', views.EdgeModelInferenceView.as_view(), name='model-inference'),
    path('models/<uuid:model_id>/status/', views.EdgeModelStatusView.as_view(), name='model-status'),
    path('models/<uuid:model_id>/performance/', views.EdgeModelPerformanceView.as_view(), name='model-performance'),
    
    # 边缘数据管理
    path('data/', views.EdgeDataListView.as_view(), name='data-list'),
    path('data/create/', views.EdgeDataCreateView.as_view(), name='data-create'),
    path('data/<uuid:data_id>/', views.EdgeDataDetailView.as_view(), name='data-detail'),
    path('data/<uuid:data_id>/update/', views.EdgeDataUpdateView.as_view(), name='data-update'),
    path('data/<uuid:data_id>/delete/', views.EdgeDataDeleteView.as_view(), name='data-delete'),
    path('data/<uuid:data_id>/process/', views.EdgeDataProcessView.as_view(), name='data-process'),
    path('data/<uuid:data_id>/analyze/', views.EdgeDataAnalyzeView.as_view(), name='data-analyze'),
    path('data/<uuid:data_id>/export/', views.EdgeDataExportView.as_view(), name='data-export'),
    path('data/<uuid:data_id>/sync/', views.EdgeDataSyncView.as_view(), name='data-sync'),
    
    # 边缘网络管理
    path('networks/', views.EdgeNetworkListView.as_view(), name='network-list'),
    path('networks/create/', views.EdgeNetworkCreateView.as_view(), name='network-create'),
    path('networks/<uuid:network_id>/', views.EdgeNetworkDetailView.as_view(), name='network-detail'),
    path('networks/<uuid:network_id>/update/', views.EdgeNetworkUpdateView.as_view(), name='network-update'),
    path('networks/<uuid:network_id>/delete/', views.EdgeNetworkDeleteView.as_view(), name='network-delete'),
    path('networks/<uuid:network_id>/status/', views.EdgeNetworkStatusView.as_view(), name='network-status'),
    path('networks/<uuid:network_id>/topology/', views.EdgeNetworkTopologyView.as_view(), name='network-topology'),
    path('networks/<uuid:network_id>/optimize/', views.EdgeNetworkOptimizeView.as_view(), name='network-optimize'),
    
    # 边缘连接管理
    path('connections/', views.EdgeConnectionListView.as_view(), name='connection-list'),
    path('connections/create/', views.EdgeConnectionCreateView.as_view(), name='connection-create'),
    path('connections/<uuid:connection_id>/', views.EdgeConnectionDetailView.as_view(), name='connection-detail'),
    path('connections/<uuid:connection_id>/update/', views.EdgeConnectionUpdateView.as_view(), name='connection-update'),
    path('connections/<uuid:connection_id>/delete/', views.EdgeConnectionDeleteView.as_view(), name='connection-delete'),
    path('connections/<uuid:connection_id>/status/', views.EdgeConnectionStatusView.as_view(), name='connection-status'),
    path('connections/<uuid:connection_id>/test/', views.EdgeConnectionTestView.as_view(), name='connection-test'),
    path('connections/<uuid:connection_id>/optimize/', views.EdgeConnectionOptimizeView.as_view(), name='connection-optimize'),
    
    # 边缘指标管理
    path('metrics/', views.EdgeMetricListView.as_view(), name='metric-list'),
    path('metrics/<uuid:metric_id>/', views.EdgeMetricDetailView.as_view(), name='metric-detail'),
    path('metrics/collect/', views.EdgeMetricCollectView.as_view(), name='metric-collect'),
    path('metrics/analyze/', views.EdgeMetricAnalyzeView.as_view(), name='metric-analyze'),
    path('metrics/export/', views.EdgeMetricExportView.as_view(), name='metric-export'),
    
    # 边缘日志管理
    path('logs/', views.EdgeLogListView.as_view(), name='log-list'),
    path('logs/<uuid:log_id>/', views.EdgeLogDetailView.as_view(), name='log-detail'),
    path('logs/export/', views.EdgeLogExportView.as_view(), name='log-export'),
    path('logs/clear/', views.EdgeLogClearView.as_view(), name='log-clear'),
    
    # 统计和分析
    path('statistics/', views.EdgeStatisticsView.as_view(), name='edge-statistics'),
    path('statistics/nodes/', views.EdgeNodeStatsView.as_view(), name='node-stats'),
    path('statistics/applications/', views.EdgeApplicationStatsView.as_view(), name='application-stats'),
    path('statistics/tasks/', views.EdgeTaskStatsView.as_view(), name='task-stats'),
    path('statistics/models/', views.EdgeModelStatsView.as_view(), name='model-stats'),
    path('statistics/performance/', views.EdgePerformanceStatsView.as_view(), name='performance-stats'),
    
    # 边缘计算服务
    path('services/compute/', views.EdgeComputeServiceView.as_view(), name='edge-compute'),
    path('services/process/', views.EdgeProcessServiceView.as_view(), name='edge-process'),
    path('services/analyze/', views.EdgeAnalyzeServiceView.as_view(), name='edge-analyze'),
    path('services/optimize/', views.EdgeOptimizeServiceView.as_view(), name='edge-optimize'),
    
    # 边缘计算工具
    path('tools/dashboard/', views.EdgeDashboardView.as_view(), name='edge-dashboard'),
    path('tools/monitor/', views.EdgeMonitorView.as_view(), name='edge-monitor'),
    path('tools/analyzer/', views.EdgeAnalyzerView.as_view(), name='edge-analyzer'),
    path('tools/optimizer/', views.EdgeOptimizerView.as_view(), name='edge-optimizer'),
    
    # 边缘计算API
    path('api/compute/', views.EdgeComputeAPIView.as_view(), name='edge-compute-api'),
    path('api/process/', views.EdgeProcessAPIView.as_view(), name='edge-process-api'),
    path('api/analyze/', views.EdgeAnalyzeAPIView.as_view(), name='edge-analyze-api'),
    path('api/optimize/', views.EdgeOptimizeAPIView.as_view(), name='edge-optimize-api'),
]