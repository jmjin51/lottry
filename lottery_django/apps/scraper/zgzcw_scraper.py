#!/usr/bin/env python
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup
import re
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

class ZgzcwJczqScraper:
    """足彩网竞彩足球数据爬取器"""
    
    def __init__(self):
        self.base_url = "https://cp.zgzcw.com"
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://cp.zgzcw.com/',
        }
        self.session.headers.update(self.headers)
        
        # 主要数据源URL
        self.data_urls = {
            'main': 'https://cp.zgzcw.com/lottery/jchtplayvsForJsp.action?lotteryId=47&type=jcmini',
            'live': 'http://live.zgzcw.com/jz/',
            'calendar': 'https://cp.zgzcw.com/footballCalendar/index.jsp',
            'api': 'https://cp.zgzcw.com/api/zjtj.action'
        }
    
    def fetch_page(self, url: str, timeout: int = 30) -> Optional[BeautifulSoup]:
        """获取页面内容"""
        try:
            logger.info(f"正在获取页面: {url}")
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            logger.info(f"成功获取页面，大小: {len(response.content)} 字节")
            return soup
            
        except requests.exceptions.RequestException as e:
            logger.error(f"获取页面失败: {url}, 错误: {e}")
            return None
        except Exception as e:
            logger.error(f"解析页面失败: {url}, 错误: {e}")
            return None
    
    def parse_main_data(self, soup: BeautifulSoup) -> List[Dict]:
        """解析主要数据页面的比赛信息"""
        matches = []
        
        try:
            # 查找包含比赛数据的表格
            tables = soup.find_all('table')
            logger.info(f"找到 {len(tables)} 个表格")
            
            for table_idx, table in enumerate(tables):
                rows = table.find_all('tr')
                if len(rows) < 2:  # 跳过没有数据的表格
                    continue
                
                logger.info(f"处理表格 {table_idx + 1}，包含 {len(rows)} 行")
                
                # 分析表头
                header_row = rows[0]
                header_cells = header_row.find_all(['td', 'th'])
                header_texts = [cell.get_text(strip=True) for cell in header_cells]
                logger.debug(f"表头: {header_texts}")
                
                # 处理数据行
                for row_idx, row in enumerate(rows[1:], 1):
                    cells = row.find_all(['td', 'th'])
                    if len(cells) < 5:  # 跳过列数不足的行
                        continue
                    
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    if not any(cell_texts):  # 跳过空行
                        continue
                    
                    # 解析比赛信息
                    match_info = self._parse_match_row(cell_texts, table_idx, row_idx)
                    if match_info:
                        matches.append(match_info)
                        logger.debug(f"解析比赛: {match_info.get('match_number', 'Unknown')}")
            
            logger.info(f"成功解析 {len(matches)} 场比赛")
            return matches
            
        except Exception as e:
            logger.error(f"解析主要数据失败: {e}")
            return []
    
    def parse_jczq_data_from_text(self, soup: BeautifulSoup) -> List[Dict]:
        """从页面文本中解析竞彩足球数据"""
        matches = []
        
        try:
            # 获取页面文本
            page_text = soup.get_text()
            logger.info(f"页面文本长度: {len(page_text)}")
            
            # 查找比赛编号模式
            match_pattern = r'周[一二三四五六日]\d{3}'
            match_matches = re.findall(match_pattern, page_text)
            logger.info(f"找到 {len(match_matches)} 个比赛编号")
            
            # 为每个比赛编号解析数据
            for match_number in match_matches:
                match_info = self._parse_match_from_text(page_text, match_number)
                if match_info:
                    matches.append(match_info)
                    logger.debug(f"解析比赛: {match_number}")
            
            logger.info(f"成功解析 {len(matches)} 场比赛")
            return matches
            
        except Exception as e:
            logger.error(f"从文本解析数据失败: {e}")
            return []
    
    def _parse_match_row(self, cell_texts: List[str], table_idx: int, row_idx: int) -> Optional[Dict]:
        """解析单行比赛数据"""
        try:
            if len(cell_texts) < 5:
                return None
            
            # 根据表格结构解析数据
            match_info = {
                'source': 'zgzcw_main',
                'table_index': table_idx,
                'row_index': row_idx,
                'raw_data': cell_texts
            }
            
            # 尝试解析比赛编号（通常在第一个单元格）
            if cell_texts[0]:
                match_number = cell_texts[0]
                if re.match(r'周[一二三四五六日]\d{3}', match_number):
                    match_info['match_number'] = match_number
                else:
                    match_info['match_number'] = f"T{table_idx}R{row_idx}"
            
            # 解析联赛信息
            if len(cell_texts) > 1:
                league_info = cell_texts[1]
                match_info['league_name'] = league_info
            
            # 解析时间信息
            if len(cell_texts) > 2:
                time_info = cell_texts[2]
                match_info['match_time_raw'] = time_info
                # 尝试解析时间
                parsed_time = self._parse_time_string(time_info)
                if parsed_time:
                    match_info['match_time'] = parsed_time
                    match_info['match_date'] = parsed_time.date()
            
            # 解析队伍信息
            if len(cell_texts) > 3:
                home_team_info = cell_texts[3]
                match_info['home_team_raw'] = home_team_info
                # 提取主队名称
                home_team = self._extract_team_name(home_team_info)
                if home_team:
                    match_info['home_team'] = home_team
                
                # 提取让球信息
                handicap = self._extract_handicap(home_team_info)
                if handicap:
                    match_info['handicap'] = handicap
            
            if len(cell_texts) > 4:
                away_team_info = cell_texts[4]
                match_info['away_team_raw'] = away_team_info
                # 提取客队名称
                away_team = self._extract_team_name(away_team_info)
                if away_team:
                    match_info['away_team'] = away_team
            
            # 解析赔率信息
            if len(cell_texts) > 5:
                odds_info = cell_texts[5]
                match_info['odds_raw'] = odds_info
                # 解析赔率
                parsed_odds = self._parse_odds_string(odds_info)
                if parsed_odds:
                    match_info.update(parsed_odds)
            
            # 设置默认状态
            match_info['status'] = 'upcoming'
            match_info['created_at'] = datetime.now()
            match_info['updated_at'] = datetime.now()
            
            return match_info
            
        except Exception as e:
            logger.error(f"解析比赛行失败: {e}, 数据: {cell_texts}")
            return None
    
    def _parse_time_string(self, time_str: str) -> Optional[datetime]:
        """解析时间字符串"""
        try:
            # 处理格式如: 40921:4000:45
            if ':' in time_str and len(time_str) > 10:
                # 尝试解析时间戳格式
                parts = time_str.split(':')
                if len(parts) >= 3:
                    # 这里需要根据实际格式调整
                    # 暂时返回当前时间
                    return datetime.now()
            
            # 处理其他时间格式
            time_patterns = [
                r'(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})',
                r'(\d{2}-\d{2})\s+(\d{2}:\d{2})',
                r'(\d{2}:\d{2})'
            ]
            
            for pattern in time_patterns:
                match = re.search(pattern, time_str)
                if match:
                    # 根据匹配结果构建时间
                    if len(match.groups()) == 2:
                        date_part, time_part = match.groups()
                        if len(date_part) == 4:  # YYYY-MM-DD
                            return datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M")
                        else:  # MM-DD
                            current_year = datetime.now().year
                            return datetime.strptime(f"{current_year}-{date_part} {time_part}", "%Y-%m-%d %H:%M")
                    else:  # 只有时间
                        time_part = match.group(1)
                        today = datetime.now().date()
                        return datetime.strptime(f"{today} {time_part}", "%Y-%m-%d %H:%M")
            
            return None
            
        except Exception as e:
            logger.error(f"解析时间失败: {time_str}, 错误: {e}")
            return None
    
    def _extract_team_name(self, team_info: str) -> Optional[str]:
        """提取队伍名称"""
        try:
            # 移除括号和数字
            team_name = re.sub(r'\[.*?\]', '', team_info)
            team_name = re.sub(r'\d+', '', team_name)
            team_name = team_name.strip()
            
            # 移除VS等关键词
            team_name = re.sub(r'\s*VS\s*', '', team_name)
            team_name = re.sub(r'\s*vs\s*', '', team_name)
            
            if team_name and len(team_name) > 1:
                return team_name
            
            return None
            
        except Exception as e:
            logger.error(f"提取队伍名称失败: {team_info}, 错误: {e}")
            return None
    
    def _extract_handicap(self, team_info: str) -> Optional[str]:
        """提取让球信息"""
        try:
            # 查找让球模式: (-1), (+1), (-0.5), (+0.5) 等
            handicap_patterns = [
                r'\(([+-]?\d+(?:\.\d+)?)\)',
                r'([+-]?\d+(?:\.\d+)?)',
            ]
            
            for pattern in handicap_patterns:
                match = re.search(pattern, team_info)
                if match:
                    handicap = match.group(1)
                    if handicap and handicap != '0':
                        return handicap
            
            return None
            
        except Exception as e:
            logger.error(f"提取让球信息失败: {team_info}, 错误: {e}")
            return None
    
    def _parse_odds_string(self, odds_str: str) -> Optional[Dict]:
        """解析赔率字符串"""
        try:
            odds_data = {}
            
            # 处理格式如: 01.504.054.63-12.543.552.20
            if '-' in odds_str:
                parts = odds_str.split('-')
                if len(parts) == 2:
                    basic_odds = parts[0]
                    handicap_odds = parts[1]
                    
                    # 解析基本赔率
                    basic_parsed = self._parse_odds_sequence(basic_odds)
                    if basic_parsed:
                        odds_data.update(basic_parsed)
                    
                    # 解析让球赔率
                    handicap_parsed = self._parse_odds_sequence(handicap_odds)
                    if handicap_parsed:
                        # 重命名让球赔率
                        for key, value in handicap_parsed.items():
                            new_key = f"handicap_{key}"
                            odds_data[new_key] = value
            
            # 处理其他格式
            else:
                parsed = self._parse_odds_sequence(odds_str)
                if parsed:
                    odds_data.update(parsed)
            
            return odds_data if odds_data else None
            
        except Exception as e:
            logger.error(f"解析赔率失败: {odds_str}, 错误: {e}")
            return None
    
    def _parse_odds_sequence(self, odds_sequence: str) -> Optional[Dict]:
        """解析赔率序列"""
        try:
            # 查找所有赔率数字
            odds_pattern = r'(\d+\.\d+)'
            odds_matches = re.findall(odds_pattern, odds_sequence)
            
            if len(odds_matches) >= 3:
                # 前三个通常是胜平负赔率
                odds_data = {
                    'win_odds': float(odds_matches[0]),
                    'draw_odds': float(odds_matches[1]),
                    'lose_odds': float(odds_matches[2])
                }
                
                # 如果有更多赔率，可能是让球赔率
                if len(odds_matches) >= 6:
                    odds_data.update({
                        'handicap_win_odds': float(odds_matches[3]),
                        'handicap_draw_odds': float(odds_matches[4]),
                        'handicap_lose_odds': float(odds_matches[5])
                    })
                
                return odds_data
            
            return None
            
        except Exception as e:
            logger.error(f"解析赔率序列失败: {odds_sequence}, 错误: {e}")
            return None
    
    def scrape_jczq_data(self, date: Optional[str] = None) -> Dict:
        """爬取竞彩足球数据"""
        try:
            logger.info("开始爬取足彩网竞彩足球数据")
            
            # 获取主要数据页面
            soup = self.fetch_page(self.data_urls['main'])
            if not soup:
                return {'success': False, 'message': '无法获取主要数据页面'}
            
            # 首先尝试表格解析
            matches = self.parse_main_data(soup)
            
            # 如果表格解析没有结果，尝试JavaScript数据解析
            if not matches:
                logger.info("表格解析无结果，尝试JavaScript数据解析")
                matches = self._parse_javascript_data(soup)
            
            # 如果JavaScript解析也没有结果，尝试文本解析
            if not matches:
                logger.info("JavaScript解析无结果，尝试文本解析")
                matches = self.parse_jczq_data_from_text(soup)
            
            if not matches:
                return {'success': False, 'message': '未找到比赛数据'}
            
            # 处理数据
            processed_matches = []
            for match in matches:
                # 数据清理和验证
                processed_match = self._process_match_data(match)
                if processed_match:
                    processed_matches.append(processed_match)
            
            logger.info(f"成功处理 {len(processed_matches)} 场比赛数据")
            
            # 保存到数据库
            from apps.scraper.zgzcw_services import ZgzcwJczqService
            service = ZgzcwJczqService()
            save_result = service.scrape_and_save_jczq_data()
            
            if save_result['success']:
                logger.info(f"成功保存 {save_result['saved_count']} 场比赛到数据库")
            else:
                logger.warning(f"保存到数据库失败: {save_result['message']}")
            
            return {
                'success': True,
                'message': f'成功爬取 {len(processed_matches)} 场比赛数据',
                'matches': processed_matches,
                'total_matches': len(processed_matches),
                'source': 'zgzcw',
                'saved_count': save_result.get('saved_count', 0)
            }
            
        except Exception as e:
            logger.error(f"爬取竞彩足球数据失败: {e}")
            return {'success': False, 'message': f'爬取失败: {str(e)}'}
    
    def _process_match_data(self, match: Dict) -> Optional[Dict]:
        """处理比赛数据"""
        try:
            # 数据验证
            if not match.get('match_number'):
                logger.warning(f"比赛编号缺失: {match}")
                return None
            
            # 数据清理和验证
            match = self._clean_and_validate_match_data(match)
            
            # 如果没有主队或客队，尝试从原始数据中提取
            if not match.get('home_team') or not match.get('away_team'):
                logger.debug(f"队伍信息不完整，尝试从原始数据提取: {match.get('match_number')}")
                # 这里可以添加更智能的队伍名称提取逻辑
                # 暂时允许不完整的队伍信息通过
                pass
            
            # 数据清理
            processed_match = {
                'match_number': match['match_number'],
                'league_name': match.get('league_name', ''),
                'home_team': match.get('home_team', ''),
                'away_team': match.get('away_team', ''),
                'match_time': match.get('match_time'),
                'match_date': match.get('match_date'),
                'handicap': match.get('handicap'),
                'status': match.get('status', 'upcoming'),
                'source': match.get('source', 'zgzcw'),
                'created_at': match.get('created_at'),
                'updated_at': match.get('updated_at')
            }
            
            # 添加赔率数据
            odds_fields = ['win_odds', 'draw_odds', 'lose_odds', 
                          'handicap_win_odds', 'handicap_draw_odds', 'handicap_lose_odds']
            for field in odds_fields:
                if field in match:
                    processed_match[field] = match[field]
            
            return processed_match
            
        except Exception as e:
            logger.error(f"处理比赛数据失败: {e}")
            return None
    
    def _parse_match_from_text(self, page_text: str, match_number: str) -> Optional[Dict]:
        """从页面文本中解析单个比赛数据"""
        try:
            # 查找比赛编号在页面中的位置
            match_pos = page_text.find(match_number)
            if match_pos == -1:
                return None
            
            # 提取比赛编号周围的数据
            start_pos = max(0, match_pos - 100)
            end_pos = min(len(page_text), match_pos + 500)
            match_context = page_text[start_pos:end_pos]
            
            logger.debug(f"比赛 {match_number} 上下文: {match_context[:200]}...")
            
            # 解析比赛信息
            match_info = {
                'match_number': match_number,
                'source': 'zgzcw_text',
                'created_at': datetime.now(),
                'updated_at': datetime.now()
            }
            
            # 解析联赛信息
            league_pattern = r'周[一二三四五六日]\d{3}([^V]+)VS'
            league_match = re.search(league_pattern, match_context)
            if league_match:
                league_text = league_match.group(1).strip()
                # 提取联赛名称
                if '欧联杯' in league_text:
                    match_info['league_name'] = '欧联杯'
                elif '西甲' in league_text:
                    match_info['league_name'] = '西甲'
                elif '荷甲' in league_text:
                    match_info['league_name'] = '荷甲'
                elif '意杯' in league_text:
                    match_info['league_name'] = '意杯'
                elif '美职' in league_text:
                    match_info['league_name'] = '美职'
                else:
                    match_info['league_name'] = league_text[:10]  # 取前10个字符
            
            # 解析时间信息
            time_pattern = r'(\d{5}:\d{2}:\d{2})'
            time_match = re.search(time_pattern, match_context)
            if time_match:
                time_str = time_match.group(1)
                match_info['match_time_raw'] = time_str
                # 尝试解析时间
                parsed_time = self._parse_time_string(time_str)
                if parsed_time:
                    match_info['match_time'] = parsed_time
                    match_info['match_date'] = parsed_time.date()
            
            # 解析队伍信息 - 改进的队伍解析逻辑
            team_info = self._parse_team_info_from_context(match_context, match_number)
            if team_info:
                match_info.update(team_info)
            
            # 解析赔率信息 - 改进的赔率解析逻辑
            odds_data = self._parse_odds_from_context(match_context)
            if odds_data:
                match_info.update(odds_data)
            
            # 设置默认状态
            match_info['status'] = 'upcoming'
            
            return match_info
            
        except Exception as e:
            logger.error(f"从文本解析比赛失败: {match_number}, 错误: {e}")
            return None
    
    def _extract_team_name_from_context(self, context: str) -> Optional[str]:
        """从上下文中提取队伍名称"""
        try:
            # 移除括号和数字
            team_name = re.sub(r'\[.*?\]', '', context)
            team_name = re.sub(r'\d+', '', team_name)
            team_name = team_name.strip()
            
            # 移除特殊字符，但保留中文字符和英文字母
            team_name = re.sub(r'[^\w\u4e00-\u9fff\s]', '', team_name)
            
            # 移除多余空格
            team_name = re.sub(r'\s+', ' ', team_name).strip()
            
            # 移除常见的无关词汇
            unwanted_words = ['VS', 'vs', '亚欧析', '推荐', '单关', '让球', '胜平负']
            for word in unwanted_words:
                team_name = team_name.replace(word, '').strip()
            
            if team_name and len(team_name) > 1:
                return team_name
            
            return None
            
        except Exception as e:
            logger.error(f"提取队伍名称失败: {context}, 错误: {e}")
            return None
    
    def _extract_handicap_from_context(self, context: str) -> Optional[str]:
        """从上下文中提取让球信息"""
        try:
            # 查找让球模式
            handicap_patterns = [
                r'\(([+-]?\d+(?:\.\d+)?)\)',
                r'([+-]?\d+(?:\.\d+)?)',
            ]
            
            for pattern in handicap_patterns:
                match = re.search(pattern, context)
                if match:
                    handicap = match.group(1)
                    if handicap and handicap != '0':
                        return handicap
            
            return None
            
        except Exception as e:
            logger.error(f"提取让球信息失败: {context}, 错误: {e}")
            return None
    
    def _parse_odds_from_context(self, context: str) -> Optional[Dict]:
        """从上下文中解析赔率信息"""
        try:
            odds_data = {}
            
            # 尝试多种赔率模式
            patterns = [
                # 标准模式: 1.66 3.61 4.00-3.25 3.25 1.95
                r'(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)-(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)',
                # 紧凑模式: 1.663.614.00-3.253.251.95
                r'(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)-(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)',
                # 部分模式: 1.66 3.61 4.00
                r'(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)',
                # 紧凑部分模式: 1.663.614.00
                r'(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, context)
                if match:
                    groups = match.groups()
                    
                    if len(groups) >= 3:
                        # 基本赔率
                        odds_data['win_odds'] = float(groups[0])
                        odds_data['draw_odds'] = float(groups[1])
                        odds_data['lose_odds'] = float(groups[2])
                        
                        # 如果有让球赔率
                        if len(groups) >= 6:
                            odds_data['handicap_win_odds'] = float(groups[3])
                            odds_data['handicap_draw_odds'] = float(groups[4])
                            odds_data['handicap_lose_odds'] = float(groups[5])
                        
                        logger.debug(f"解析到赔率: {odds_data}")
                        return odds_data
            
            # 如果标准模式失败，尝试单独查找赔率
            individual_odds = self._parse_individual_odds(context)
            if individual_odds:
                odds_data.update(individual_odds)
                return odds_data
            
            return None
            
        except Exception as e:
            logger.error(f"解析赔率失败: {context}, 错误: {e}")
            return None
    
    def _parse_individual_odds(self, context: str) -> Optional[Dict]:
        """单独解析各个赔率"""
        try:
            odds_data = {}
            
            # 查找所有赔率数字
            odds_numbers = re.findall(r'\d+\.\d+', context)
            
            if len(odds_numbers) >= 3:
                # 基本赔率
                odds_data['win_odds'] = float(odds_numbers[0])
                odds_data['draw_odds'] = float(odds_numbers[1])
                odds_data['lose_odds'] = float(odds_numbers[2])
                
                # 让球赔率（如果有的话）
                if len(odds_numbers) >= 6:
                    odds_data['handicap_win_odds'] = float(odds_numbers[3])
                    odds_data['handicap_draw_odds'] = float(odds_numbers[4])
                    odds_data['handicap_lose_odds'] = float(odds_numbers[5])
                
                logger.debug(f"单独解析赔率: {odds_data}")
                return odds_data
            
            return None
            
        except Exception as e:
            logger.error(f"单独解析赔率失败: {context}, 错误: {e}")
            return None
    
    def _parse_team_info_from_context(self, context: str, match_number: str) -> Optional[Dict]:
        """从上下文中解析队伍信息"""
        try:
            team_info = {}
            
            # 查找VS位置
            vs_pos = context.find('VS')
            if vs_pos == -1:
                # 尝试其他分隔符
                vs_pos = context.find('vs')
                if vs_pos == -1:
                    vs_pos = context.find('对')
                    if vs_pos == -1:
                        vs_pos = context.find('vs')
            
            if vs_pos != -1:
                home_part = context[:vs_pos].strip()
                away_part = context[vs_pos+2:].strip()
                
                # 提取主队名称
                home_team = self._extract_team_name_from_context(home_part)
                if home_team:
                    team_info['home_team'] = home_team
                
                # 提取客队名称
                away_team = self._extract_team_name_from_context(away_part)
                if away_team:
                    team_info['away_team'] = away_team
                
                # 提取让球信息
                handicap = self._extract_handicap_from_context(home_part)
                if handicap:
                    team_info['handicap'] = handicap
            else:
                # 如果没有找到VS，尝试其他方法
                team_info = self._parse_team_info_alternative(context, match_number)
            
            # 如果客队名称为空，尝试增强解析
            if not team_info.get('away_team'):
                enhanced_team_info = self._enhanced_team_parsing(context, match_number)
                if enhanced_team_info:
                    team_info.update(enhanced_team_info)
            
            return team_info if team_info else None
            
        except Exception as e:
            logger.error(f"解析队伍信息失败: {context}, 错误: {e}")
            return None
    
    def _parse_team_info_alternative(self, context: str, match_number: str) -> Optional[Dict]:
        """备用的队伍信息解析方法"""
        try:
            team_info = {}
            
            # 尝试从比赛编号后查找队伍信息
            match_number_pos = context.find(match_number)
            if match_number_pos != -1:
                # 从比赛编号后开始查找
                after_match_number = context[match_number_pos + len(match_number):]
                
                # 查找联赛信息
                league_pattern = r'(欧联杯|西甲|荷甲|意杯|美职|日职|法乙|英联赛杯|葡超|芬兰超级联赛)'
                league_match = re.search(league_pattern, after_match_number)
                if league_match:
                    team_info['league_name'] = league_match.group(1)
                
                # 查找队伍名称模式
                team_patterns = [
                    r'([^0-9]+?)\s+vs\s+([^0-9]+)',
                    r'([^0-9]+?)\s+VS\s+([^0-9]+)',
                    r'([^0-9]+?)\s+对\s+([^0-9]+)',
                ]
                
                for pattern in team_patterns:
                    match = re.search(pattern, after_match_number)
                    if match:
                        home_team = self._extract_team_name_from_context(match.group(1))
                        away_team = self._extract_team_name_from_context(match.group(2))
                        
                        if home_team:
                            team_info['home_team'] = home_team
                        if away_team:
                            team_info['away_team'] = away_team
                        break
            
            return team_info if team_info else None
            
        except Exception as e:
            logger.error(f"备用队伍信息解析失败: {context}, 错误: {e}")
            return None
    
    def _clean_and_validate_match_data(self, match: Dict) -> Dict:
        """清理和验证比赛数据"""
        try:
            # 清理队伍名称
            if match.get('home_team'):
                match['home_team'] = self._clean_team_name(match['home_team'])
            
            if match.get('away_team'):
                match['away_team'] = self._clean_team_name(match['away_team'])
            
            # 清理联赛名称
            if match.get('league_name'):
                match['league_name'] = self._clean_league_name(match['league_name'])
            
            # 验证赔率数据
            odds_fields = ['win_odds', 'draw_odds', 'lose_odds', 
                          'handicap_win_odds', 'handicap_draw_odds', 'handicap_lose_odds']
            
            for field in odds_fields:
                if field in match and match[field] is not None:
                    # 验证赔率范围
                    if not (1.0 <= match[field] <= 100.0):
                        logger.warning(f"异常赔率: {field}={match[field]}")
                        match[field] = None
            
            return match
            
        except Exception as e:
            logger.error(f"清理和验证数据失败: {e}")
            return match
    
    def _clean_team_name(self, team_name: str) -> str:
        """清理队伍名称"""
        try:
            if not team_name:
                return team_name
            
            # 移除多余空格
            team_name = re.sub(r'\s+', ' ', team_name).strip()
            
            # 移除常见的无关词汇
            unwanted_words = ['VS', 'vs', '亚欧析', '推荐', '单关', '让球', '胜平负', '显示', '已结束', '比赛']
            for word in unwanted_words:
                team_name = team_name.replace(word, '').strip()
            
            # 移除括号内容
            team_name = re.sub(r'\[.*?\]', '', team_name)
            
            # 移除数字
            team_name = re.sub(r'\d+', '', team_name)
            
            return team_name.strip()
            
        except Exception as e:
            logger.error(f"清理队伍名称失败: {team_name}, 错误: {e}")
            return team_name
    
    def _clean_league_name(self, league_name: str) -> str:
        """清理联赛名称"""
        try:
            if not league_name:
                return league_name
            
            # 标准化联赛名称
            league_mapping = {
                '意杯': '意大利杯',
                '葡超': '葡萄牙超级联赛',
                '芬兰超级联赛': '芬超'
            }
            
            return league_mapping.get(league_name, league_name)
            
        except Exception as e:
            logger.error(f"清理联赛名称失败: {league_name}, 错误: {e}")
            return league_name
    
    def _parse_javascript_data(self, soup: BeautifulSoup) -> List[Dict]:
        """解析JavaScript生成的数据"""
        matches = []
        
        try:
            # 查找包含比赛数据的script标签
            scripts = soup.find_all('script')
            
            for script in scripts:
                if script.string:
                    script_content = script.string
                    
                    # 查找比赛数据模式
                    # 模式1: 查找包含比赛编号和队伍信息的行
                    match_pattern = r'周[一二三四五六日]\d{3}[^周]*?vs[^周]*?(?=周[一二三四五六日]\d{3}|$)'
                    match_blocks = re.findall(match_pattern, script_content, re.IGNORECASE | re.DOTALL)
                    
                    for block in match_blocks:
                        match_data = self._parse_javascript_match_block(block)
                        if match_data:
                            matches.append(match_data)
                    
                    # 模式2: 查找表格行数据
                    tr_pattern = r'<tr[^>]*class="[^"]*beginBet[^"]*"[^>]*>.*?</tr>'
                    tr_matches = re.findall(tr_pattern, script_content, re.DOTALL)
                    
                    for tr_html in tr_matches:
                        match_data = self._parse_tr_element(tr_html)
                        if match_data:
                            matches.append(match_data)
            
            logger.info(f"JavaScript解析找到 {len(matches)} 场比赛")
            return matches
            
        except Exception as e:
            logger.error(f"解析JavaScript数据失败: {e}")
            return []
    
    def _parse_javascript_match_block(self, block: str) -> Optional[Dict]:
        """解析JavaScript比赛数据块"""
        try:
            match_info = {}
            
            # 提取比赛编号
            match_number_match = re.search(r'周[一二三四五六日]\d{3}', block)
            if match_number_match:
                match_info['match_number'] = match_number_match.group(0)
            
            # 提取队伍信息
            team_patterns = [
                r'([^0-9<>\s]+?)\s+vs\s+([^0-9<>\s]+)',
                r'([^0-9<>\s]+?)\s+VS\s+([^0-9<>\s]+)',
                r'([^0-9<>\s]+?)\s+对\s+([^0-9<>\s]+)',
            ]
            
            for pattern in team_patterns:
                team_match = re.search(pattern, block, re.IGNORECASE)
                if team_match:
                    home_team = self._clean_team_name(team_match.group(1))
                    away_team = self._clean_team_name(team_match.group(2))
                    
                    if home_team and away_team:
                        match_info['home_team'] = home_team
                        match_info['away_team'] = away_team
                        break
            
            # 提取联赛信息
            league_patterns = [
                r'(欧联杯|西甲|荷甲|意杯|美职|日职|法乙|英联赛杯|葡超|芬兰超级联赛)',
                r'联赛[：:]\s*([^，,。\s]+)',
            ]
            
            for pattern in league_patterns:
                league_match = re.search(pattern, block)
                if league_match:
                    match_info['league_name'] = league_match.group(1)
                    break
            
            # 提取赔率信息
            odds_data = self._parse_odds_from_context(block)
            if odds_data:
                match_info.update(odds_data)
            
            # 设置默认值
            match_info['status'] = 'upcoming'
            match_info['match_time'] = datetime.now()
            match_info['match_date'] = datetime.now().date()
            
            return match_info if match_info.get('match_number') else None
            
        except Exception as e:
            logger.error(f"解析JavaScript比赛块失败: {e}")
            return None
    
    def _parse_tr_element(self, tr_html: str) -> Optional[Dict]:
        """解析表格行元素"""
        try:
            match_info = {}
            
            # 提取比赛编号
            match_number_match = re.search(r'mN="([^"]+)"', tr_html)
            if match_number_match:
                match_info['match_number'] = match_number_match.group(1)
            
            # 提取联赛信息
            league_match = re.search(r'm="([^"]+)"', tr_html)
            if league_match:
                match_info['league_name'] = league_match.group(1)
            
            # 提取时间信息
            time_match = re.search(r't="([^"]+)"', tr_html)
            if time_match:
                time_str = time_match.group(1)
                parsed_time = self._parse_time_string(time_str)
                if parsed_time:
                    match_info['match_time'] = parsed_time
                    match_info['match_date'] = parsed_time.date()
            
            # 提取让球信息
            handicap_match = re.search(r'rq="([^"]+)"', tr_html)
            if handicap_match:
                handicap = handicap_match.group(1)
                if handicap and handicap != '0':
                    match_info['handicap'] = handicap
            
            # 设置默认值
            match_info['status'] = 'upcoming'
            
            return match_info if match_info.get('match_number') else None
            
        except Exception as e:
            logger.error(f"解析表格行失败: {e}")
            return None
    
    def _enhanced_team_parsing(self, context: str, match_number: str) -> Optional[Dict]:
        """增强的队伍解析方法"""
        try:
            team_info = {}
            
            # 方法1: 使用更精确的正则表达式
            enhanced_patterns = [
                # 标准格式: 主队 vs 客队
                r'([^0-9<>\s\[\]]+?)\s+vs\s+([^0-9<>\s\[\]]+)',
                r'([^0-9<>\s\[\]]+?)\s+VS\s+([^0-9<>\s\[\]]+)',
                r'([^0-9<>\s\[\]]+?)\s+对\s+([^0-9<>\s\[\]]+)',
                # 紧凑格式: 主队vs客队
                r'([^0-9<>\s\[\]]+?)vs([^0-9<>\s\[\]]+)',
                r'([^0-9<>\s\[\]]+?)VS([^0-9<>\s\[\]]+)',
                # 中文格式: 主队对客队
                r'([^0-9<>\s\[\]]+?)对([^0-9<>\s\[\]]+)',
            ]
            
            for pattern in enhanced_patterns:
                match = re.search(pattern, context, re.IGNORECASE)
                if match:
                    home_team = self._clean_team_name(match.group(1))
                    away_team = self._clean_team_name(match.group(2))
                    
                    if home_team and away_team and len(home_team) > 1 and len(away_team) > 1:
                        team_info['home_team'] = home_team
                        team_info['away_team'] = away_team
                        logger.debug(f"增强解析成功: {home_team} vs {away_team}")
                        return team_info
            
            # 方法2: 基于比赛编号的智能解析
            if match_number in context:
                # 从比赛编号后开始查找
                match_pos = context.find(match_number)
                if match_pos != -1:
                    after_match = context[match_pos + len(match_number):]
                    
                    # 查找队伍名称模式
                    team_patterns = [
                        r'([^0-9<>\s\[\]]+?)\s+vs\s+([^0-9<>\s\[\]]+)',
                        r'([^0-9<>\s\[\]]+?)\s+VS\s+([^0-9<>\s\[\]]+)',
                        r'([^0-9<>\s\[\]]+?)\s+对\s+([^0-9<>\s\[\]]+)',
                    ]
                    
                    for pattern in team_patterns:
                        match = re.search(pattern, after_match, re.IGNORECASE)
                        if match:
                            home_team = self._clean_team_name(match.group(1))
                            away_team = self._clean_team_name(match.group(2))
                            
                            if home_team and away_team and len(home_team) > 1 and len(away_team) > 1:
                                team_info['home_team'] = home_team
                                team_info['away_team'] = away_team
                                logger.debug(f"智能解析成功: {home_team} vs {away_team}")
                                return team_info
            
            # 方法3: 基于HTML标签的解析
            html_patterns = [
                r'<td[^>]*>([^<]+?)</td>\s*<td[^>]*>vs</td>\s*<td[^>]*>([^<]+?)</td>',
                r'<td[^>]*>([^<]+?)</td>\s*<td[^>]*>VS</td>\s*<td[^>]*>([^<]+?)</td>',
                r'<td[^>]*>([^<]+?)</td>\s*<td[^>]*>对</td>\s*<td[^>]*>([^<]+?)</td>',
            ]
            
            for pattern in html_patterns:
                match = re.search(pattern, context, re.IGNORECASE | re.DOTALL)
                if match:
                    home_team = self._clean_team_name(match.group(1))
                    away_team = self._clean_team_name(match.group(2))
                    
                    if home_team and away_team and len(home_team) > 1 and len(away_team) > 1:
                        team_info['home_team'] = home_team
                        team_info['away_team'] = away_team
                        logger.debug(f"HTML解析成功: {home_team} vs {away_team}")
                        return team_info
            
            return None
            
        except Exception as e:
            logger.error(f"增强队伍解析失败: {context}, 错误: {e}")
            return None

def main():
    """测试函数"""
    scraper = ZgzcwJczqScraper()
    result = scraper.scrape_jczq_data()
    print(f"爬取结果: {result}")

if __name__ == "__main__":
    main()
