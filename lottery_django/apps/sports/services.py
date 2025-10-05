"""
体育数据同步服务
"""
import requests
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from django.core.cache import cache
from .models import (
    League, Team, FootballMatch, BasketballMatch,
    Bookmaker, Market, FootballMatchOdds, BasketballMatchOdds
)
from .utils import SportsDataUtils, CacheManager
import time

logger = logging.getLogger('lottery_django.sports')


class APIClient:
    """外部API客户端"""
    
    def __init__(self):
        self.token = getattr(settings, 'QUANSU_TOKEN', '')
        self.base_url = getattr(settings, 'QUANSU_BASE_URL', 'https://api.apiballs.com')
        self.timeout = getattr(settings, 'API_TIMEOUT', 120)
        self.headers = {
            'token': self.token,
            'Content-Type': 'application/json',
        }
    
    def get(self, endpoint: str, params: Dict = None) -> Dict:
        """发送GET请求"""
        if params is None:
            params = {}
        
        # 设置默认分页参数
        if 'per_page' not in params:
            params['per_page'] = 100
        
        url = f"{self.base_url}{endpoint}"
        if params:
            url += '?' + '&'.join([f"{k}={v}" for k, v in params.items()])
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                verify=True
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('status') != 'success':
                error_msg = result.get('message', '未知错误')
                logger.error(f'API返回错误: {error_msg}')
                raise Exception(f'API返回错误: {error_msg}')
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f'API请求失败: {e}')
            raise Exception(f'API请求失败: {e}')
        except json.JSONDecodeError as e:
            logger.error(f'API响应解析失败: {e}')
            raise Exception(f'API响应解析失败: {e}')
    
    def use_stable_domain(self):
        """使用稳定域名"""
        self.base_url = 'https://stable.apiballs.com'
    
    def use_main_domain(self):
        """使用主域名"""
        self.base_url = 'https://api.apiballs.com'


class DataSyncService:
    """数据同步服务"""
    
    def __init__(self):
        self.api_client = APIClient()
        self.sync_stats = {
            'leagues_created': 0,
            'leagues_updated': 0,
            'teams_created': 0,
            'teams_updated': 0,
            'matches_created': 0,
            'matches_updated': 0,
            'odds_created': 0,
            'odds_updated': 0,
            'errors': []
        }
    
    def sync_football_matches(self, params: Dict = None) -> Dict:
        """同步足球比赛数据"""
        if params is None:
            params = {}
        
        try:
            # 设置基础参数
            base_params = self._get_base_params('football')
            base_params.update(params)
            
            # 获取比赛数据
            result = self.api_client.get('/football/v5/matches', base_params)
            
            if not result or 'data' not in result:
                return {'success': False, 'message': '没有获取到比赛数据'}
            
            matches_data = result['data']
            
            # 处理比赛数据
            processed_count = 0
            for match_data in matches_data:
                try:
                    self._process_football_match(match_data)
                    processed_count += 1
                except Exception as e:
                    logger.error(f'处理足球比赛数据失败: {e}')
                    self.sync_stats['errors'].append(f'足球比赛处理失败: {e}')
            
            return {
                'success': True,
                'message': f'成功处理 {processed_count} 条足球比赛数据',
                'stats': self.sync_stats
            }
            
        except Exception as e:
            logger.error(f'同步足球比赛数据失败: {e}')
            return {'success': False, 'message': f'同步失败: {e}'}
    
    def sync_basketball_matches(self, params: Dict = None) -> Dict:
        """同步篮球比赛数据"""
        if params is None:
            params = {}
        
        try:
            # 设置基础参数
            base_params = self._get_base_params('basketball')
            base_params.update(params)
            
            # 获取比赛数据
            result = self.api_client.get('/basketball/v5/matches', base_params)
            
            if not result or 'data' not in result:
                return {'success': False, 'message': '没有获取到比赛数据'}
            
            matches_data = result['data']
            
            # 处理比赛数据
            processed_count = 0
            for match_data in matches_data:
                try:
                    self._process_basketball_match(match_data)
                    processed_count += 1
                except Exception as e:
                    logger.error(f'处理篮球比赛数据失败: {e}')
                    self.sync_stats['errors'].append(f'篮球比赛处理失败: {e}')
            
            return {
                'success': True,
                'message': f'成功处理 {processed_count} 条篮球比赛数据',
                'stats': self.sync_stats
            }
            
        except Exception as e:
            logger.error(f'同步篮球比赛数据失败: {e}')
            return {'success': False, 'message': f'同步失败: {e}'}
    
    def sync_football_odds(self, params: Dict = None) -> Dict:
        """同步足球赔率数据"""
        if params is None:
            params = {}
        
        try:
            # 设置基础参数
            base_params = {
                'include': 'bookmaker;market;',
                'per_page': 100
            }
            base_params.update(params)
            
            # 获取赔率数据
            result = self.api_client.get('/football/v5/odds', base_params)
            
            if not result or 'data' not in result:
                return {'success': False, 'message': '没有获取到赔率数据'}
            
            odds_data = result['data']
            
            # 处理赔率数据
            processed_count = 0
            for odds_item in odds_data:
                try:
                    self._process_football_odds(odds_item)
                    processed_count += 1
                except Exception as e:
                    logger.error(f'处理足球赔率数据失败: {e}')
                    self.sync_stats['errors'].append(f'足球赔率处理失败: {e}')
            
            return {
                'success': True,
                'message': f'成功处理 {processed_count} 条足球赔率数据',
                'stats': self.sync_stats
            }
            
        except Exception as e:
            logger.error(f'同步足球赔率数据失败: {e}')
            return {'success': False, 'message': f'同步失败: {e}'}
    
    def sync_basketball_odds(self, params: Dict = None) -> Dict:
        """同步篮球赔率数据"""
        if params is None:
            params = {}
        
        try:
            # 设置基础参数
            base_params = {
                'include': 'bookmaker;market;',
                'per_page': 100
            }
            base_params.update(params)
            
            # 获取赔率数据
            result = self.api_client.get('/basketball/v5/odds', base_params)
            
            if not result or 'data' not in result:
                return {'success': False, 'message': '没有获取到赔率数据'}
            
            odds_data = result['data']
            
            # 处理赔率数据
            processed_count = 0
            for odds_item in odds_data:
                try:
                    self._process_basketball_odds(odds_item)
                    processed_count += 1
                except Exception as e:
                    logger.error(f'处理篮球赔率数据失败: {e}')
                    self.sync_stats['errors'].append(f'篮球赔率处理失败: {e}')
            
            return {
                'success': True,
                'message': f'成功处理 {processed_count} 条篮球赔率数据',
                'stats': self.sync_stats
            }
            
        except Exception as e:
            logger.error(f'同步篮球赔率数据失败: {e}')
            return {'success': False, 'message': f'同步失败: {e}'}
    
    def _get_base_params(self, sport_type: str) -> Dict:
        """获取基础参数"""
        # 更新拉取时间（5分钟前）
        update_at = int((timezone.now() - timedelta(minutes=5)).timestamp())
        
        base_params = {
            'per_page': 100,
            'updated_at': update_at
        }
        
        return base_params
    
    def _process_football_match(self, match_data: Dict):
        """处理足球比赛数据"""
        with transaction.atomic():
            # 解析比赛数据
            parsed_data = SportsDataUtils.parse_football_match_data(match_data)
            
            # 获取或创建联赛
            league = self._get_or_create_league(parsed_data.get('league_id'), 'football', match_data.get('league', {}))
            
            # 获取或创建球队
            home_team = self._get_or_create_team(parsed_data.get('home_team_id'), 'football', match_data.get('homeTeam', {}))
            away_team = self._get_or_create_team(parsed_data.get('away_team_id'), 'football', match_data.get('awayTeam', {}))
            
            # 获取或创建比赛
            match, created = FootballMatch.objects.get_or_create(
                match_id=parsed_data['match_id'],
                defaults={
                    'league': league,
                    'home_team': home_team,
                    'away_team': away_team,
                    'start_time': parsed_data['start_time'],
                    'status_id': parsed_data['status_id'],
                    'status': parsed_data['status'],
                    'home_score': parsed_data['home_score'],
                    'away_score': parsed_data['away_score'],
                    'half_home_score': parsed_data['half_home_score'],
                    'half_away_score': parsed_data['half_away_score'],
                    'referee': parsed_data['referee'],
                    'venue': parsed_data['venue'],
                    'season': parsed_data['season'],
                    'stage': parsed_data['stage'],
                    'round': parsed_data['round'],
                    'group': parsed_data['group'],
                    'betting_status': 'open',
                    'is_live': parsed_data['status_id'] == 1,
                    'is_finished': parsed_data['status_id'] == 10,
                }
            )
            
            if not created:
                # 更新现有比赛
                match.start_time = parsed_data['start_time']
                match.status_id = parsed_data['status_id']
                match.status = parsed_data['status']
                match.home_score = parsed_data['home_score']
                match.away_score = parsed_data['away_score']
                match.half_home_score = parsed_data['half_home_score']
                match.half_away_score = parsed_data['half_away_score']
                match.referee = parsed_data['referee']
                match.venue = parsed_data['venue']
                match.season = parsed_data['season']
                match.stage = parsed_data['stage']
                match.round = parsed_data['round']
                match.group = parsed_data['group']
                match.is_live = parsed_data['status_id'] == 1
                match.is_finished = parsed_data['status_id'] == 10
                match.save()
                self.sync_stats['matches_updated'] += 1
            else:
                self.sync_stats['matches_created'] += 1
            
            # 清除缓存
            CacheManager.clear_match_cache(match.match_id, 'football')
    
    def _process_basketball_match(self, match_data: Dict):
        """处理篮球比赛数据"""
        with transaction.atomic():
            # 解析比赛数据
            parsed_data = SportsDataUtils.parse_basketball_match_data(match_data)
            
            # 获取或创建联赛
            league = self._get_or_create_league(parsed_data.get('league_id'), 'basketball', match_data.get('league', {}))
            
            # 获取或创建球队
            home_team = self._get_or_create_team(parsed_data.get('home_team_id'), 'basketball', match_data.get('homeTeam', {}))
            away_team = self._get_or_create_team(parsed_data.get('away_team_id'), 'basketball', match_data.get('awayTeam', {}))
            
            # 获取或创建比赛
            match, created = BasketballMatch.objects.get_or_create(
                match_id=parsed_data['match_id'],
                defaults={
                    'league': league,
                    'home_team': home_team,
                    'away_team': away_team,
                    'start_time': parsed_data['start_time'],
                    'status_id': parsed_data['status_id'],
                    'status': parsed_data['status'],
                    'home_score': parsed_data['home_score'],
                    'away_score': parsed_data['away_score'],
                    'home_q1_score': parsed_data['home_q1_score'],
                    'away_q1_score': parsed_data['away_q1_score'],
                    'home_q2_score': parsed_data['home_q2_score'],
                    'away_q2_score': parsed_data['away_q2_score'],
                    'home_q3_score': parsed_data['home_q3_score'],
                    'away_q3_score': parsed_data['away_q3_score'],
                    'home_q4_score': parsed_data['home_q4_score'],
                    'away_q4_score': parsed_data['away_q4_score'],
                    'referee': parsed_data['referee'],
                    'venue': parsed_data['venue'],
                    'season': parsed_data['season'],
                    'stage': parsed_data['stage'],
                    'round': parsed_data['round'],
                    'group': parsed_data['group'],
                    'betting_status': 'open',
                    'is_live': parsed_data['status_id'] == 1,
                    'is_finished': parsed_data['status_id'] == 10,
                }
            )
            
            if not created:
                # 更新现有比赛
                match.start_time = parsed_data['start_time']
                match.status_id = parsed_data['status_id']
                match.status = parsed_data['status']
                match.home_score = parsed_data['home_score']
                match.away_score = parsed_data['away_score']
                match.home_q1_score = parsed_data['home_q1_score']
                match.away_q1_score = parsed_data['away_q1_score']
                match.home_q2_score = parsed_data['home_q2_score']
                match.away_q2_score = parsed_data['away_q2_score']
                match.home_q3_score = parsed_data['home_q3_score']
                match.away_q3_score = parsed_data['away_q3_score']
                match.home_q4_score = parsed_data['home_q4_score']
                match.away_q4_score = parsed_data['away_q4_score']
                match.referee = parsed_data['referee']
                match.venue = parsed_data['venue']
                match.season = parsed_data['season']
                match.stage = parsed_data['stage']
                match.round = parsed_data['round']
                match.group = parsed_data['group']
                match.is_live = parsed_data['status_id'] == 1
                match.is_finished = parsed_data['status_id'] == 10
                match.save()
                self.sync_stats['matches_updated'] += 1
            else:
                self.sync_stats['matches_created'] += 1
            
            # 清除缓存
            CacheManager.clear_match_cache(match.match_id, 'basketball')
    
    def _process_football_odds(self, odds_data: Dict):
        """处理足球赔率数据"""
        with transaction.atomic():
            # 解析赔率数据
            parsed_data = SportsDataUtils.parse_odds_data(odds_data)
            
            # 获取比赛
            try:
                match = FootballMatch.objects.get(match_id=odds_data.get('match_id'))
            except FootballMatch.DoesNotExist:
                logger.warning(f'足球比赛不存在: {odds_data.get("match_id")}')
                return
            
            # 获取或创建博彩公司
            bookmaker = self._get_or_create_bookmaker(parsed_data['bookmaker_id'], odds_data.get('bookmaker', {}))
            
            # 获取或创建投注市场
            market = self._get_or_create_market(parsed_data['market_id'], 'football', odds_data.get('market', {}))
            
            # 获取或创建赔率
            odds, created = FootballMatchOdds.objects.get_or_create(
                match=match,
                bookmaker=bookmaker,
                market=market,
                defaults={
                    'odds': parsed_data['odds'],
                    'status': parsed_data['status'],
                }
            )
            
            if not created:
                # 更新现有赔率
                odds.odds = parsed_data['odds']
                odds.status = parsed_data['status']
                odds.save()
                self.sync_stats['odds_updated'] += 1
            else:
                self.sync_stats['odds_created'] += 1
            
            # 清除缓存
            CacheManager.clear_odds_cache(match.match_id, bookmaker.bookmaker_id, market.market_id)
    
    def _process_basketball_odds(self, odds_data: Dict):
        """处理篮球赔率数据"""
        with transaction.atomic():
            # 解析赔率数据
            parsed_data = SportsDataUtils.parse_odds_data(odds_data)
            
            # 获取比赛
            try:
                match = BasketballMatch.objects.get(match_id=odds_data.get('match_id'))
            except BasketballMatch.DoesNotExist:
                logger.warning(f'篮球比赛不存在: {odds_data.get("match_id")}')
                return
            
            # 获取或创建博彩公司
            bookmaker = self._get_or_create_bookmaker(parsed_data['bookmaker_id'], odds_data.get('bookmaker', {}))
            
            # 获取或创建投注市场
            market = self._get_or_create_market(parsed_data['market_id'], 'basketball', odds_data.get('market', {}))
            
            # 获取或创建赔率
            odds, created = BasketballMatchOdds.objects.get_or_create(
                match=match,
                bookmaker=bookmaker,
                market=market,
                defaults={
                    'odds': parsed_data['odds'],
                    'status': parsed_data['status'],
                }
            )
            
            if not created:
                # 更新现有赔率
                odds.odds = parsed_data['odds']
                odds.status = parsed_data['status']
                odds.save()
                self.sync_stats['odds_updated'] += 1
            else:
                self.sync_stats['odds_created'] += 1
            
            # 清除缓存
            CacheManager.clear_odds_cache(match.match_id, bookmaker.bookmaker_id, market.market_id)
    
    def _get_or_create_league(self, league_id: str, sport_type: str, league_data: Dict) -> League:
        """获取或创建联赛"""
        if not league_id:
            return None
        
        league, created = League.objects.get_or_create(
            league_id=league_id,
            defaults={
                'name': league_data.get('name', ''),
                'name_en': league_data.get('name_en', ''),
                'country': league_data.get('country', ''),
                'sport_type': sport_type,
                'logo': league_data.get('logo', ''),
                'status': 'active',
            }
        )
        
        if created:
            self.sync_stats['leagues_created'] += 1
        else:
            self.sync_stats['leagues_updated'] += 1
        
        return league
    
    def _get_or_create_team(self, team_id: str, sport_type: str, team_data: Dict) -> Team:
        """获取或创建球队"""
        if not team_id:
            return None
        
        team, created = Team.objects.get_or_create(
            team_id=team_id,
            defaults={
                'name': team_data.get('name', ''),
                'name_en': team_data.get('name_en', ''),
                'short_name': team_data.get('short_name', ''),
                'country': team_data.get('country', ''),
                'sport_type': sport_type,
                'logo': team_data.get('logo', ''),
                'founded_year': team_data.get('founded_year'),
                'venue': team_data.get('venue', ''),
                'status': 'active',
            }
        )
        
        if created:
            self.sync_stats['teams_created'] += 1
        else:
            self.sync_stats['teams_updated'] += 1
        
        return team
    
    def _get_or_create_bookmaker(self, bookmaker_id: str, bookmaker_data: Dict) -> Bookmaker:
        """获取或创建博彩公司"""
        if not bookmaker_id:
            return None
        
        bookmaker, created = Bookmaker.objects.get_or_create(
            bookmaker_id=bookmaker_id,
            defaults={
                'name': bookmaker_data.get('name', ''),
                'name_en': bookmaker_data.get('name_en', ''),
                'logo': bookmaker_data.get('logo', ''),
                'website': bookmaker_data.get('website', ''),
                'status': 'active',
            }
        )
        
        return bookmaker
    
    def _get_or_create_market(self, market_id: str, sport_type: str, market_data: Dict) -> Market:
        """获取或创建投注市场"""
        if not market_id:
            return None
        
        market, created = Market.objects.get_or_create(
            market_id=market_id,
            defaults={
                'name': market_data.get('name', ''),
                'name_en': market_data.get('name_en', ''),
                'sport_type': sport_type,
                'market_type': market_data.get('market_type', '1x2'),
                'description': market_data.get('description', ''),
                'status': 'active',
            }
        )
        
        return market
    
    def get_sync_stats(self) -> Dict:
        """获取同步统计信息"""
        return self.sync_stats.copy()
    
    def reset_sync_stats(self):
        """重置同步统计信息"""
        self.sync_stats = {
            'leagues_created': 0,
            'leagues_updated': 0,
            'teams_created': 0,
            'teams_updated': 0,
            'matches_created': 0,
            'matches_updated': 0,
            'odds_created': 0,
            'odds_updated': 0,
            'errors': []
        }


class RetryMechanism:
    """重试机制"""
    
    def __init__(self, max_retries: int = 3, delay: float = 1.0, backoff_factor: float = 2.0):
        self.max_retries = max_retries
        self.delay = delay
        self.backoff_factor = backoff_factor
    
    def execute_with_retry(self, func, *args, **kwargs):
        """执行带重试的函数"""
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries:
                    wait_time = self.delay * (self.backoff_factor ** attempt)
                    logger.warning(f'第 {attempt + 1} 次尝试失败: {e}, {wait_time}秒后重试')
                    time.sleep(wait_time)
                else:
                    logger.error(f'所有重试都失败了: {e}')
        
        raise last_exception
