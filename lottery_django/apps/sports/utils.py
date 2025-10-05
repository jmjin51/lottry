"""
体育数据工具函数
"""
from django.core.cache import cache
from django.utils import timezone
from decimal import Decimal
import json
import logging

logger = logging.getLogger('lottery_django.sports')


class SportsDataUtils:
    """体育数据工具类"""
    
    @staticmethod
    def parse_match_data(match_data, sport_type='football'):
        """解析比赛数据"""
        try:
            if sport_type == 'football':
                return SportsDataUtils.parse_football_match_data(match_data)
            elif sport_type == 'basketball':
                return SportsDataUtils.parse_basketball_match_data(match_data)
            else:
                raise ValueError(f"Unsupported sport type: {sport_type}")
        except Exception as e:
            logger.error(f"Error parsing match data: {e}")
            return None
    
    @staticmethod
    def parse_football_match_data(match_data):
        """解析足球比赛数据"""
        return {
            'match_id': match_data.get('id'),
            'league_id': match_data.get('league', {}).get('id'),
            'home_team_id': match_data.get('homeTeam', {}).get('id'),
            'away_team_id': match_data.get('awayTeam', {}).get('id'),
            'start_time': match_data.get('startAt'),
            'status_id': match_data.get('status', {}).get('id', 0),
            'status': match_data.get('status', {}),
            'home_score': match_data.get('homeScore'),
            'away_score': match_data.get('awayScore'),
            'half_home_score': match_data.get('halfHomeScore'),
            'half_away_score': match_data.get('halfAwayScore'),
            'referee': match_data.get('referee', {}),
            'venue': match_data.get('venue', {}),
            'season': match_data.get('season', {}),
            'stage': match_data.get('stage', {}),
            'round': match_data.get('round', {}),
            'group': match_data.get('group', {}),
        }
    
    @staticmethod
    def parse_basketball_match_data(match_data):
        """解析篮球比赛数据"""
        return {
            'match_id': match_data.get('id'),
            'league_id': match_data.get('league', {}).get('id'),
            'home_team_id': match_data.get('homeTeam', {}).get('id'),
            'away_team_id': match_data.get('awayTeam', {}).get('id'),
            'start_time': match_data.get('startAt'),
            'status_id': match_data.get('status', {}).get('id', 0),
            'status': match_data.get('status', {}),
            'home_score': match_data.get('homeScore'),
            'away_score': match_data.get('awayScore'),
            'home_q1_score': match_data.get('homeQ1Score'),
            'away_q1_score': match_data.get('awayQ1Score'),
            'home_q2_score': match_data.get('homeQ2Score'),
            'away_q2_score': match_data.get('awayQ2Score'),
            'home_q3_score': match_data.get('homeQ3Score'),
            'away_q3_score': match_data.get('awayQ3Score'),
            'home_q4_score': match_data.get('homeQ4Score'),
            'away_q4_score': match_data.get('awayQ4Score'),
            'referee': match_data.get('referee', {}),
            'venue': match_data.get('venue', {}),
            'season': match_data.get('season', {}),
            'stage': match_data.get('stage', {}),
            'round': match_data.get('round', {}),
            'group': match_data.get('group', {}),
        }
    
    @staticmethod
    def parse_odds_data(odds_data):
        """解析赔率数据"""
        try:
            return {
                'bookmaker_id': odds_data.get('bookmaker', {}).get('id'),
                'market_id': odds_data.get('market', {}).get('id'),
                'odds': odds_data.get('odds', {}),
                'status': odds_data.get('status', 'active'),
            }
        except Exception as e:
            logger.error(f"Error parsing odds data: {e}")
            return None
    
    @staticmethod
    def get_match_status_text(status_id):
        """获取比赛状态文本"""
        status_map = {
            0: '未开始',
            1: '进行中',
            2: '已结束',
            3: '延期',
            4: '取消',
            5: '中断',
            6: '暂停',
            7: '半场休息',
            8: '加时',
            9: '点球',
            10: '已结束',
        }
        return status_map.get(status_id, '未知状态')
    
    @staticmethod
    def calculate_handicap_result(home_score, away_score, handicap):
        """计算让球结果"""
        if home_score is None or away_score is None:
            return None
        
        adjusted_home_score = home_score + handicap
        if adjusted_home_score > away_score:
            return 'home_win'
        elif adjusted_home_score < away_score:
            return 'away_win'
        else:
            return 'draw'
    
    @staticmethod
    def calculate_over_under_result(home_score, away_score, total_goals):
        """计算大小球结果"""
        if home_score is None or away_score is None:
            return None
        
        total_score = home_score + away_score
        if total_score > total_goals:
            return 'over'
        elif total_score < total_goals:
            return 'under'
        else:
            return 'draw'
    
    @staticmethod
    def get_team_form(matches, team_id, limit=5):
        """获取球队状态"""
        if not matches:
            return []
        
        form = []
        for match in matches[:limit]:
            if match.home_team_id == team_id:
                if match.home_score > match.away_score:
                    form.append('W')
                elif match.home_score < match.away_score:
                    form.append('L')
                else:
                    form.append('D')
            elif match.away_team_id == team_id:
                if match.away_score > match.home_score:
                    form.append('W')
                elif match.away_score < match.home_score:
                    form.append('L')
                else:
                    form.append('D')
        
        return form
    
    @staticmethod
    def calculate_win_rate(matches, team_id):
        """计算胜率"""
        if not matches:
            return {'win': 0, 'draw': 0, 'lose': 0, 'win_rate': 0}
        
        win = draw = lose = 0
        for match in matches:
            if match.home_team_id == team_id:
                if match.home_score > match.away_score:
                    win += 1
                elif match.home_score < match.away_score:
                    lose += 1
                else:
                    draw += 1
            elif match.away_team_id == team_id:
                if match.away_score > match.home_score:
                    win += 1
                elif match.away_score < match.home_score:
                    lose += 1
                else:
                    draw += 1
        
        total = win + draw + lose
        win_rate = (win / total * 100) if total > 0 else 0
        
        return {
            'win': win,
            'draw': draw,
            'lose': lose,
            'win_rate': round(win_rate, 2)
        }


class OddsCalculator:
    """赔率计算器"""
    
    @staticmethod
    def calculate_implied_probability(odds):
        """计算隐含概率"""
        try:
            if isinstance(odds, (int, float)) and odds > 0:
                return 1 / odds
            return 0
        except (TypeError, ValueError, ZeroDivisionError):
            return 0
    
    @staticmethod
    def calculate_margin(odds_list):
        """计算博彩公司利润率"""
        try:
            total_probability = sum(
                OddsCalculator.calculate_implied_probability(odds) 
                for odds in odds_list if odds
            )
            return total_probability - 1 if total_probability > 0 else 0
        except Exception:
            return 0
    
    @staticmethod
    def calculate_fair_odds(odds_list):
        """计算公平赔率"""
        try:
            margin = OddsCalculator.calculate_margin(odds_list)
            if margin > 0:
                return [odds / (1 + margin) for odds in odds_list if odds]
            return odds_list
        except Exception:
            return odds_list
    
    @staticmethod
    def calculate_kelly_criterion(probability, odds, bankroll):
        """计算凯利公式"""
        try:
            if not all([probability, odds, bankroll]) or probability <= 0 or odds <= 0 or bankroll <= 0:
                return 0
            
            b = odds - 1  # 净赔率
            p = probability  # 真实概率
            q = 1 - p  # 失败概率
            
            kelly = (b * p - q) / b
            return max(0, min(kelly, 0.25))  # 限制在0-25%之间
        except Exception:
            return 0


class CacheManager:
    """缓存管理器"""
    
    @staticmethod
    def get_match_cache_key(match_id, sport_type='football'):
        """获取比赛缓存键"""
        return f"sports:match:{sport_type}:{match_id}"
    
    @staticmethod
    def get_odds_cache_key(match_id, bookmaker_id, market_id):
        """获取赔率缓存键"""
        return f"sports:odds:{match_id}:{bookmaker_id}:{market_id}"
    
    @staticmethod
    def get_league_cache_key(league_id):
        """获取联赛缓存键"""
        return f"sports:league:{league_id}"
    
    @staticmethod
    def get_team_cache_key(team_id):
        """获取球队缓存键"""
        return f"sports:team:{team_id}"
    
    @staticmethod
    def cache_match_data(match_id, data, sport_type='football', timeout=300):
        """缓存比赛数据"""
        cache_key = CacheManager.get_match_cache_key(match_id, sport_type)
        cache.set(cache_key, data, timeout)
    
    @staticmethod
    def get_cached_match_data(match_id, sport_type='football'):
        """获取缓存的比赛数据"""
        cache_key = CacheManager.get_match_cache_key(match_id, sport_type)
        return cache.get(cache_key)
    
    @staticmethod
    def cache_odds_data(match_id, bookmaker_id, market_id, data, timeout=60):
        """缓存赔率数据"""
        cache_key = CacheManager.get_odds_cache_key(match_id, bookmaker_id, market_id)
        cache.set(cache_key, data, timeout)
    
    @staticmethod
    def get_cached_odds_data(match_id, bookmaker_id, market_id):
        """获取缓存的赔率数据"""
        cache_key = CacheManager.get_odds_cache_key(match_id, bookmaker_id, market_id)
        return cache.get(cache_key)
    
    @staticmethod
    def clear_match_cache(match_id, sport_type='football'):
        """清除比赛缓存"""
        cache_key = CacheManager.get_match_cache_key(match_id, sport_type)
        cache.delete(cache_key)
    
    @staticmethod
    def clear_odds_cache(match_id, bookmaker_id=None, market_id=None):
        """清除赔率缓存"""
        if bookmaker_id and market_id:
            cache_key = CacheManager.get_odds_cache_key(match_id, bookmaker_id, market_id)
            cache.delete(cache_key)
        else:
            # 清除该比赛的所有赔率缓存
            pattern = f"sports:odds:{match_id}:*"
            # 这里需要根据实际的缓存后端实现
            # Redis可以使用SCAN命令
            pass
