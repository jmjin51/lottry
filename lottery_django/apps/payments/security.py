"""
支付安全管理
"""
import hashlib
import json
import time
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.core.cache import cache
from django.contrib.auth import get_user_model
from .models import Payment, PaymentMethod, PaymentRecord

User = get_user_model()


class PaymentSecurityManager:
    """支付安全管理器"""
    
    def __init__(self):
        self.risk_thresholds = {
            'low': 0.3,
            'medium': 0.6,
            'high': 0.8
        }
    
    def check_payment_security(self, user, payment_method_id, amount, ip_address, user_agent):
        """检查支付安全"""
        try:
            # 基础安全检查
            basic_checks = self._basic_security_checks(user, amount, ip_address)
            
            # 风险评估
            risk_assessment = self.assess_payment_risk(user, payment_method_id, amount)
            
            # 异常检测
            anomaly_detection = self._detect_anomalies(user, amount, ip_address)
            
            # 综合评估
            risk_score = self._calculate_risk_score(
                basic_checks, risk_assessment, anomaly_detection
            )
            
            # 判断风险等级
            risk_level = self._determine_risk_level(risk_score)
            
            # 生成结果
            result = {
                'is_safe': risk_score < self.risk_thresholds.get('medium', 0.6),
                'risk_level': risk_level,
                'risk_score': risk_score,
                'checks': basic_checks,
                'assessment': risk_assessment,
                'anomalies': anomaly_detection
            }
            
            # 添加警告和建议
            if risk_score > self.risk_thresholds.get('low', 0.3):
                result['warnings'] = self._generate_warnings(risk_score, basic_checks, anomaly_detection)
            
            if not result['is_safe']:
                result['reasons'] = self._get_block_reasons(risk_score, basic_checks, anomaly_detection)
                result['suggestions'] = self._get_security_suggestions(risk_score)
            
            return result
            
        except Exception as e:
            return {
                'is_safe': False,
                'risk_level': 'high',
                'risk_score': 1.0,
                'error': str(e)
            }
    
    def assess_payment_risk(self, user, payment_method_id, amount):
        """评估支付风险"""
        try:
            risk_factors = []
            risk_score = 0.0
            
            # 1. 金额风险
            amount_risk = self._assess_amount_risk(user, amount)
            risk_factors.append(amount_risk)
            risk_score += amount_risk['score'] * 0.3
            
            # 2. 频率风险
            frequency_risk = self._assess_frequency_risk(user, payment_method_id)
            risk_factors.append(frequency_risk)
            risk_score += frequency_risk['score'] * 0.2
            
            # 3. 时间风险
            time_risk = self._assess_time_risk(user)
            risk_factors.append(time_risk)
            risk_score += time_risk['score'] * 0.1
            
            # 4. 设备风险
            device_risk = self._assess_device_risk(user)
            risk_factors.append(device_risk)
            risk_score += device_risk['score'] * 0.2
            
            # 5. 历史风险
            history_risk = self._assess_history_risk(user, payment_method_id)
            risk_factors.append(history_risk)
            risk_score += history_risk['score'] * 0.2
            
            return {
                'risk_score': min(risk_score, 1.0),
                'risk_factors': risk_factors,
                'overall_risk': self._determine_risk_level(risk_score)
            }
            
        except Exception as e:
            return {
                'risk_score': 1.0,
                'risk_factors': [],
                'overall_risk': 'high',
                'error': str(e)
            }
    
    def _basic_security_checks(self, user, amount, ip_address):
        """基础安全检查"""
        checks = {
            'user_verified': getattr(user, 'is_verified', False),
            'account_active': user.is_active,
            'amount_valid': 0 < amount <= 100000,
            'ip_allowed': self._check_ip_whitelist(ip_address),
            'time_valid': self._check_payment_time(),
            'balance_sufficient': self._check_balance_sufficient(user, amount)
        }
        
        return checks
    
    def _detect_anomalies(self, user, amount, ip_address):
        """异常检测"""
        anomalies = []
        
        # 检测异常金额
        if amount > self._get_user_avg_amount(user) * 3:
            anomalies.append({
                'type': 'unusual_amount',
                'severity': 'high',
                'description': '支付金额异常，超过平均金额3倍'
            })
        
        # 检测异常时间
        if self._is_unusual_payment_time():
            anomalies.append({
                'type': 'unusual_time',
                'severity': 'medium',
                'description': '支付时间异常'
            })
        
        # 检测异常IP
        if self._is_unusual_ip(user, ip_address):
            anomalies.append({
                'type': 'unusual_ip',
                'severity': 'high',
                'description': '支付IP地址异常'
            })
        
        # 检测频繁支付
        if self._is_frequent_payment(user):
            anomalies.append({
                'type': 'frequent_payment',
                'severity': 'medium',
                'description': '支付频率过高'
            })
        
        return anomalies
    
    def _assess_amount_risk(self, user, amount):
        """评估金额风险"""
        try:
            # 获取用户历史支付数据
            user_payments = Payment.objects.filter(
                user=user,
                status='success',
                create_time__gte=timezone.now() - timezone.timedelta(days=30)
            )
            
            if not user_payments.exists():
                return {'type': 'amount', 'score': 0.1, 'description': '新用户，金额风险较低'}
            
            # 计算统计数据
            avg_amount = user_payments.aggregate(avg=models.Avg('amount'))['avg'] or 0
            max_amount = user_payments.aggregate(max=models.Max('amount'))['max'] or 0
            
            # 评估风险
            if amount > max_amount * 2:
                return {'type': 'amount', 'score': 0.9, 'description': '金额超过历史最大金额2倍'}
            elif amount > avg_amount * 3:
                return {'type': 'amount', 'score': 0.7, 'description': '金额超过平均金额3倍'}
            elif amount > avg_amount * 2:
                return {'type': 'amount', 'score': 0.4, 'description': '金额超过平均金额2倍'}
            else:
                return {'type': 'amount', 'score': 0.1, 'description': '金额正常'}
                
        except Exception:
            return {'type': 'amount', 'score': 0.5, 'description': '无法评估金额风险'}
    
    def _assess_frequency_risk(self, user, payment_method_id):
        """评估频率风险"""
        try:
            # 检查最近1小时的支付次数
            recent_payments = Payment.objects.filter(
                user=user,
                payment_method_id=payment_method_id,
                create_time__gte=timezone.now() - timezone.timedelta(hours=1)
            ).count()
            
            if recent_payments >= 10:
                return {'type': 'frequency', 'score': 0.9, 'description': '1小时内支付次数过多'}
            elif recent_payments >= 5:
                return {'type': 'frequency', 'score': 0.6, 'description': '1小时内支付次数较多'}
            elif recent_payments >= 3:
                return {'type': 'frequency', 'score': 0.3, 'description': '1小时内支付次数正常'}
            else:
                return {'type': 'frequency', 'score': 0.1, 'description': '支付频率正常'}
                
        except Exception:
            return {'type': 'frequency', 'score': 0.5, 'description': '无法评估频率风险'}
    
    def _assess_time_risk(self, user):
        """评估时间风险"""
        try:
            current_hour = timezone.now().hour
            
            # 深夜和凌晨时间风险较高
            if 0 <= current_hour <= 6:
                return {'type': 'time', 'score': 0.7, 'description': '深夜时间支付'}
            elif 22 <= current_hour <= 23:
                return {'type': 'time', 'score': 0.5, 'description': '晚间时间支付'}
            else:
                return {'type': 'time', 'score': 0.1, 'description': '正常时间支付'}
                
        except Exception:
            return {'type': 'time', 'score': 0.3, 'description': '无法评估时间风险'}
    
    def _assess_device_risk(self, user):
        """评估设备风险"""
        try:
            # 这里可以集成设备指纹识别
            # 暂时返回基础评估
            return {'type': 'device', 'score': 0.2, 'description': '设备风险正常'}
            
        except Exception:
            return {'type': 'device', 'score': 0.5, 'description': '无法评估设备风险'}
    
    def _assess_history_risk(self, user, payment_method_id):
        """评估历史风险"""
        try:
            # 检查用户是否有失败支付记录
            failed_payments = Payment.objects.filter(
                user=user,
                payment_method_id=payment_method_id,
                status='failed',
                create_time__gte=timezone.now() - timezone.timedelta(days=7)
            ).count()
            
            if failed_payments >= 5:
                return {'type': 'history', 'score': 0.8, 'description': '近期失败支付次数过多'}
            elif failed_payments >= 3:
                return {'type': 'history', 'score': 0.5, 'description': '近期有失败支付记录'}
            else:
                return {'type': 'history', 'score': 0.1, 'description': '支付历史正常'}
                
        except Exception:
            return {'type': 'history', 'score': 0.3, 'description': '无法评估历史风险'}
    
    def _calculate_risk_score(self, basic_checks, risk_assessment, anomalies):
        """计算综合风险分数"""
        try:
            base_score = risk_assessment.get('risk_score', 0.5)
            
            # 基础检查影响
            failed_checks = sum(1 for check in basic_checks.values() if not check)
            if failed_checks > 0:
                base_score += failed_checks * 0.1
            
            # 异常影响
            high_severity_anomalies = sum(1 for anomaly in anomalies if anomaly.get('severity') == 'high')
            medium_severity_anomalies = sum(1 for anomaly in anomalies if anomaly.get('severity') == 'medium')
            
            base_score += high_severity_anomalies * 0.2
            base_score += medium_severity_anomalies * 0.1
            
            return min(base_score, 1.0)
            
        except Exception:
            return 0.5
    
    def _determine_risk_level(self, risk_score):
        """确定风险等级"""
        if risk_score >= 0.8:
            return 'high'
        elif risk_score >= 0.6:
            return 'medium'
        elif risk_score >= 0.3:
            return 'low'
        else:
            return 'very_low'
    
    def _generate_warnings(self, risk_score, basic_checks, anomalies):
        """生成警告信息"""
        warnings = []
        
        if risk_score > 0.3:
            warnings.append('检测到支付风险，请确认支付信息')
        
        if not basic_checks.get('user_verified', True):
            warnings.append('账户未完成身份验证')
        
        if not basic_checks.get('ip_allowed', True):
            warnings.append('当前IP地址不在白名单中')
        
        for anomaly in anomalies:
            if anomaly.get('severity') == 'high':
                warnings.append(anomaly.get('description', '检测到高风险异常'))
        
        return warnings
    
    def _get_block_reasons(self, risk_score, basic_checks, anomalies):
        """获取阻止原因"""
        reasons = []
        
        if risk_score >= 0.8:
            reasons.append('风险评分过高')
        
        if not basic_checks.get('account_active', True):
            reasons.append('账户已被禁用')
        
        if not basic_checks.get('amount_valid', True):
            reasons.append('支付金额无效')
        
        if not basic_checks.get('balance_sufficient', True):
            reasons.append('账户余额不足')
        
        high_risk_anomalies = [a for a in anomalies if a.get('severity') == 'high']
        if high_risk_anomalies:
            reasons.append('检测到高风险异常行为')
        
        return reasons
    
    def _get_security_suggestions(self, risk_score):
        """获取安全建议"""
        suggestions = []
        
        if risk_score > 0.6:
            suggestions.append('建议启用双因子认证')
            suggestions.append('建议联系客服确认身份')
        
        if risk_score > 0.4:
            suggestions.append('建议使用常用设备进行支付')
            suggestions.append('建议在正常时间进行支付')
        
        return suggestions
    
    def report_suspicious_activity(self, user, activity_type, description, payment_id=None):
        """举报可疑活动"""
        try:
            # 记录可疑活动
            activity_data = {
                'user_id': user.id,
                'activity_type': activity_type,
                'description': description,
                'payment_id': payment_id,
                'timestamp': timezone.now().isoformat(),
                'ip_address': getattr(user, 'last_login_ip', ''),
                'user_agent': getattr(user, 'last_login_user_agent', '')
            }
            
            # 存储到缓存或数据库
            cache_key = f'suspicious_activity_{user.id}_{int(time.time())}'
            cache.set(cache_key, activity_data, timeout=86400)  # 24小时
            
            return {
                'success': True,
                'activity_id': cache_key,
                'message': '可疑活动举报成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_security_logs(self, user, page=1, page_size=20):
        """获取安全日志"""
        try:
            # 这里应该从数据库获取真实的安全日志
            # 暂时返回模拟数据
            logs = []
            
            return {
                'logs': logs,
                'page': page,
                'page_size': page_size,
                'total': 0
            }
            
        except Exception as e:
            return {
                'logs': [],
                'page': page,
                'page_size': page_size,
                'total': 0,
                'error': str(e)
            }
    
    # 辅助方法
    def _check_ip_whitelist(self, ip_address):
        """检查IP白名单"""
        # 这里应该实现真实的IP白名单检查
        return True
    
    def _check_payment_time(self):
        """检查支付时间"""
        # 这里可以添加时间限制逻辑
        return True
    
    def _check_balance_sufficient(self, user, amount):
        """检查余额是否充足"""
        try:
            if hasattr(user, 'balance'):
                return user.balance >= amount
            return True
        except Exception:
            return False
    
    def _get_user_avg_amount(self, user):
        """获取用户平均支付金额"""
        try:
            avg = Payment.objects.filter(
                user=user,
                status='success',
                create_time__gte=timezone.now() - timezone.timedelta(days=30)
            ).aggregate(avg=models.Avg('amount'))['avg']
            return float(avg) if avg else 100.0
        except Exception:
            return 100.0
    
    def _is_unusual_payment_time(self):
        """检查是否异常支付时间"""
        current_hour = timezone.now().hour
        return 0 <= current_hour <= 6  # 深夜时间
    
    def _is_unusual_ip(self, user, ip_address):
        """检查是否异常IP"""
        # 这里应该实现真实的IP检查逻辑
        return False
    
    def _is_frequent_payment(self, user):
        """检查是否频繁支付"""
        try:
            recent_count = Payment.objects.filter(
                user=user,
                create_time__gte=timezone.now() - timezone.timedelta(hours=1)
            ).count()
            return recent_count >= 5
        except Exception:
            return False
