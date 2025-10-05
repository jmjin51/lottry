"""
增强的缓存预热和失效策略
"""
import time
import json
import logging
from typing import Dict, List, Any, Optional, Callable
from django.utils import timezone
from django.db import transaction
from django.core.management.base import BaseCommand
from .models import CacheWarmupLog, CacheEntry, CacheMetrics
from .multi_level_cache import multi_level_cache, cache_warmup_manager
from .managers import CacheKeyManager, CacheStrategy

logger = logging.getLogger('lottery_django.cache')


class EnhancedCacheWarmup:
    """增强的缓存预热服务"""
    
    def __init__(self):
        self.warmup_log = None
        self.strategies = {
            'user_profiles': self._warmup_user_profiles,
            'sports_leagues': self._warmup_sports_leagues,
            'sports_teams': self._warmup_sports_teams,
            'upcoming_matches': self._warmup_upcoming_matches,
            'live_matches': self._warmup_live_matches,
            'permissions': self._warmup_permissions,
            'payment_methods': self._warmup_payment_methods,
            'betting_types': self._warmup_betting_types,
            'system_config': self._warmup_system_config,
            'api_endpoints': self._warmup_api_endpoints,
        }
    
    def warmup_all(self, warmup_type: str = 'full') -> Dict[str, Any]:
        """预热所有缓存"""
        self.warmup_log = CacheWarmupLog.objects.create(
            warmup_type=warmup_type,
            strategy='all',
            status='running',
            started_at=timezone.now(),
        )
        
        start_time = time.time()
        results = {}
        
        try:
            for strategy_name, strategy_func in self.strategies.items():
                strategy_start = time.time()
                
                try:
                    result = strategy_func()
                    strategy_duration = time.time() - strategy_start
                    
                    results[strategy_name] = {
                        'success': True,
                        'keys_warmed': result.get('keys_warmed', 0),
                        'duration': strategy_duration,
                        'errors': result.get('errors', []),
                    }
                    
                    self.warmup_log.successful_keys += result.get('keys_warmed', 0)
                    
                except Exception as e:
                    logger.error(f"缓存预热失败 {strategy_name}: {e}")
                    results[strategy_name] = {
                        'success': False,
                        'error': str(e),
                        'duration': time.time() - strategy_start,
                    }
                    
                    self.warmup_log.failed_keys += 1
            
            total_duration = time.time() - start_time
            
            # 更新预热日志
            self.warmup_log.total_keys = self.warmup_log.successful_keys + self.warmup_log.failed_keys
            self.warmup_log.duration = total_duration
            self.warmup_log.calculate_success_rate()
            self.warmup_log.status = 'completed'
            self.warmup_log.completed_at = timezone.now()
            self.warmup_log.save()
            
            return {
                'success': True,
                'total_duration': total_duration,
                'strategies': results,
                'log_id': str(self.warmup_log.id),
            }
            
        except Exception as e:
            logger.error(f"缓存预热失败: {e}")
            
            if self.warmup_log:
                self.warmup_log.status = 'failed'
                self.warmup_log.error_message = str(e)
                self.warmup_log.completed_at = timezone.now()
                self.warmup_log.save()
            
            return {
                'success': False,
                'error': str(e),
                'strategies': results,
            }
    
    def warmup_strategy(self, strategy_name: str, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热特定策略"""
        if strategy_name not in self.strategies:
            return {'success': False, 'error': f'未知的预热策略: {strategy_name}'}
        
        self.warmup_log = CacheWarmupLog.objects.create(
            warmup_type='strategy',
            strategy=strategy_name,
            status='running',
            started_at=timezone.now(),
        )
        
        start_time = time.time()
        
        try:
            result = self.strategies[strategy_name](filters)
            duration = time.time() - start_time
            
            # 更新预热日志
            self.warmup_log.total_keys = result.get('keys_warmed', 0)
            self.warmup_log.successful_keys = result.get('keys_warmed', 0)
            self.warmup_log.duration = duration
            self.warmup_log.calculate_success_rate()
            self.warmup_log.status = 'completed'
            self.warmup_log.completed_at = timezone.now()
            self.warmup_log.save()
            
            return {
                'success': True,
                'duration': duration,
                'keys_warmed': result.get('keys_warmed', 0),
                'log_id': str(self.warmup_log.id),
            }
            
        except Exception as e:
            logger.error(f"策略预热失败 {strategy_name}: {e}")
            
            self.warmup_log.status = 'failed'
            self.warmup_log.error_message = str(e)
            self.warmup_log.completed_at = timezone.now()
            self.warmup_log.save()
            
            return {
                'success': False,
                'error': str(e),
            }
    
    def _warmup_user_profiles(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热用户档案"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.users.models import User
            
            # 获取用户查询集
            users_query = User.objects.filter(is_active=True)
            if filters:
                if 'user_type' in filters:
                    if filters['user_type'] == 'vip':
                        users_query = users_query.filter(level__gte=5)
                    elif filters['user_type'] == 'admin':
                        users_query = users_query.filter(is_staff=True)
            
            users = users_query[:filters.get('limit', 1000) if filters else 1000]
            
            for user in users:
                try:
                    # 用户基本信息
                    user_key = CacheKeyManager.get_user_key(user.id, 'profile')
                    user_data = {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'phone_number': getattr(user, 'phone_number', ''),
                        'avatar': getattr(user, 'avatar', ''),
                        'balance': float(getattr(user, 'balance', 0)),
                        'level': getattr(user, 'level', 1),
                        'is_active': user.is_active,
                        'is_staff': user.is_staff,
                        'is_superuser': user.is_superuser,
                        'last_login': user.last_login.isoformat() if user.last_login else None,
                    }
                    
                    timeout = CacheStrategy.get_user_timeout(
                        'admin' if user.is_superuser else 'vip' if getattr(user, 'level', 1) >= 5 else 'normal'
                    )
                    multi_level_cache.set(user_key, user_data, timeout)
                    keys_warmed += 1
                    
                    # 用户权限
                    permission_key = CacheKeyManager.get_permission_key(user.id)
                    try:
                        from apps.permissions.utils import PermissionChecker
                        permission_checker = PermissionChecker()
                        permissions = permission_checker.get_user_permissions(user.id)
                        multi_level_cache.set(permission_key, permissions, 1800)
                        keys_warmed += 1
                    except Exception as e:
                        errors.append(f"用户权限预热失败 {user.id}: {e}")
                    
                except Exception as e:
                    errors.append(f"用户档案预热失败 {user.id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"用户档案预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_sports_leagues(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热体育联赛"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.sports.models import League
            
            leagues_query = League.objects.all()
            if filters and 'sport_type' in filters:
                leagues_query = leagues_query.filter(sport_type=filters['sport_type'])
            
            leagues = leagues_query[:filters.get('limit', 200) if filters else 200]
            
            for league in leagues:
                try:
                    league_key = CacheKeyManager.get_league_key(league.league_id)
                    league_data = {
                        'id': league.id,
                        'league_id': league.league_id,
                        'name': league.name,
                        'name_en': getattr(league, 'name_en', ''),
                        'country': league.country,
                        'sport_type': league.sport_type,
                        'logo': getattr(league, 'logo', ''),
                        'status': getattr(league, 'status', 'active'),
                        'season': getattr(league, 'season', ''),
                    }
                    
                    timeout = CacheStrategy.get_timeout('league')
                    multi_level_cache.set(league_key, league_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"联赛预热失败 {league.league_id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"体育联赛预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_sports_teams(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热体育球队"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.sports.models import Team
            
            teams_query = Team.objects.all()
            if filters and 'sport_type' in filters:
                teams_query = teams_query.filter(sport_type=filters['sport_type'])
            
            teams = teams_query[:filters.get('limit', 500) if filters else 500]
            
            for team in teams:
                try:
                    team_key = CacheKeyManager.get_team_key(team.team_id)
                    team_data = {
                        'id': team.id,
                        'team_id': team.team_id,
                        'name': team.name,
                        'name_en': getattr(team, 'name_en', ''),
                        'short_name': getattr(team, 'short_name', ''),
                        'country': team.country,
                        'sport_type': team.sport_type,
                        'logo': getattr(team, 'logo', ''),
                        'founded_year': getattr(team, 'founded_year', None),
                        'venue': getattr(team, 'venue', ''),
                        'status': getattr(team, 'status', 'active'),
                    }
                    
                    timeout = CacheStrategy.get_timeout('team')
                    multi_level_cache.set(team_key, team_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"球队预热失败 {team.team_id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"体育球队预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_upcoming_matches(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热即将开始的比赛"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.sports.models import FootballMatch, BasketballMatch
            from django.utils import timezone
            from datetime import timedelta
            
            # 获取未来7天的比赛
            start_time = timezone.now()
            end_time = start_time + timedelta(days=7)
            
            # 足球比赛
            football_matches = FootballMatch.objects.select_related(
                'league', 'home_team', 'away_team'
            ).filter(
                start_time__range=[start_time, end_time],
                is_finished=False
            )[:filters.get('limit', 200) if filters else 200]
            
            for match in football_matches:
                try:
                    match_key = CacheKeyManager.get_match_key(match.match_id, 'football')
                    match_data = {
                        'id': match.id,
                        'match_id': match.match_id,
                        'league': {
                            'id': match.league.id,
                            'name': match.league.name,
                        },
                        'home_team': {
                            'id': match.home_team.id,
                            'name': match.home_team.name,
                            'logo': getattr(match.home_team, 'logo', ''),
                        },
                        'away_team': {
                            'id': match.away_team.id,
                            'name': match.away_team.name,
                            'logo': getattr(match.away_team, 'logo', ''),
                        },
                        'start_time': match.start_time.isoformat(),
                        'status': getattr(match, 'status', 'upcoming'),
                        'betting_status': getattr(match, 'betting_status', 'open'),
                    }
                    
                    timeout = CacheStrategy.get_match_timeout('upcoming')
                    multi_level_cache.set(match_key, match_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"足球比赛预热失败 {match.match_id}: {e}")
            
            # 篮球比赛
            basketball_matches = BasketballMatch.objects.select_related(
                'league', 'home_team', 'away_team'
            ).filter(
                start_time__range=[start_time, end_time],
                is_finished=False
            )[:filters.get('limit', 200) if filters else 200]
            
            for match in basketball_matches:
                try:
                    match_key = CacheKeyManager.get_match_key(match.match_id, 'basketball')
                    match_data = {
                        'id': match.id,
                        'match_id': match.match_id,
                        'league': {
                            'id': match.league.id,
                            'name': match.league.name,
                        },
                        'home_team': {
                            'id': match.home_team.id,
                            'name': match.home_team.name,
                            'logo': getattr(match.home_team, 'logo', ''),
                        },
                        'away_team': {
                            'id': match.away_team.id,
                            'name': match.away_team.name,
                            'logo': getattr(match.away_team, 'logo', ''),
                        },
                        'start_time': match.start_time.isoformat(),
                        'status': getattr(match, 'status', 'upcoming'),
                        'betting_status': getattr(match, 'betting_status', 'open'),
                    }
                    
                    timeout = CacheStrategy.get_match_timeout('upcoming')
                    multi_level_cache.set(match_key, match_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"篮球比赛预热失败 {match.match_id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"即将开始比赛预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_live_matches(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热正在进行的比赛"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.sports.models import FootballMatch, BasketballMatch
            
            # 足球比赛
            football_matches = FootballMatch.objects.select_related(
                'league', 'home_team', 'away_team'
            ).filter(is_live=True, is_finished=False)[:filters.get('limit', 50) if filters else 50]
            
            for match in football_matches:
                try:
                    match_key = CacheKeyManager.get_match_key(match.match_id, 'football')
                    match_data = {
                        'id': match.id,
                        'match_id': match.match_id,
                        'league': {
                            'id': match.league.id,
                            'name': match.league.name,
                        },
                        'home_team': {
                            'id': match.home_team.id,
                            'name': match.home_team.name,
                            'logo': getattr(match.home_team, 'logo', ''),
                        },
                        'away_team': {
                            'id': match.away_team.id,
                            'name': match.away_team.name,
                            'logo': getattr(match.away_team, 'logo', ''),
                        },
                        'start_time': match.start_time.isoformat(),
                        'status': getattr(match, 'status', 'live'),
                        'home_score': getattr(match, 'home_score', 0),
                        'away_score': getattr(match, 'away_score', 0),
                        'betting_status': getattr(match, 'betting_status', 'open'),
                    }
                    
                    timeout = CacheStrategy.get_match_timeout('live')
                    multi_level_cache.set(match_key, match_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"足球比赛预热失败 {match.match_id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"正在进行的比赛预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_permissions(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热权限数据"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.permissions.models import PermissionGroup, PermissionRule
            
            # 权限组
            groups = PermissionGroup.objects.all()
            for group in groups:
                try:
                    group_key = f"permission_group:{group.id}"
                    group_data = {
                        'id': group.id,
                        'name': group.name,
                        'description': getattr(group, 'description', ''),
                        'rules': getattr(group, 'rules', []),
                        'status': getattr(group, 'status', 'active'),
                    }
                    
                    timeout = CacheStrategy.get_timeout('permission')
                    multi_level_cache.set(group_key, group_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"权限组预热失败 {group.id}: {e}")
            
            # 权限规则
            rules = PermissionRule.objects.all()
            for rule in rules:
                try:
                    rule_key = f"permission_rule:{rule.id}"
                    rule_data = {
                        'id': rule.id,
                        'name': rule.name,
                        'title': getattr(rule, 'title', ''),
                        'url': rule.url,
                        'type': rule.type,
                        'status': getattr(rule, 'status', 'active'),
                    }
                    
                    timeout = CacheStrategy.get_timeout('permission')
                    multi_level_cache.set(rule_key, rule_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"权限规则预热失败 {rule.id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"权限数据预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_payment_methods(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热支付方式"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.payments.models import PaymentMethod
            
            payment_methods = PaymentMethod.objects.filter(is_active=True)
            
            for method in payment_methods:
                try:
                    method_key = f"payment_method:{method.id}"
                    method_data = {
                        'id': method.id,
                        'name': method.name,
                        'payment_type': method.payment_type,
                        'min_amount': float(method.min_amount),
                        'max_amount': float(method.max_amount),
                        'is_active': method.is_active,
                        'icon': getattr(method, 'icon', ''),
                        'description': getattr(method, 'description', ''),
                    }
                    
                    timeout = CacheStrategy.get_timeout('static')
                    multi_level_cache.set(method_key, method_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"支付方式预热失败 {method.id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"支付方式预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_betting_types(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热投注类型"""
        keys_warmed = 0
        errors = []
        
        try:
            from apps.betting.models import BetType
            
            bet_types = BetType.objects.filter(is_active=True)
            
            for bet_type in bet_types:
                try:
                    bet_type_key = f"bet_type:{bet_type.id}"
                    bet_type_data = {
                        'id': bet_type.id,
                        'name': bet_type.name,
                        'lottery_type': bet_type.lottery_type,
                        'description': getattr(bet_type, 'description', ''),
                        'is_active': bet_type.is_active,
                        'min_bet': float(getattr(bet_type, 'min_bet', 1)),
                        'max_bet': float(getattr(bet_type, 'max_bet', 10000)),
                    }
                    
                    timeout = CacheStrategy.get_timeout('static')
                    multi_level_cache.set(bet_type_key, bet_type_data, timeout)
                    keys_warmed += 1
                    
                except Exception as e:
                    errors.append(f"投注类型预热失败 {bet_type.id}: {e}")
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"投注类型预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_system_config(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热系统配置"""
        keys_warmed = 0
        errors = []
        
        try:
            from django.conf import settings
            
            # 系统配置
            system_config = {
                'site_name': getattr(settings, 'SITE_NAME', '彩票系统'),
                'version': getattr(settings, 'VERSION', '1.0.0'),
                'maintenance_mode': getattr(settings, 'MAINTENANCE_MODE', False),
                'debug': getattr(settings, 'DEBUG', False),
                'timezone': str(getattr(settings, 'TIME_ZONE', 'UTC')),
                'language_code': getattr(settings, 'LANGUAGE_CODE', 'zh-hans'),
            }
            
            multi_level_cache.set('system:config', system_config, 86400)
            keys_warmed += 1
            
            # API配置
            api_config = {
                'rate_limit': getattr(settings, 'API_RATE_LIMIT', 1000),
                'timeout': getattr(settings, 'API_TIMEOUT', 30),
                'max_retries': getattr(settings, 'API_MAX_RETRIES', 3),
                'cors_origins': getattr(settings, 'CORS_ALLOWED_ORIGINS', []),
            }
            
            multi_level_cache.set('api:config', api_config, 86400)
            keys_warmed += 1
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"系统配置预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}
    
    def _warmup_api_endpoints(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """预热API端点"""
        keys_warmed = 0
        errors = []
        
        try:
            from django.urls import get_resolver
            from django.conf import settings
            
            # 获取所有API端点
            resolver = get_resolver()
            api_endpoints = []
            
            def collect_urls(urlpatterns, prefix=''):
                for pattern in urlpatterns:
                    if hasattr(pattern, 'url_patterns'):
                        collect_urls(pattern.url_patterns, prefix + str(pattern.pattern))
                    elif hasattr(pattern, 'name') and pattern.name:
                        if prefix.startswith('/api/') or str(pattern.pattern).startswith('api/'):
                            api_endpoints.append({
                                'name': pattern.name,
                                'pattern': prefix + str(pattern.pattern),
                                'view': str(pattern.callback),
                            })
            
            collect_urls(resolver.url_patterns)
            
            # 缓存API端点信息
            multi_level_cache.set('api:endpoints', api_endpoints, 86400)
            keys_warmed += 1
            
            return {'keys_warmed': keys_warmed, 'errors': errors}
            
        except Exception as e:
            logger.error(f"API端点预热失败: {e}")
            return {'keys_warmed': 0, 'errors': [str(e)]}


class CacheInvalidationStrategy:
    """缓存失效策略"""
    
    def __init__(self):
        self.invalidation_rules = {
            'user_update': self._invalidate_user_cache,
            'match_update': self._invalidate_match_cache,
            'league_update': self._invalidate_league_cache,
            'team_update': self._invalidate_team_cache,
            'permission_update': self._invalidate_permission_cache,
            'payment_update': self._invalidate_payment_cache,
            'betting_update': self._invalidate_betting_cache,
        }
    
    def invalidate_by_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """根据事件类型失效缓存"""
        try:
            if event_type in self.invalidation_rules:
                self.invalidation_rules[event_type](event_data)
                return True
            else:
                logger.warning(f"未知的失效事件类型: {event_type}")
                return False
        except Exception as e:
            logger.error(f"缓存失效失败 {event_type}: {e}")
            return False
    
    def _invalidate_user_cache(self, event_data: Dict[str, Any]):
        """失效用户缓存"""
        user_id = event_data.get('user_id')
        if user_id:
            # 失效用户相关缓存
            user_keys = [
                CacheKeyManager.get_user_key(user_id, 'profile'),
                CacheKeyManager.get_permission_key(user_id),
                f"user:{user_id}:balance",
                f"user:{user_id}:bets",
            ]
            
            for key in user_keys:
                multi_level_cache.delete(key)
    
    def _invalidate_match_cache(self, event_data: Dict[str, Any]):
        """失效比赛缓存"""
        match_id = event_data.get('match_id')
        sport_type = event_data.get('sport_type', 'football')
        
        if match_id:
            # 失效比赛相关缓存
            match_keys = [
                CacheKeyManager.get_match_key(match_id, sport_type),
                f"match_odds:{sport_type}:{match_id}",
                f"match_stats:{sport_type}:{match_id}",
            ]
            
            for key in match_keys:
                multi_level_cache.delete(key)
    
    def _invalidate_league_cache(self, event_data: Dict[str, Any]):
        """失效联赛缓存"""
        league_id = event_data.get('league_id')
        
        if league_id:
            # 失效联赛相关缓存
            league_keys = [
                CacheKeyManager.get_league_key(league_id),
                f"league_matches:{league_id}",
                f"league_teams:{league_id}",
            ]
            
            for key in league_keys:
                multi_level_cache.delete(key)
    
    def _invalidate_team_cache(self, event_data: Dict[str, Any]):
        """失效球队缓存"""
        team_id = event_data.get('team_id')
        
        if team_id:
            # 失效球队相关缓存
            team_keys = [
                CacheKeyManager.get_team_key(team_id),
                f"team_matches:{team_id}",
                f"team_stats:{team_id}",
            ]
            
            for key in team_keys:
                multi_level_cache.delete(key)
    
    def _invalidate_permission_cache(self, event_data: Dict[str, Any]):
        """失效权限缓存"""
        # 失效所有用户权限缓存
        from apps.users.models import User
        
        user_ids = User.objects.filter(is_active=True).values_list('id', flat=True)
        for user_id in user_ids:
            permission_key = CacheKeyManager.get_permission_key(user_id)
            multi_level_cache.delete(permission_key)
    
    def _invalidate_payment_cache(self, event_data: Dict[str, Any]):
        """失效支付缓存"""
        user_id = event_data.get('user_id')
        
        if user_id:
            # 失效支付相关缓存
            payment_keys = [
                f"user:{user_id}:payments",
                f"user:{user_id}:balance",
                f"payment_methods:active",
            ]
            
            for key in payment_keys:
                multi_level_cache.delete(key)
    
    def _invalidate_betting_cache(self, event_data: Dict[str, Any]):
        """失效投注缓存"""
        user_id = event_data.get('user_id')
        
        if user_id:
            # 失效投注相关缓存
            betting_keys = [
                f"user:{user_id}:bets",
                f"user:{user_id}:bet_history",
                f"bet_types:active",
            ]
            
            for key in betting_keys:
                multi_level_cache.delete(key)


# 全局实例
enhanced_cache_warmup = EnhancedCacheWarmup()
cache_invalidation_strategy = CacheInvalidationStrategy()
