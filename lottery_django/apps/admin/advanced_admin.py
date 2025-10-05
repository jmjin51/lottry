"""
高级功能统一管理仪表板
"""
from django.contrib import admin
from django.shortcuts import render
from django.urls import path, reverse
from django.utils.html import format_html
from django.db.models import Count, Avg, Sum
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q


class AdvancedAdminSite(admin.AdminSite):
    """高级功能统一管理站点"""
    site_header = "高级功能统一管理系统"
    site_title = "高级功能管理"
    index_title = "高级功能管理首页"
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('advanced-dashboard/', self.advanced_dashboard, name='advanced-dashboard'),
            path('quantum-dashboard/', self.quantum_dashboard, name='quantum-dashboard'),
            path('blockchain-dashboard/', self.blockchain_dashboard, name='blockchain-dashboard'),
            path('iot-dashboard/', self.iot_dashboard, name='iot-dashboard'),
            path('edge-dashboard/', self.edge_dashboard, name='edge-dashboard'),
            path('ai-dashboard/', self.ai_dashboard, name='ai-dashboard'),
            path('system-overview/', self.system_overview, name='system-overview'),
            path('performance-monitoring/', self.performance_monitoring, name='performance-monitoring'),
            path('security-monitoring/', self.security_monitoring, name='security-monitoring'),
        ]
        return custom_urls + urls
    
    def advanced_dashboard(self, request):
        """高级功能统一仪表板"""
        # 导入所有模型
        try:
            from apps.quantum_computing.models import QuantumProcessor, QuantumJob
            from apps.blockchain_integration.models import BlockchainNetwork, DigitalWallet, BlockchainTransaction
            from apps.iot_system.models import IoTDevice, Sensor, IoTAlert
            from apps.edge_computing.models import EdgeNode, EdgeApplication, EdgeTask
            from apps.ai_system.models import AIModel, TrainingJob, Prediction
            
            # 统计信息
            stats = {
                # 量子计算
                'quantum_processors': QuantumProcessor.objects.count(),
                'quantum_jobs': QuantumJob.objects.count(),
                'active_quantum_jobs': QuantumJob.objects.filter(status='running').count(),
                
                # 区块链
                'blockchain_networks': BlockchainNetwork.objects.count(),
                'digital_wallets': DigitalWallet.objects.count(),
                'blockchain_transactions': BlockchainTransaction.objects.count(),
                
                # 物联网
                'iot_devices': IoTDevice.objects.count(),
                'sensors': Sensor.objects.count(),
                'active_alerts': IoTAlert.objects.filter(status='active').count(),
                
                # 边缘计算
                'edge_nodes': EdgeNode.objects.count(),
                'edge_applications': EdgeApplication.objects.count(),
                'edge_tasks': EdgeTask.objects.count(),
                
                # AI系统
                'ai_models': AIModel.objects.count(),
                'training_jobs': TrainingJob.objects.count(),
                'predictions': Prediction.objects.count(),
            }
            
            # 最近活动
            recent_activities = []
            
            # 量子计算活动
            recent_quantum_jobs = QuantumJob.objects.select_related('created_by').order_by('-created_at')[:5]
            for job in recent_quantum_jobs:
                recent_activities.append({
                    'type': 'quantum',
                    'title': f'量子任务: {job.name}',
                    'user': job.created_by.username,
                    'time': job.created_at,
                    'status': job.status
                })
            
            # 区块链活动
            recent_transactions = BlockchainTransaction.objects.select_related('from_wallet').order_by('-created_at')[:5]
            for tx in recent_transactions:
                recent_activities.append({
                    'type': 'blockchain',
                    'title': f'区块链交易: {tx.transaction_hash[:10]}...',
                    'user': tx.from_wallet.user.username if tx.from_wallet else 'Unknown',
                    'time': tx.created_at,
                    'status': tx.status
                })
            
            # 物联网活动
            recent_alerts = IoTAlert.objects.select_related('device').order_by('-created_at')[:5]
            for alert in recent_alerts:
                recent_activities.append({
                    'type': 'iot',
                    'title': f'物联网告警: {alert.message[:50]}...',
                    'user': alert.device.owner.username if alert.device else 'Unknown',
                    'time': alert.created_at,
                    'status': alert.status
                })
            
            # 边缘计算活动
            recent_edge_tasks = EdgeTask.objects.select_related('created_by').order_by('-created_at')[:5]
            for task in recent_edge_tasks:
                recent_activities.append({
                    'type': 'edge',
                    'title': f'边缘任务: {task.name}',
                    'user': task.created_by.username,
                    'time': task.created_at,
                    'status': task.status
                })
            
            # AI活动
            recent_predictions = Prediction.objects.select_related('created_by').order_by('-created_at')[:5]
            for prediction in recent_predictions:
                recent_activities.append({
                    'type': 'ai',
                    'title': f'AI预测: {prediction.model.name}',
                    'user': prediction.created_by.username,
                    'time': prediction.created_at,
                    'status': 'completed'
                })
            
            # 按时间排序
            recent_activities.sort(key=lambda x: x['time'], reverse=True)
            recent_activities = recent_activities[:20]
            
            # 系统健康状态
            system_health = {
                'quantum_health': self._get_quantum_health(),
                'blockchain_health': self._get_blockchain_health(),
                'iot_health': self._get_iot_health(),
                'edge_health': self._get_edge_health(),
                'ai_health': self._get_ai_health(),
            }
            
            context = {
                'stats': stats,
                'recent_activities': recent_activities,
                'system_health': system_health,
            }
            
        except ImportError as e:
            context = {
                'error': f'导入模块失败: {e}',
                'stats': {},
                'recent_activities': [],
                'system_health': {},
            }
        
        return render(request, 'admin/advanced_dashboard.html', context)
    
    def quantum_dashboard(self, request):
        """量子计算仪表板"""
        try:
            from apps.quantum_computing.models import QuantumProcessor, QuantumJob, QuantumError
            
            stats = {
                'total_processors': QuantumProcessor.objects.count(),
                'total_jobs': QuantumJob.objects.count(),
                'active_jobs': QuantumJob.objects.filter(status='running').count(),
                'completed_jobs': QuantumJob.objects.filter(status='completed').count(),
                'failed_jobs': QuantumJob.objects.filter(status='failed').count(),
                'recent_errors': QuantumError.objects.filter(created_at__gte=timezone.now() - timedelta(hours=24)).count(),
            }
            
            context = {'stats': stats}
            return render(request, 'admin/quantum_dashboard.html', context)
        except ImportError:
            return render(request, 'admin/error.html', {'error': '量子计算模块未安装'})
    
    def blockchain_dashboard(self, request):
        """区块链仪表板"""
        try:
            from apps.blockchain_integration.models import BlockchainNetwork, DigitalWallet, BlockchainTransaction
            
            stats = {
                'total_networks': BlockchainNetwork.objects.count(),
                'total_wallets': DigitalWallet.objects.count(),
                'total_transactions': BlockchainTransaction.objects.count(),
                'pending_transactions': BlockchainTransaction.objects.filter(status='pending').count(),
                'completed_transactions': BlockchainTransaction.objects.filter(status='completed').count(),
            }
            
            context = {'stats': stats}
            return render(request, 'admin/blockchain_dashboard.html', context)
        except ImportError:
            return render(request, 'admin/error.html', {'error': '区块链模块未安装'})
    
    def iot_dashboard(self, request):
        """物联网仪表板"""
        try:
            from apps.iot_system.models import IoTDevice, Sensor, IoTAlert
            
            stats = {
                'total_devices': IoTDevice.objects.count(),
                'total_sensors': Sensor.objects.count(),
                'online_devices': IoTDevice.objects.filter(status='online').count(),
                'active_alerts': IoTAlert.objects.filter(status='active').count(),
                'resolved_alerts': IoTAlert.objects.filter(status='resolved').count(),
            }
            
            context = {'stats': stats}
            return render(request, 'admin/iot_dashboard.html', context)
        except ImportError:
            return render(request, 'admin/error.html', {'error': '物联网模块未安装'})
    
    def edge_dashboard(self, request):
        """边缘计算仪表板"""
        try:
            from apps.edge_computing.models import EdgeNode, EdgeApplication, EdgeTask
            
            stats = {
                'total_nodes': EdgeNode.objects.count(),
                'total_applications': EdgeApplication.objects.count(),
                'total_tasks': EdgeTask.objects.count(),
                'active_nodes': EdgeNode.objects.filter(status='online').count(),
                'running_applications': EdgeApplication.objects.filter(status='running').count(),
                'running_tasks': EdgeTask.objects.filter(status='running').count(),
            }
            
            context = {'stats': stats}
            return render(request, 'admin/edge_dashboard.html', context)
        except ImportError:
            return render(request, 'admin/error.html', {'error': '边缘计算模块未安装'})
    
    def ai_dashboard(self, request):
        """AI仪表板"""
        try:
            from apps.ai_system.models import AIModel, TrainingJob, Prediction
            
            stats = {
                'total_models': AIModel.objects.count(),
                'total_training_jobs': TrainingJob.objects.count(),
                'total_predictions': Prediction.objects.count(),
                'active_models': AIModel.objects.filter(is_active=True).count(),
                'running_training_jobs': TrainingJob.objects.filter(status='running').count(),
                'completed_training_jobs': TrainingJob.objects.filter(status='completed').count(),
            }
            
            context = {'stats': stats}
            return render(request, 'admin/ai_dashboard.html', context)
        except ImportError:
            return render(request, 'admin/error.html', {'error': 'AI模块未安装'})
    
    def system_overview(self, request):
        """系统概览"""
        try:
            # 系统整体统计
            overview_stats = {
                'total_users': self._get_total_users(),
                'total_requests': self._get_total_requests(),
                'system_uptime': self._get_system_uptime(),
                'memory_usage': self._get_memory_usage(),
                'cpu_usage': self._get_cpu_usage(),
                'disk_usage': self._get_disk_usage(),
            }
            
            # 各模块状态
            module_status = {
                'quantum': self._get_quantum_health(),
                'blockchain': self._get_blockchain_health(),
                'iot': self._get_iot_health(),
                'edge': self._get_edge_health(),
                'ai': self._get_ai_health(),
            }
            
            context = {
                'overview_stats': overview_stats,
                'module_status': module_status,
            }
            
        except Exception as e:
            context = {
                'error': f'获取系统概览失败: {e}',
                'overview_stats': {},
                'module_status': {},
            }
        
        return render(request, 'admin/system_overview.html', context)
    
    def performance_monitoring(self, request):
        """性能监控"""
        try:
            # 性能指标
            performance_metrics = {
                'response_time': self._get_avg_response_time(),
                'throughput': self._get_throughput(),
                'error_rate': self._get_error_rate(),
                'cpu_usage': self._get_cpu_usage(),
                'memory_usage': self._get_memory_usage(),
                'disk_usage': self._get_disk_usage(),
            }
            
            # 性能趋势
            performance_trends = {
                'response_time_trend': self._get_response_time_trend(),
                'throughput_trend': self._get_throughput_trend(),
                'error_rate_trend': self._get_error_rate_trend(),
            }
            
            context = {
                'performance_metrics': performance_metrics,
                'performance_trends': performance_trends,
            }
            
        except Exception as e:
            context = {
                'error': f'获取性能监控数据失败: {e}',
                'performance_metrics': {},
                'performance_trends': {},
            }
        
        return render(request, 'admin/performance_monitoring.html', context)
    
    def security_monitoring(self, request):
        """安全监控"""
        try:
            # 安全指标
            security_metrics = {
                'failed_logins': self._get_failed_logins(),
                'suspicious_activities': self._get_suspicious_activities(),
                'security_alerts': self._get_security_alerts(),
                'blocked_ips': self._get_blocked_ips(),
            }
            
            # 安全事件
            security_events = self._get_recent_security_events()
            
            context = {
                'security_metrics': security_metrics,
                'security_events': security_events,
            }
            
        except Exception as e:
            context = {
                'error': f'获取安全监控数据失败: {e}',
                'security_metrics': {},
                'security_events': [],
            }
        
        return render(request, 'admin/security_monitoring.html', context)
    
    # 辅助方法
    def _get_quantum_health(self):
        """获取量子计算健康状态"""
        try:
            from apps.quantum_computing.models import QuantumProcessor, QuantumJob
            total_processors = QuantumProcessor.objects.count()
            online_processors = QuantumProcessor.objects.filter(status='online').count()
            if total_processors == 0:
                return 'unknown'
            health_ratio = online_processors / total_processors
            if health_ratio >= 0.8:
                return 'healthy'
            elif health_ratio >= 0.5:
                return 'warning'
            else:
                return 'critical'
        except ImportError:
            return 'not_installed'
    
    def _get_blockchain_health(self):
        """获取区块链健康状态"""
        try:
            from apps.blockchain_integration.models import BlockchainNetwork
            total_networks = BlockchainNetwork.objects.count()
            active_networks = BlockchainNetwork.objects.filter(status='active').count()
            if total_networks == 0:
                return 'unknown'
            health_ratio = active_networks / total_networks
            if health_ratio >= 0.8:
                return 'healthy'
            elif health_ratio >= 0.5:
                return 'warning'
            else:
                return 'critical'
        except ImportError:
            return 'not_installed'
    
    def _get_iot_health(self):
        """获取物联网健康状态"""
        try:
            from apps.iot_system.models import IoTDevice
            total_devices = IoTDevice.objects.count()
            online_devices = IoTDevice.objects.filter(status='online').count()
            if total_devices == 0:
                return 'unknown'
            health_ratio = online_devices / total_devices
            if health_ratio >= 0.8:
                return 'healthy'
            elif health_ratio >= 0.5:
                return 'warning'
            else:
                return 'critical'
        except ImportError:
            return 'not_installed'
    
    def _get_edge_health(self):
        """获取边缘计算健康状态"""
        try:
            from apps.edge_computing.models import EdgeNode
            total_nodes = EdgeNode.objects.count()
            online_nodes = EdgeNode.objects.filter(status='online').count()
            if total_nodes == 0:
                return 'unknown'
            health_ratio = online_nodes / total_nodes
            if health_ratio >= 0.8:
                return 'healthy'
            elif health_ratio >= 0.5:
                return 'warning'
            else:
                return 'critical'
        except ImportError:
            return 'not_installed'
    
    def _get_ai_health(self):
        """获取AI健康状态"""
        try:
            from apps.ai_system.models import AIModel, TrainingJob
            total_models = AIModel.objects.count()
            active_models = AIModel.objects.filter(is_active=True).count()
            if total_models == 0:
                return 'unknown'
            health_ratio = active_models / total_models
            if health_ratio >= 0.8:
                return 'healthy'
            elif health_ratio >= 0.5:
                return 'warning'
            else:
                return 'critical'
        except ImportError:
            return 'not_installed'
    
    def _get_total_users(self):
        """获取总用户数"""
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            return User.objects.count()
        except:
            return 0
    
    def _get_total_requests(self):
        """获取总请求数"""
        # 这里需要根据实际的日志系统来实现
        return 0
    
    def _get_system_uptime(self):
        """获取系统运行时间"""
        # 这里需要根据实际的系统监控来实现
        return "24小时"
    
    def _get_memory_usage(self):
        """获取内存使用率"""
        # 这里需要根据实际的系统监控来实现
        return 65.5
    
    def _get_cpu_usage(self):
        """获取CPU使用率"""
        # 这里需要根据实际的系统监控来实现
        return 45.2
    
    def _get_disk_usage(self):
        """获取磁盘使用率"""
        # 这里需要根据实际的系统监控来实现
        return 78.3
    
    def _get_avg_response_time(self):
        """获取平均响应时间"""
        # 这里需要根据实际的性能监控来实现
        return 150.5
    
    def _get_throughput(self):
        """获取吞吐量"""
        # 这里需要根据实际的性能监控来实现
        return 1000
    
    def _get_error_rate(self):
        """获取错误率"""
        # 这里需要根据实际的性能监控来实现
        return 0.5
    
    def _get_response_time_trend(self):
        """获取响应时间趋势"""
        # 这里需要根据实际的性能监控来实现
        return []
    
    def _get_throughput_trend(self):
        """获取吞吐量趋势"""
        # 这里需要根据实际的性能监控来实现
        return []
    
    def _get_error_rate_trend(self):
        """获取错误率趋势"""
        # 这里需要根据实际的性能监控来实现
        return []
    
    def _get_failed_logins(self):
        """获取失败登录次数"""
        # 这里需要根据实际的安全监控来实现
        return 0
    
    def _get_suspicious_activities(self):
        """获取可疑活动次数"""
        # 这里需要根据实际的安全监控来实现
        return 0
    
    def _get_security_alerts(self):
        """获取安全告警次数"""
        # 这里需要根据实际的安全监控来实现
        return 0
    
    def _get_blocked_ips(self):
        """获取被阻止的IP数量"""
        # 这里需要根据实际的安全监控来实现
        return 0
    
    def _get_recent_security_events(self):
        """获取最近的安全事件"""
        # 这里需要根据实际的安全监控来实现
        return []


# 创建高级管理站点实例
advanced_admin_site = AdvancedAdminSite(name='advanced_admin')
