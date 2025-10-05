"""
缓存预热服务
"""
import logging
from typing import List, Dict, Any, Optional
from django.core.cache import cache
from django.utils import timezone
from .managers import CacheKeyManager, CacheManager, CacheStrategy
from apps.sports.models import FootballMatch, BasketballMatch, League, Team
from apps.users.models import User
from apps.permissions.models import PermissionGroup, PermissionRule
import time

logger = logging.getLogger('lottery_django.cache')


class CacheWarmupService:
    """缓存预热服务"""
    
    def __init__(self):
        self.cache_manager = CacheManager()
        self.warmup_stats = {
            'total_keys': 0,
            'successful_keys': 0,
            'failed_keys': 0,
            'start_time': None,
            'end_time': None,
            'duration': 0,
        }
    
    def warmup_all(self) -> Dict[str, Any]:
        """预热所有缓存"""
        self.warmup_stats['start_time'] = timezone.now()
        
        try:
            # 预热各种类型的缓存
            self.warmup_leagues()
            self.warmup_teams()
            self.warmup_matches()
            self.warmup_permissions()
            self.warmup_user_data()
            
            self.warmup_stats['end_time'] = timezone.now()
            self.warmup_stats['duration'] = (
                self.warmup_stats['end_time'] - self.warmup_stats['start_time']
            ).total_seconds()
            
            logger.info(f"缓存预热完成: {self.warmup_stats}")
            return {
                'success': True,
                'message': '缓存预热完成',
                'stats': self.warmup_stats
            }
            
        except Exception as e:
            logger.error(f"缓存预热失败: {e}")
            return {
                'success': False,
                'message': f'缓存预热失败: {e}',
                'stats': self.warmup_stats
            }
    
    def warmup_leagues(self):
        """预热联赛缓存"""
        logger.info("开始预热联赛缓存...")
        
        leagues = League.objects.all()
        for league in leagues:
            try:
                cache_key = CacheKeyManager.get_league_key(league.league_id)
                cache_data = {
                    'id': league.id,
                    'league_id': league.league_id,
                    'name': league.name,
                    'name_en': league.name_en,
                    'country': league.country,
                    'sport_type': league.sport_type,
                    'logo': league.logo,
                    'status': league.status,
                }
                
                timeout = CacheStrategy.get_timeout('league')
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热联赛缓存失败 {league.league_id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
    
    def warmup_teams(self):
        """预热球队缓存"""
        logger.info("开始预热球队缓存...")
        
        teams = Team.objects.all()
        for team in teams:
            try:
                cache_key = CacheKeyManager.get_team_key(team.team_id)
                cache_data = {
                    'id': team.id,
                    'team_id': team.team_id,
                    'name': team.name,
                    'name_en': team.name_en,
                    'short_name': team.short_name,
                    'country': team.country,
                    'sport_type': team.sport_type,
                    'logo': team.logo,
                    'founded_year': team.founded_year,
                    'venue': team.venue,
                    'status': team.status,
                }
                
                timeout = CacheStrategy.get_timeout('team')
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热球队缓存失败 {team.team_id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
    
    def warmup_matches(self):
        """预热比赛缓存"""
        logger.info("开始预热比赛缓存...")
        
        # 预热足球比赛
        football_matches = FootballMatch.objects.select_related(
            'league', 'home_team', 'away_team'
        ).filter(is_finished=False)[:100]  # 只预热最近100场未结束的比赛
        
        for match in football_matches:
            try:
                cache_key = CacheKeyManager.get_match_key(match.match_id, 'football')
                cache_data = {
                    'id': match.id,
                    'match_id': match.match_id,
                    'league': {
                        'id': match.league.id,
                        'name': match.league.name,
                    },
                    'home_team': {
                        'id': match.home_team.id,
                        'name': match.home_team.name,
                        'logo': match.home_team.logo,
                    },
                    'away_team': {
                        'id': match.away_team.id,
                        'name': match.away_team.name,
                        'logo': match.away_team.logo,
                    },
                    'start_time': match.start_time.isoformat(),
                    'status_id': match.status_id,
                    'status': match.status,
                    'home_score': match.home_score,
                    'away_score': match.away_score,
                    'betting_status': match.betting_status,
                    'is_live': match.is_live,
                    'is_finished': match.is_finished,
                }
                
                timeout = CacheStrategy.get_match_timeout(
                    'live' if match.is_live else 'upcoming'
                )
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热足球比赛缓存失败 {match.match_id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
        
        # 预热篮球比赛
        basketball_matches = BasketballMatch.objects.select_related(
            'league', 'home_team', 'away_team'
        ).filter(is_finished=False)[:100]  # 只预热最近100场未结束的比赛
        
        for match in basketball_matches:
            try:
                cache_key = CacheKeyManager.get_match_key(match.match_id, 'basketball')
                cache_data = {
                    'id': match.id,
                    'match_id': match.match_id,
                    'league': {
                        'id': match.league.id,
                        'name': match.league.name,
                    },
                    'home_team': {
                        'id': match.home_team.id,
                        'name': match.home_team.name,
                        'logo': match.home_team.logo,
                    },
                    'away_team': {
                        'id': match.away_team.id,
                        'name': match.away_team.name,
                        'logo': match.away_team.logo,
                    },
                    'start_time': match.start_time.isoformat(),
                    'status_id': match.status_id,
                    'status': match.status,
                    'home_score': match.home_score,
                    'away_score': match.away_score,
                    'betting_status': match.betting_status,
                    'is_live': match.is_live,
                    'is_finished': match.is_finished,
                }
                
                timeout = CacheStrategy.get_match_timeout(
                    'live' if match.is_live else 'upcoming'
                )
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热篮球比赛缓存失败 {match.match_id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
    
    def warmup_permissions(self):
        """预热权限缓存"""
        logger.info("开始预热权限缓存...")
        
        # 预热权限组
        permission_groups = PermissionGroup.objects.all()
        for group in permission_groups:
            try:
                cache_key = f"permission_group:{group.id}"
                cache_data = {
                    'id': group.id,
                    'name': group.name,
                    'description': group.description,
                    'rules': group.rules,
                    'status': group.status,
                }
                
                timeout = CacheStrategy.get_timeout('permission')
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热权限组缓存失败 {group.id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
        
        # 预热权限规则
        permission_rules = PermissionRule.objects.all()
        for rule in permission_rules:
            try:
                cache_key = f"permission_rule:{rule.id}"
                cache_data = {
                    'id': rule.id,
                    'name': rule.name,
                    'title': rule.title,
                    'url': rule.url,
                    'type': rule.type,
                    'status': rule.status,
                }
                
                timeout = CacheStrategy.get_timeout('permission')
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热权限规则缓存失败 {rule.id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
    
    def warmup_user_data(self):
        """预热用户数据缓存"""
        logger.info("开始预热用户数据缓存...")
        
        # 预热活跃用户数据
        active_users = User.objects.filter(is_active=True)[:100]  # 只预热前100个活跃用户
        
        for user in active_users:
            try:
                cache_key = CacheKeyManager.get_user_key(user.id, 'profile')
                cache_data = {
                    'id': user.id,
                    'username': user.username,
                    'nickname': user.nickname,
                    'email': user.email,
                    'mobile': user.mobile,
                    'avatar': user.avatar,
                    'money': float(user.money),
                    'score': user.score,
                    'status': user.status,
                    'group_id': user.group_id,
                    'is_active': user.is_active,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                }
                
                timeout = CacheStrategy.get_user_timeout(
                    'admin' if user.is_superuser else 'normal'
                )
                self.cache_manager.set(cache_key, cache_data, timeout)
                self.warmup_stats['successful_keys'] += 1
                
            except Exception as e:
                logger.error(f"预热用户数据缓存失败 {user.id}: {e}")
                self.warmup_stats['failed_keys'] += 1
            
            self.warmup_stats['total_keys'] += 1
    
    def warmup_specific_data(self, data_type: str, filters: Optional[Dict] = None):
        """预热特定类型的数据"""
        logger.info(f"开始预热特定数据: {data_type}")
        
        if data_type == 'leagues':
            self.warmup_leagues()
        elif data_type == 'teams':
            self.warmup_teams()
        elif data_type == 'matches':
            self.warmup_matches()
        elif data_type == 'permissions':
            self.warmup_permissions()
        elif data_type == 'users':
            self.warmup_user_data()
        else:
            logger.warning(f"未知的数据类型: {data_type}")
    
    def get_warmup_stats(self) -> Dict[str, Any]:
        """获取预热统计信息"""
        return self.warmup_stats.copy()
    
    def reset_warmup_stats(self):
        """重置预热统计信息"""
        self.warmup_stats = {
            'total_keys': 0,
            'successful_keys': 0,
            'failed_keys': 0,
            'start_time': None,
            'end_time': None,
            'duration': 0,
        }


class CachePreloader:
    """缓存预加载器"""
    
    def __init__(self):
        self.cache_manager = CacheManager()
    
    def preload_user_permissions(self, user_id: int):
        """预加载用户权限"""
        try:
            from apps.permissions.utils import PermissionChecker
            
            permission_checker = PermissionChecker()
            permissions = permission_checker.get_user_permissions(user_id)
            
            cache_key = CacheKeyManager.get_permission_key(user_id)
            timeout = CacheStrategy.get_timeout('permission')
            
            self.cache_manager.set(cache_key, permissions, timeout)
            logger.info(f"预加载用户权限成功: {user_id}")
            
        except Exception as e:
            logger.error(f"预加载用户权限失败 {user_id}: {e}")
    
    def preload_match_odds(self, match_id: str, sport_type: str = 'football'):
        """预加载比赛赔率"""
        try:
            from apps.sports.models import FootballMatchOdds, BasketballMatchOdds
            
            if sport_type == 'football':
                odds_queryset = FootballMatchOdds.objects.select_related(
                    'bookmaker', 'market'
                ).filter(match__match_id=match_id)
            else:
                odds_queryset = BasketballMatchOdds.objects.select_related(
                    'bookmaker', 'market'
                ).filter(match__match_id=match_id)
            
            odds_data = []
            for odds in odds_queryset:
                odds_data.append({
                    'id': odds.id,
                    'bookmaker': {
                        'id': odds.bookmaker.id,
                        'name': odds.bookmaker.name,
                        'logo': odds.bookmaker.logo,
                    },
                    'market': {
                        'id': odds.market.id,
                        'name': odds.market.name,
                        'market_type': odds.market.market_type,
                    },
                    'odds': odds.odds,
                    'status': odds.status,
                    'update_time': odds.odds_update_time.isoformat(),
                })
            
            cache_key = f"match_odds:{sport_type}:{match_id}"
            timeout = CacheStrategy.get_timeout('odds')
            
            self.cache_manager.set(cache_key, odds_data, timeout)
            logger.info(f"预加载比赛赔率成功: {match_id}")
            
        except Exception as e:
            logger.error(f"预加载比赛赔率失败 {match_id}: {e}")
    
    def preload_team_statistics(self, team_id: str, sport_type: str = 'football'):
        """预加载球队统计"""
        try:
            from apps.sports.utils import SportsDataUtils
            
            if sport_type == 'football':
                matches = FootballMatch.objects.filter(
                    models.Q(home_team_id=team_id) | models.Q(away_team_id=team_id),
                    is_finished=True
                ).order_by('-start_time')[:20]
            else:
                matches = BasketballMatch.objects.filter(
                    models.Q(home_team_id=team_id) | models.Q(away_team_id=team_id),
                    is_finished=True
                ).order_by('-start_time')[:20]
            
            stats = SportsDataUtils.calculate_win_rate(matches, team_id)
            form = SportsDataUtils.get_team_form(matches, team_id)
            
            cache_data = {
                'statistics': stats,
                'form': form,
                'matches_count': len(matches),
            }
            
            cache_key = f"team_stats:{sport_type}:{team_id}"
            timeout = CacheStrategy.get_timeout('team')
            
            self.cache_manager.set(cache_key, cache_data, timeout)
            logger.info(f"预加载球队统计成功: {team_id}")
            
        except Exception as e:
            logger.error(f"预加载球队统计失败 {team_id}: {e}")


# 全局缓存预热服务实例
cache_warmup_service = CacheWarmupService()
cache_preloader = CachePreloader()
