"""
物联网系统URL路由配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器
router = DefaultRouter()
router.register(r'devices', views.IoTDeviceViewSet, basename='iot-device')
router.register(r'sensors', views.SensorViewSet, basename='sensor')
router.register(r'sensor-data', views.SensorDataViewSet, basename='sensor-data')
router.register(r'actuators', views.ActuatorViewSet, basename='actuator')
router.register(r'actuator-commands', views.ActuatorCommandViewSet, basename='actuator-command')
router.register(r'gateways', views.IoTGatewayViewSet, basename='iot-gateway')
router.register(r'device-groups', views.DeviceGroupViewSet, basename='device-group')
router.register(r'device-group-members', views.DeviceGroupMemberViewSet, basename='device-group-member')
router.register(r'alerts', views.IoTAlertViewSet, basename='iot-alert')
router.register(r'metrics', views.IoTMetricViewSet, basename='iot-metric')
router.register(r'logs', views.IoTLogViewSet, basename='iot-log')

app_name = 'iot_system'

urlpatterns = [
    # 路由器URL
    path('', include(router.urls)),
    
    # 物联网设备管理
    path('devices/', views.IoTDeviceListView.as_view(), name='device-list'),
    path('devices/create/', views.IoTDeviceCreateView.as_view(), name='device-create'),
    path('devices/<uuid:device_id>/', views.IoTDeviceDetailView.as_view(), name='device-detail'),
    path('devices/<uuid:device_id>/update/', views.IoTDeviceUpdateView.as_view(), name='device-update'),
    path('devices/<uuid:device_id>/delete/', views.IoTDeviceDeleteView.as_view(), name='device-delete'),
    path('devices/<uuid:device_id>/status/', views.IoTDeviceStatusView.as_view(), name='device-status'),
    path('devices/<uuid:device_id>/control/', views.IoTDeviceControlView.as_view(), name='device-control'),
    path('devices/<uuid:device_id>/configure/', views.IoTDeviceConfigureView.as_view(), name='device-configure'),
    path('devices/<uuid:device_id>/diagnose/', views.IoTDeviceDiagnoseView.as_view(), name='device-diagnose'),
    
    # 传感器管理
    path('sensors/', views.SensorListView.as_view(), name='sensor-list'),
    path('sensors/create/', views.SensorCreateView.as_view(), name='sensor-create'),
    path('sensors/<uuid:sensor_id>/', views.SensorDetailView.as_view(), name='sensor-detail'),
    path('sensors/<uuid:sensor_id>/update/', views.SensorUpdateView.as_view(), name='sensor-update'),
    path('sensors/<uuid:sensor_id>/delete/', views.SensorDeleteView.as_view(), name='sensor-delete'),
    path('sensors/<uuid:sensor_id>/calibrate/', views.SensorCalibrateView.as_view(), name='sensor-calibrate'),
    path('sensors/<uuid:sensor_id>/threshold/', views.SensorThresholdView.as_view(), name='sensor-threshold'),
    path('sensors/<uuid:sensor_id>/data/', views.SensorDataView.as_view(), name='sensor-data'),
    
    # 传感器数据管理
    path('sensor-data/', views.SensorDataListView.as_view(), name='sensor-data-list'),
    path('sensor-data/create/', views.SensorDataCreateView.as_view(), name='sensor-data-create'),
    path('sensor-data/<uuid:data_id>/', views.SensorDataDetailView.as_view(), name='sensor-data-detail'),
    path('sensor-data/<uuid:data_id>/update/', views.SensorDataUpdateView.as_view(), name='sensor-data-update'),
    path('sensor-data/<uuid:data_id>/delete/', views.SensorDataDeleteView.as_view(), name='sensor-data-delete'),
    path('sensor-data/<uuid:data_id>/analyze/', views.SensorDataAnalyzeView.as_view(), name='sensor-data-analyze'),
    path('sensor-data/<uuid:data_id>/export/', views.SensorDataExportView.as_view(), name='sensor-data-export'),
    path('sensor-data/bulk-import/', views.SensorDataBulkImportView.as_view(), name='sensor-data-bulk-import'),
    
    # 执行器管理
    path('actuators/', views.ActuatorListView.as_view(), name='actuator-list'),
    path('actuators/create/', views.ActuatorCreateView.as_view(), name='actuator-create'),
    path('actuators/<uuid:actuator_id>/', views.ActuatorDetailView.as_view(), name='actuator-detail'),
    path('actuators/<uuid:actuator_id>/update/', views.ActuatorUpdateView.as_view(), name='actuator-update'),
    path('actuators/<uuid:actuator_id>/delete/', views.ActuatorDeleteView.as_view(), name='actuator-delete'),
    path('actuators/<uuid:actuator_id>/control/', views.ActuatorControlView.as_view(), name='actuator-control'),
    path('actuators/<uuid:actuator_id>/status/', views.ActuatorStatusView.as_view(), name='actuator-status'),
    path('actuators/<uuid:actuator_id>/calibrate/', views.ActuatorCalibrateView.as_view(), name='actuator-calibrate'),
    
    # 执行器命令管理
    path('actuator-commands/', views.ActuatorCommandListView.as_view(), name='actuator-command-list'),
    path('actuator-commands/create/', views.ActuatorCommandCreateView.as_view(), name='actuator-command-create'),
    path('actuator-commands/<uuid:command_id>/', views.ActuatorCommandDetailView.as_view(), name='actuator-command-detail'),
    path('actuator-commands/<uuid:command_id>/update/', views.ActuatorCommandUpdateView.as_view(), name='actuator-command-update'),
    path('actuator-commands/<uuid:command_id>/delete/', views.ActuatorCommandDeleteView.as_view(), name='actuator-command-delete'),
    path('actuator-commands/<uuid:command_id>/execute/', views.ActuatorCommandExecuteView.as_view(), name='actuator-command-execute'),
    path('actuator-commands/<uuid:command_id>/cancel/', views.ActuatorCommandCancelView.as_view(), name='actuator-command-cancel'),
    path('actuator-commands/<uuid:command_id>/status/', views.ActuatorCommandStatusView.as_view(), name='actuator-command-status'),
    
    # 物联网网关管理
    path('gateways/', views.IoTGatewayListView.as_view(), name='gateway-list'),
    path('gateways/create/', views.IoTGatewayCreateView.as_view(), name='gateway-create'),
    path('gateways/<uuid:gateway_id>/', views.IoTGatewayDetailView.as_view(), name='gateway-detail'),
    path('gateways/<uuid:gateway_id>/update/', views.IoTGatewayUpdateView.as_view(), name='gateway-update'),
    path('gateways/<uuid:gateway_id>/delete/', views.IoTGatewayDeleteView.as_view(), name='gateway-delete'),
    path('gateways/<uuid:gateway_id>/status/', views.IoTGatewayStatusView.as_view(), name='gateway-status'),
    path('gateways/<uuid:gateway_id>/connect/', views.IoTGatewayConnectView.as_view(), name='gateway-connect'),
    path('gateways/<uuid:gateway_id>/disconnect/', views.IoTGatewayDisconnectView.as_view(), name='gateway-disconnect'),
    
    # 设备组管理
    path('device-groups/', views.DeviceGroupListView.as_view(), name='device-group-list'),
    path('device-groups/create/', views.DeviceGroupCreateView.as_view(), name='device-group-create'),
    path('device-groups/<uuid:group_id>/', views.DeviceGroupDetailView.as_view(), name='device-group-detail'),
    path('device-groups/<uuid:group_id>/update/', views.DeviceGroupUpdateView.as_view(), name='device-group-update'),
    path('device-groups/<uuid:group_id>/delete/', views.DeviceGroupDeleteView.as_view(), name='device-group-delete'),
    path('device-groups/<uuid:group_id>/devices/', views.DeviceGroupDevicesView.as_view(), name='device-group-devices'),
    path('device-groups/<uuid:group_id>/add-device/', views.DeviceGroupAddDeviceView.as_view(), name='device-group-add-device'),
    path('device-groups/<uuid:group_id>/remove-device/', views.DeviceGroupRemoveDeviceView.as_view(), name='device-group-remove-device'),
    
    # 设备组成员管理
    path('device-group-members/', views.DeviceGroupMemberListView.as_view(), name='device-group-member-list'),
    path('device-group-members/create/', views.DeviceGroupMemberCreateView.as_view(), name='device-group-member-create'),
    path('device-group-members/<uuid:member_id>/', views.DeviceGroupMemberDetailView.as_view(), name='device-group-member-detail'),
    path('device-group-members/<uuid:member_id>/update/', views.DeviceGroupMemberUpdateView.as_view(), name='device-group-member-update'),
    path('device-group-members/<uuid:member_id>/delete/', views.DeviceGroupMemberDeleteView.as_view(), name='device-group-member-delete'),
    
    # 物联网告警管理
    path('alerts/', views.IoTAlertListView.as_view(), name='alert-list'),
    path('alerts/<uuid:alert_id>/', views.IoTAlertDetailView.as_view(), name='alert-detail'),
    path('alerts/<uuid:alert_id>/update/', views.IoTAlertUpdateView.as_view(), name='alert-update'),
    path('alerts/<uuid:alert_id>/delete/', views.IoTAlertDeleteView.as_view(), name='alert-delete'),
    path('alerts/<uuid:alert_id>/acknowledge/', views.IoTAlertAcknowledgeView.as_view(), name='alert-acknowledge'),
    path('alerts/<uuid:alert_id>/resolve/', views.IoTAlertResolveView.as_view(), name='alert-resolve'),
    path('alerts/<uuid:alert_id>/suppress/', views.IoTAlertSuppressView.as_view(), name='alert-suppress'),
    
    # 物联网指标管理
    path('metrics/', views.IoTMetricListView.as_view(), name='metric-list'),
    path('metrics/<uuid:metric_id>/', views.IoTMetricDetailView.as_view(), name='metric-detail'),
    path('metrics/collect/', views.IoTMetricCollectView.as_view(), name='metric-collect'),
    path('metrics/analyze/', views.IoTMetricAnalyzeView.as_view(), name='metric-analyze'),
    path('metrics/export/', views.IoTMetricExportView.as_view(), name='metric-export'),
    
    # 物联网日志管理
    path('logs/', views.IoTLogListView.as_view(), name='log-list'),
    path('logs/<uuid:log_id>/', views.IoTLogDetailView.as_view(), name='log-detail'),
    path('logs/export/', views.IoTLogExportView.as_view(), name='log-export'),
    path('logs/clear/', views.IoTLogClearView.as_view(), name='log-clear'),
    
    # 统计和分析
    path('statistics/', views.IoTStatisticsView.as_view(), name='iot-statistics'),
    path('statistics/devices/', views.IoTDeviceStatsView.as_view(), name='device-stats'),
    path('statistics/sensors/', views.SensorStatsView.as_view(), name='sensor-stats'),
    path('statistics/actuators/', views.ActuatorStatsView.as_view(), name='actuator-stats'),
    path('statistics/alerts/', views.IoTAlertStatsView.as_view(), name='alert-stats'),
    path('statistics/performance/', views.IoTPerformanceStatsView.as_view(), name='performance-stats'),
    
    # 物联网服务
    path('services/control/', views.IoTControlServiceView.as_view(), name='iot-control'),
    path('services/monitor/', views.IoTMonitorServiceView.as_view(), name='iot-monitor'),
    path('services/analyze/', views.IoTAnalyzeServiceView.as_view(), name='iot-analyze'),
    path('services/optimize/', views.IoTOptimizeServiceView.as_view(), name='iot-optimize'),
    
    # 物联网工具
    path('tools/dashboard/', views.IoTDashboardView.as_view(), name='iot-dashboard'),
    path('tools/visualizer/', views.IoTVisualizerView.as_view(), name='iot-visualizer'),
    path('tools/analyzer/', views.IoTAnalyzerView.as_view(), name='iot-analyzer'),
    path('tools/optimizer/', views.IoTOptimizerView.as_view(), name='iot-optimizer'),
    
    # 物联网API
    path('api/control/', views.IoTControlAPIView.as_view(), name='iot-control-api'),
    path('api/monitor/', views.IoTMonitorAPIView.as_view(), name='iot-monitor-api'),
    path('api/analyze/', views.IoTAnalyzeAPIView.as_view(), name='iot-analyze-api'),
    path('api/optimize/', views.IoTOptimizeAPIView.as_view(), name='iot-optimize-api'),
]