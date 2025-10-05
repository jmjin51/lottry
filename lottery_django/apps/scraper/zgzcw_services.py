#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging
from datetime import datetime
from typing import Dict, List, Optional
from django.db import transaction
from django.utils import timezone

from .models import JczqMatch
from .zgzcw_scraper import ZgzcwJczqScraper

logger = logging.getLogger(__name__)

class ZgzcwJczqService:
    """足彩网竞彩足球数据服务"""
    
    def __init__(self):
        self.scraper = ZgzcwJczqScraper()
    
    def scrape_and_save_jczq_data(self, date: Optional[str] = None) -> Dict:
        """爬取并保存竞彩足球数据"""
        try:
            logger.info("开始爬取并保存足彩网竞彩足球数据")
            
            # 爬取数据
            scrape_result = self.scraper.scrape_jczq_data(date)
            if not scrape_result.get('success'):
                return scrape_result
            
            matches = scrape_result.get('matches', [])
            if not matches:
                return {'success': False, 'message': '未找到比赛数据'}
            
            # 保存到数据库
            saved_count = self._save_matches_to_db(matches)
            
            logger.info(f"成功保存 {saved_count} 场比赛数据")
            
            return {
                'success': True,
                'message': f'成功爬取并保存 {saved_count} 场比赛数据',
                'total_matches': len(matches),
                'saved_matches': saved_count,
                'source': 'zgzcw'
            }
            
        except Exception as e:
            logger.error(f"爬取并保存数据失败: {e}")
            return {'success': False, 'message': f'操作失败: {str(e)}'}
    
    def _save_matches_to_db(self, matches: List[Dict]) -> int:
        """保存比赛数据到数据库"""
        saved_count = 0
        
        try:
            with transaction.atomic():
                for match_data in matches:
                    try:
                        # 检查是否已存在
                        existing_match = JczqMatch.objects.filter(
                            match_number=match_data.get('match_number'),
                            match_date=match_data.get('match_date')
                        ).first()
                        
                        if existing_match:
                            # 更新现有记录
                            self._update_existing_match(existing_match, match_data)
                            logger.debug(f"更新比赛: {match_data.get('match_number')}")
                        else:
                            # 创建新记录
                            self._create_new_match(match_data)
                            logger.debug(f"创建比赛: {match_data.get('match_number')}")
                        
                        saved_count += 1
                        
                    except Exception as e:
                        logger.error(f"保存比赛失败: {match_data.get('match_number', 'Unknown')}, 错误: {e}")
                        continue
            
            return saved_count
            
        except Exception as e:
            logger.error(f"批量保存数据失败: {e}")
            return saved_count
    
    def _create_new_match(self, match_data: Dict) -> JczqMatch:
        """创建新的比赛记录"""
        try:
            # 准备数据
            match_kwargs = {
                'match_number': match_data.get('match_number', ''),
                'league_name': match_data.get('league_name', ''),
                'home_team': match_data.get('home_team', ''),
                'away_team': match_data.get('away_team', ''),
                'match_time': match_data.get('match_time'),
                'match_date': match_data.get('match_date'),
                'handicap': match_data.get('handicap'),
                'status': match_data.get('status', 'upcoming')
            }
            
            # 添加赔率数据
            odds_fields = [
                'win_odds', 'draw_odds', 'lose_odds',
                'handicap_win_odds', 'handicap_draw_odds', 'handicap_lose_odds'
            ]
            
            for field in odds_fields:
                if field in match_data:
                    match_kwargs[field] = match_data[field]
            
            # 创建记录
            match = JczqMatch.objects.create(**match_kwargs)
            return match
            
        except Exception as e:
            logger.error(f"创建比赛记录失败: {e}")
            raise
    
    def _update_existing_match(self, existing_match: JczqMatch, match_data: Dict) -> None:
        """更新现有比赛记录"""
        try:
            # 更新基本信息
            if match_data.get('league_name'):
                existing_match.league_name = match_data['league_name']
            
            if match_data.get('home_team'):
                existing_match.home_team = match_data['home_team']
            
            if match_data.get('away_team'):
                existing_match.away_team = match_data['away_team']
            
            if match_data.get('match_time'):
                existing_match.match_time = match_data['match_time']
            
            if match_data.get('match_date'):
                existing_match.match_date = match_data['match_date']
            
            if match_data.get('handicap'):
                existing_match.handicap = match_data['handicap']
            
            if match_data.get('status'):
                existing_match.status = match_data['status']
            
            # 更新赔率数据
            odds_fields = [
                'win_odds', 'draw_odds', 'lose_odds',
                'handicap_win_odds', 'handicap_draw_odds', 'handicap_lose_odds'
            ]
            
            for field in odds_fields:
                if field in match_data:
                    setattr(existing_match, field, match_data[field])
            
            # 更新时间戳
            existing_match.updated_at = timezone.now()
            
            # 保存
            existing_match.save()
            
        except Exception as e:
            logger.error(f"更新比赛记录失败: {e}")
            raise
    
    def get_latest_matches(self, limit: int = 20) -> List[JczqMatch]:
        """获取最新的比赛数据"""
        try:
            matches = JczqMatch.objects.all().order_by('-created_at')[:limit]
            
            return list(matches)
            
        except Exception as e:
            logger.error(f"获取最新比赛数据失败: {e}")
            return []
    
    def get_matches_by_date(self, date: str) -> List[JczqMatch]:
        """根据日期获取比赛数据"""
        try:
            from datetime import datetime
            target_date = datetime.strptime(date, '%Y-%m-%d').date()
            
            matches = JczqMatch.objects.filter(
                match_date=target_date
            ).order_by('match_time')
            
            return list(matches)
            
        except Exception as e:
            logger.error(f"根据日期获取比赛数据失败: {e}")
            return []
    
    def get_match_statistics(self) -> Dict:
        """获取比赛数据统计"""
        try:
            total_matches = JczqMatch.objects.count()
            
            # 按状态统计
            status_stats = {}
            for status, _ in JczqMatch.MATCH_STATUS_CHOICES:
                count = JczqMatch.objects.filter(status=status).count()
                status_stats[status] = count
            
            # 按联赛统计
            league_stats = {}
            leagues = JczqMatch.objects.values_list('league_name', flat=True).distinct()
            for league in leagues:
                if league:
                    count = JczqMatch.objects.filter(league_name=league).count()
                    league_stats[league] = count
            
            return {
                'total_matches': total_matches,
                'status_stats': status_stats,
                'league_stats': league_stats
            }
            
        except Exception as e:
            logger.error(f"获取比赛统计失败: {e}")
            return {}

def main():
    """测试函数"""
    service = ZgzcwJczqService()
    result = service.scrape_and_save_jczq_data()
    print(f"爬取结果: {result}")

if __name__ == "__main__":
    main()
