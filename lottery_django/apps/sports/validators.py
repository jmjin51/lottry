"""
体育数据验证器
"""
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from django.core.exceptions import ValidationError
from django.utils import timezone
import logging

logger = logging.getLogger('lottery_django.sports')


class DataValidator:
    """数据验证器基类"""
    
    def __init__(self):
        self.errors = []
        self.warnings = []
    
    def validate(self, data: Dict) -> Tuple[bool, List[str], List[str]]:
        """验证数据"""
        self.errors = []
        self.warnings = []
        
        try:
            self._validate_data(data)
            return len(self.errors) == 0, self.errors, self.warnings
        except Exception as e:
            self.errors.append(f'验证过程中发生错误: {e}')
            return False, self.errors, self.warnings
    
    def _validate_data(self, data: Dict):
        """子类实现具体验证逻辑"""
        raise NotImplementedError


class MatchDataValidator(DataValidator):
    """比赛数据验证器"""
    
    def _validate_data(self, data: Dict):
        """验证比赛数据"""
        # 验证必填字段
        required_fields = ['id', 'startAt', 'homeTeam', 'awayTeam', 'league']
        for field in required_fields:
            if field not in data:
                self.errors.append(f'缺少必填字段: {field}')
        
        # 验证比赛ID
        if 'id' in data:
            self._validate_match_id(data['id'])
        
        # 验证开始时间
        if 'startAt' in data:
            self._validate_start_time(data['startAt'])
        
        # 验证球队信息
        if 'homeTeam' in data:
            self._validate_team_data(data['homeTeam'], '主队')
        
        if 'awayTeam' in data:
            self._validate_team_data(data['awayTeam'], '客队')
        
        # 验证联赛信息
        if 'league' in data:
            self._validate_league_data(data['league'])
        
        # 验证比分信息
        if 'homeScore' in data and 'awayScore' in data:
            self._validate_score(data['homeScore'], data['awayScore'])
        
        # 验证状态信息
        if 'status' in data:
            self._validate_status(data['status'])
    
    def _validate_match_id(self, match_id: Any):
        """验证比赛ID"""
        if not match_id:
            self.errors.append('比赛ID不能为空')
            return
        
        if not isinstance(match_id, (str, int)):
            self.errors.append('比赛ID必须是字符串或数字')
            return
        
        # 检查ID格式
        if isinstance(match_id, str):
            if not re.match(r'^[a-zA-Z0-9_-]+$', match_id):
                self.errors.append('比赛ID格式不正确')
    
    def _validate_start_time(self, start_time: Any):
        """验证开始时间"""
        if not start_time:
            self.errors.append('开始时间不能为空')
            return
        
        try:
            if isinstance(start_time, str):
                datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            elif isinstance(start_time, (int, float)):
                datetime.fromtimestamp(start_time)
            else:
                self.errors.append('开始时间格式不正确')
        except (ValueError, TypeError):
            self.errors.append('开始时间格式不正确')
    
    def _validate_team_data(self, team_data: Dict, team_type: str):
        """验证球队数据"""
        if not isinstance(team_data, dict):
            self.errors.append(f'{team_type}数据必须是字典格式')
            return
        
        if 'id' not in team_data:
            self.errors.append(f'{team_type}缺少ID')
        
        if 'name' not in team_data:
            self.errors.append(f'{team_type}缺少名称')
        
        # 验证球队ID
        if 'id' in team_data:
            team_id = team_data['id']
            if not team_id:
                self.errors.append(f'{team_type}ID不能为空')
            elif not isinstance(team_id, (str, int)):
                self.errors.append(f'{team_type}ID必须是字符串或数字')
    
    def _validate_league_data(self, league_data: Dict):
        """验证联赛数据"""
        if not isinstance(league_data, dict):
            self.errors.append('联赛数据必须是字典格式')
            return
        
        if 'id' not in league_data:
            self.errors.append('联赛缺少ID')
        
        if 'name' not in league_data:
            self.errors.append('联赛缺少名称')
    
    def _validate_score(self, home_score: Any, away_score: Any):
        """验证比分"""
        try:
            home_score = int(home_score) if home_score is not None else None
            away_score = int(away_score) if away_score is not None else None
            
            if home_score is not None and home_score < 0:
                self.errors.append('主队得分不能为负数')
            
            if away_score is not None and away_score < 0:
                self.errors.append('客队得分不能为负数')
            
            if home_score is not None and away_score is not None:
                if home_score > 100 or away_score > 100:
                    self.warnings.append('比分异常，请检查数据')
        
        except (ValueError, TypeError):
            self.errors.append('比分格式不正确')
    
    def _validate_status(self, status_data: Dict):
        """验证状态信息"""
        if not isinstance(status_data, dict):
            self.errors.append('状态数据必须是字典格式')
            return
        
        if 'id' not in status_data:
            self.errors.append('状态缺少ID')
        
        if 'id' in status_data:
            status_id = status_data['id']
            if not isinstance(status_id, int):
                self.errors.append('状态ID必须是数字')
            elif status_id < 0 or status_id > 20:
                self.warnings.append('状态ID超出正常范围')


class OddsDataValidator(DataValidator):
    """赔率数据验证器"""
    
    def _validate_data(self, data: Dict):
        """验证赔率数据"""
        # 验证必填字段
        required_fields = ['match_id', 'bookmaker', 'market', 'odds']
        for field in required_fields:
            if field not in data:
                self.errors.append(f'缺少必填字段: {field}')
        
        # 验证比赛ID
        if 'match_id' in data:
            self._validate_match_id(data['match_id'])
        
        # 验证博彩公司信息
        if 'bookmaker' in data:
            self._validate_bookmaker_data(data['bookmaker'])
        
        # 验证投注市场信息
        if 'market' in data:
            self._validate_market_data(data['market'])
        
        # 验证赔率信息
        if 'odds' in data:
            self._validate_odds_data(data['odds'])
    
    def _validate_match_id(self, match_id: Any):
        """验证比赛ID"""
        if not match_id:
            self.errors.append('比赛ID不能为空')
            return
        
        if not isinstance(match_id, (str, int)):
            self.errors.append('比赛ID必须是字符串或数字')
    
    def _validate_bookmaker_data(self, bookmaker_data: Dict):
        """验证博彩公司数据"""
        if not isinstance(bookmaker_data, dict):
            self.errors.append('博彩公司数据必须是字典格式')
            return
        
        if 'id' not in bookmaker_data:
            self.errors.append('博彩公司缺少ID')
        
        if 'name' not in bookmaker_data:
            self.errors.append('博彩公司缺少名称')
    
    def _validate_market_data(self, market_data: Dict):
        """验证投注市场数据"""
        if not isinstance(market_data, dict):
            self.errors.append('投注市场数据必须是字典格式')
            return
        
        if 'id' not in market_data:
            self.errors.append('投注市场缺少ID')
        
        if 'name' not in market_data:
            self.errors.append('投注市场缺少名称')
    
    def _validate_odds_data(self, odds_data: Dict):
        """验证赔率数据"""
        if not isinstance(odds_data, dict):
            self.errors.append('赔率数据必须是字典格式')
            return
        
        if not odds_data:
            self.errors.append('赔率数据不能为空')
            return
        
        # 验证赔率值
        for selection, odds_value in odds_data.items():
            if not isinstance(selection, str):
                self.errors.append('赔率选择必须是字符串')
                continue
            
            try:
                odds_float = float(odds_value)
                if odds_float <= 0:
                    self.errors.append(f'赔率值必须大于0: {selection}={odds_value}')
                elif odds_float > 1000:
                    self.warnings.append(f'赔率值异常: {selection}={odds_value}')
                elif odds_float < 1.01:
                    self.warnings.append(f'赔率值过低: {selection}={odds_value}')
            except (ValueError, TypeError):
                self.errors.append(f'赔率值格式不正确: {selection}={odds_value}')


class LeagueDataValidator(DataValidator):
    """联赛数据验证器"""
    
    def _validate_data(self, data: Dict):
        """验证联赛数据"""
        # 验证必填字段
        required_fields = ['id', 'name']
        for field in required_fields:
            if field not in data:
                self.errors.append(f'缺少必填字段: {field}')
        
        # 验证联赛ID
        if 'id' in data:
            self._validate_league_id(data['id'])
        
        # 验证联赛名称
        if 'name' in data:
            self._validate_league_name(data['name'])
        
        # 验证运动类型
        if 'sport_type' in data:
            self._validate_sport_type(data['sport_type'])
    
    def _validate_league_id(self, league_id: Any):
        """验证联赛ID"""
        if not league_id:
            self.errors.append('联赛ID不能为空')
            return
        
        if not isinstance(league_id, (str, int)):
            self.errors.append('联赛ID必须是字符串或数字')
    
    def _validate_league_name(self, name: str):
        """验证联赛名称"""
        if not name:
            self.errors.append('联赛名称不能为空')
            return
        
        if not isinstance(name, str):
            self.errors.append('联赛名称必须是字符串')
            return
        
        if len(name) > 100:
            self.errors.append('联赛名称长度不能超过100个字符')
        
        if len(name.strip()) == 0:
            self.errors.append('联赛名称不能只包含空格')
    
    def _validate_sport_type(self, sport_type: str):
        """验证运动类型"""
        valid_types = ['football', 'basketball']
        if sport_type not in valid_types:
            self.errors.append(f'运动类型必须是: {", ".join(valid_types)}')


class TeamDataValidator(DataValidator):
    """球队数据验证器"""
    
    def _validate_data(self, data: Dict):
        """验证球队数据"""
        # 验证必填字段
        required_fields = ['id', 'name']
        for field in required_fields:
            if field not in data:
                self.errors.append(f'缺少必填字段: {field}')
        
        # 验证球队ID
        if 'id' in data:
            self._validate_team_id(data['id'])
        
        # 验证球队名称
        if 'name' in data:
            self._validate_team_name(data['name'])
        
        # 验证运动类型
        if 'sport_type' in data:
            self._validate_sport_type(data['sport_type'])
        
        # 验证成立年份
        if 'founded_year' in data:
            self._validate_founded_year(data['founded_year'])
    
    def _validate_team_id(self, team_id: Any):
        """验证球队ID"""
        if not team_id:
            self.errors.append('球队ID不能为空')
            return
        
        if not isinstance(team_id, (str, int)):
            self.errors.append('球队ID必须是字符串或数字')
    
    def _validate_team_name(self, name: str):
        """验证球队名称"""
        if not name:
            self.errors.append('球队名称不能为空')
            return
        
        if not isinstance(name, str):
            self.errors.append('球队名称必须是字符串')
            return
        
        if len(name) > 100:
            self.errors.append('球队名称长度不能超过100个字符')
        
        if len(name.strip()) == 0:
            self.errors.append('球队名称不能只包含空格')
    
    def _validate_sport_type(self, sport_type: str):
        """验证运动类型"""
        valid_types = ['football', 'basketball']
        if sport_type not in valid_types:
            self.errors.append(f'运动类型必须是: {", ".join(valid_types)}')
    
    def _validate_founded_year(self, year: Any):
        """验证成立年份"""
        if year is None:
            return
        
        try:
            year_int = int(year)
            current_year = datetime.now().year
            
            if year_int < 1800:
                self.errors.append('成立年份不能早于1800年')
            elif year_int > current_year:
                self.errors.append('成立年份不能晚于当前年份')
        except (ValueError, TypeError):
            self.errors.append('成立年份格式不正确')


class DataQualityChecker:
    """数据质量检查器"""
    
    @staticmethod
    def check_data_consistency(matches_data: List[Dict]) -> Dict:
        """检查数据一致性"""
        issues = []
        
        # 检查重复的比赛ID
        match_ids = [match.get('id') for match in matches_data if match.get('id')]
        duplicate_ids = [match_id for match_id in set(match_ids) if match_ids.count(match_id) > 1]
        if duplicate_ids:
            issues.append(f'发现重复的比赛ID: {duplicate_ids}')
        
        # 检查时间一致性
        for match in matches_data:
            start_time = match.get('startAt')
            if start_time:
                try:
                    if isinstance(start_time, str):
                        match_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    else:
                        match_time = datetime.fromtimestamp(start_time)
                    
                    # 检查时间是否合理（不能是未来太远的时间）
                    future_limit = timezone.now() + timezone.timedelta(days=365)
                    if match_time > future_limit:
                        issues.append(f'比赛时间异常: {match.get("id")} - {start_time}')
                except (ValueError, TypeError):
                    issues.append(f'比赛时间格式错误: {match.get("id")} - {start_time}')
        
        return {
            'has_issues': len(issues) > 0,
            'issues': issues,
            'total_matches': len(matches_data),
            'valid_matches': len(matches_data) - len(issues)
        }
    
    @staticmethod
    def check_odds_consistency(odds_data: List[Dict]) -> Dict:
        """检查赔率一致性"""
        issues = []
        
        # 检查赔率值范围
        for odds in odds_data:
            odds_values = odds.get('odds', {})
            for selection, value in odds_values.items():
                try:
                    odds_float = float(value)
                    if odds_float <= 0:
                        issues.append(f'赔率值异常: {selection}={value}')
                    elif odds_float > 1000:
                        issues.append(f'赔率值过高: {selection}={value}')
                except (ValueError, TypeError):
                    issues.append(f'赔率值格式错误: {selection}={value}')
        
        return {
            'has_issues': len(issues) > 0,
            'issues': issues,
            'total_odds': len(odds_data),
            'valid_odds': len(odds_data) - len(issues)
        }


class ValidationResult:
    """验证结果类"""
    
    def __init__(self, is_valid: bool, errors: List[str], warnings: List[str]):
        self.is_valid = is_valid
        self.errors = errors
        self.warnings = warnings
    
    def __bool__(self):
        return self.is_valid
    
    def __str__(self):
        result = f"验证结果: {'通过' if self.is_valid else '失败'}"
        if self.errors:
            result += f"\n错误: {', '.join(self.errors)}"
        if self.warnings:
            result += f"\n警告: {', '.join(self.warnings)}"
        return result
