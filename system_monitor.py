#!/usr/bin/env python3
"""
彩票系统监控脚本
实时监控系统状态、性能指标和告警
"""

import os
import sys
import time
import json
import psutil
import requests
import subprocess
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

# 颜色定义
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

class SystemMonitor:
    """系统监控器"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.metrics = []
        self.alerts = []
        
    def log(self, message: str, level: str = "INFO"):
        """带颜色的日志输出"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if level == "ERROR":
            color = Colors.RED
        elif level == "WARN":
            color = Colors.YELLOW
        elif level == "SUCCESS":
            color = Colors.GREEN
        elif level == "INFO":
            color = Colors.BLUE
        else:
            color = Colors.WHITE
            
        print(f"{color}[{timestamp}] {level}: {message}{Colors.END}")
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用率
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_used = memory.used / (1024**3)  # GB
            memory_total = memory.total / (1024**3)  # GB
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            disk_used = disk.used / (1024**3)  # GB
            disk_total = disk.total / (1024**3)  # GB
            
            # 网络统计
            net_io = psutil.net_io_counters()
            
            # 进程数量
            process_count = len(psutil.pids())
            
            return {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'memory_used_gb': round(memory_used, 2),
                'memory_total_gb': round(memory_total, 2),
                'disk_percent': disk_percent,
                'disk_used_gb': round(disk_used, 2),
                'disk_total_gb': round(disk_total, 2),
                'network_bytes_sent': net_io.bytes_sent,
                'network_bytes_recv': net_io.bytes_recv,
                'process_count': process_count,
                'uptime_seconds': (datetime.now() - self.start_time).total_seconds()
            }
        except Exception as e:
            self.log(f"获取系统指标失败: {e}", "ERROR")
            return {}
    
    def check_service_health(self) -> Dict[str, bool]:
        """检查服务健康状态"""
        services = {}
        
        # Django服务
        try:
            response = requests.get('http://localhost:8000/health/', timeout=5)
            services['django'] = response.status_code == 200
        except:
            services['django'] = False
        
        # 前端服务
        try:
            response = requests.get('http://localhost:3000/', timeout=5)
            services['frontend'] = response.status_code == 200
        except:
            services['frontend'] = False
        
        # Redis服务
        try:
            result = subprocess.run(['redis-cli', 'ping'], 
                                  capture_output=True, text=True, timeout=5)
            services['redis'] = result.returncode == 0 and 'PONG' in result.stdout
        except:
            services['redis'] = False
        
        # PostgreSQL服务
        try:
            result = subprocess.run(['pg_isready'], 
                                  capture_output=True, text=True, timeout=5)
            services['postgresql'] = result.returncode == 0
        except:
            services['postgresql'] = False
        
        return services
    
    def check_port_usage(self) -> Dict[int, str]:
        """检查端口使用情况"""
        ports = {}
        
        # 检查常用端口
        target_ports = [8000, 3000, 6379, 5432]
        
        for port in target_ports:
            try:
                result = subprocess.run(['lsof', '-ti', f':{port}'], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    pids = result.stdout.strip().split('\n')
                    ports[port] = f"使用中 (PID: {', '.join(pids)})"
                else:
                    ports[port] = "空闲"
            except:
                ports[port] = "检查失败"
        
        return ports
    
    def get_process_info(self) -> List[Dict[str, Any]]:
        """获取进程信息"""
        processes = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'create_time']):
                try:
                    proc_info = proc.info
                    if proc_info['name'] and ('python' in proc_info['name'].lower() or 
                                            'node' in proc_info['name'].lower() or
                                            'redis' in proc_info['name'].lower() or
                                            'postgres' in proc_info['name'].lower()):
                        processes.append({
                            'pid': proc_info['pid'],
                            'name': proc_info['name'],
                            'cpu_percent': proc_info['cpu_percent'],
                            'memory_percent': proc_info['memory_percent'],
                            'create_time': datetime.fromtimestamp(proc_info['create_time']).isoformat()
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            self.log(f"获取进程信息失败: {e}", "ERROR")
        
        return processes
    
    def check_alerts(self, metrics: Dict[str, Any]) -> List[str]:
        """检查告警条件"""
        alerts = []
        
        # CPU告警
        if metrics.get('cpu_percent', 0) > 80:
            alerts.append(f"CPU使用率过高: {metrics['cpu_percent']:.1f}%")
        
        # 内存告警
        if metrics.get('memory_percent', 0) > 85:
            alerts.append(f"内存使用率过高: {metrics['memory_percent']:.1f}%")
        
        # 磁盘告警
        if metrics.get('disk_percent', 0) > 90:
            alerts.append(f"磁盘使用率过高: {metrics['disk_percent']:.1f}%")
        
        return alerts
    
    def display_status(self, metrics: Dict[str, Any], services: Dict[str, bool], 
                      ports: Dict[int, str], processes: List[Dict[str, Any]], 
                      alerts: List[str]):
        """显示系统状态"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}🎯 彩票系统监控面板{Colors.END}")
        print("=" * 50)
        
        # 系统指标
        print(f"\n{Colors.BOLD}📊 系统指标{Colors.END}")
        print(f"CPU使用率: {Colors.GREEN if metrics.get('cpu_percent', 0) < 70 else Colors.YELLOW if metrics.get('cpu_percent', 0) < 80 else Colors.RED}{metrics.get('cpu_percent', 0):.1f}%{Colors.END}")
        print(f"内存使用率: {Colors.GREEN if metrics.get('memory_percent', 0) < 70 else Colors.YELLOW if metrics.get('memory_percent', 0) < 85 else Colors.RED}{metrics.get('memory_percent', 0):.1f}%{Colors.END}")
        print(f"磁盘使用率: {Colors.GREEN if metrics.get('disk_percent', 0) < 80 else Colors.YELLOW if metrics.get('disk_percent', 0) < 90 else Colors.RED}{metrics.get('disk_percent', 0):.1f}%{Colors.END}")
        print(f"进程数量: {metrics.get('process_count', 0)}")
        print(f"运行时间: {int(metrics.get('uptime_seconds', 0))}秒")
        
        # 服务状态
        print(f"\n{Colors.BOLD}🔧 服务状态{Colors.END}")
        for service, status in services.items():
            status_text = f"{Colors.GREEN}✅ 运行中{Colors.END}" if status else f"{Colors.RED}❌ 停止{Colors.END}"
            print(f"{service.upper()}: {status_text}")
        
        # 端口状态
        print(f"\n{Colors.BOLD}🌐 端口状态{Colors.END}")
        for port, status in ports.items():
            print(f"端口 {port}: {status}")
        
        # 相关进程
        if processes:
            print(f"\n{Colors.BOLD}⚙️ 相关进程{Colors.END}")
            for proc in processes[:5]:  # 只显示前5个
                print(f"PID {proc['pid']}: {proc['name']} (CPU: {proc['cpu_percent']:.1f}%, 内存: {proc['memory_percent']:.1f}%)")
        
        # 告警信息
        if alerts:
            print(f"\n{Colors.BOLD}{Colors.RED}⚠️ 告警信息{Colors.END}")
            for alert in alerts:
                print(f"  • {alert}")
        else:
            print(f"\n{Colors.GREEN}✅ 系统运行正常{Colors.END}")
        
        print(f"\n{Colors.CYAN}监控时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}")
        print("=" * 50)
    
    def save_metrics(self, metrics: Dict[str, Any]):
        """保存指标到文件"""
        try:
            self.metrics.append(metrics)
            
            # 只保留最近100条记录
            if len(self.metrics) > 100:
                self.metrics = self.metrics[-100:]
            
            # 保存到JSON文件
            with open('monitoring_metrics.json', 'w') as f:
                json.dump(self.metrics, f, indent=2)
                
        except Exception as e:
            self.log(f"保存指标失败: {e}", "ERROR")
    
    def run_monitoring_cycle(self):
        """运行一次监控周期"""
        try:
            # 获取系统指标
            metrics = self.get_system_metrics()
            if not metrics:
                return
            
            # 检查服务健康状态
            services = self.check_service_health()
            
            # 检查端口使用情况
            ports = self.check_port_usage()
            
            # 获取进程信息
            processes = self.get_process_info()
            
            # 检查告警
            alerts = self.check_alerts(metrics)
            
            # 显示状态
            self.display_status(metrics, services, ports, processes, alerts)
            
            # 保存指标
            self.save_metrics(metrics)
            
        except Exception as e:
            self.log(f"监控周期执行失败: {e}", "ERROR")
    
    def run_continuous_monitoring(self, interval: int = 30):
        """持续监控"""
        self.log(f"开始持续监控，间隔: {interval}秒", "SUCCESS")
        
        try:
            while True:
                self.run_monitoring_cycle()
                time.sleep(interval)
        except KeyboardInterrupt:
            self.log("监控已停止", "WARN")
        except Exception as e:
            self.log(f"持续监控失败: {e}", "ERROR")

def main():
    """主函数"""
    monitor = SystemMonitor()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--once":
            # 单次监控
            monitor.run_monitoring_cycle()
        elif sys.argv[1] == "--continuous":
            # 持续监控
            interval = int(sys.argv[2]) if len(sys.argv) > 2 else 30
            monitor.run_continuous_monitoring(interval)
        else:
            print("用法: python system_monitor.py [--once|--continuous] [interval]")
    else:
        # 默认单次监控
        monitor.run_monitoring_cycle()

if __name__ == "__main__":
    main()
