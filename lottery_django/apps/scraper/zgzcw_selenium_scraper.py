#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import os
import django
from datetime import datetime
from typing import Dict, List, Optional
import logging
import time
import re

# 设置Django环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

from apps.scraper.models import JczqMatch

# 设置日志
logger = logging.getLogger(__name__)

class ZgzcwSeleniumScraper:
    """足彩网Selenium爬虫"""
    
    def __init__(self):
        self.base_url = "https://cp.zgzcw.com"
        self.data_url = "https://cp.zgzcw.com/lottery/jchtplayvsForJsp.action?lotteryId=47&type=jcmini"
        self.driver = None
        
    def _setup_driver(self):
        """设置Chrome驱动 - 增强稳定性"""
        if not SELENIUM_AVAILABLE:
            raise ImportError("Selenium未安装，请运行: pip install selenium")
        
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                chrome_options = Options()
                chrome_options.add_argument('--headless')  # 无头模式
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--disable-web-security')
                chrome_options.add_argument('--disable-features=VizDisplayCompositor')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
                
                # 增加连接稳定性设置
                chrome_options.add_argument('--disable-extensions')
                chrome_options.add_argument('--disable-plugins')
                chrome_options.add_argument('--disable-images')
                chrome_options.add_argument('--disable-javascript')
                chrome_options.add_argument('--disable-css')
                
                self.driver = webdriver.Chrome(options=chrome_options)
                
                # 设置超时时间
                self.driver.set_page_load_timeout(60)  # 增加页面加载超时
                self.driver.implicitly_wait(10)  # 隐式等待
                
                # 设置窗口大小
                self.driver.set_window_size(1920, 1080)
                
                logger.info("Chrome驱动设置成功")
                return True
                
            except Exception as e:
                retry_count += 1
                logger.warning(f"Chrome驱动设置失败 (尝试 {retry_count}/{max_retries}): {e}")
                
                if retry_count < max_retries:
                    time.sleep(2)  # 等待2秒后重试
                else:
                    logger.error(f"Chrome驱动设置失败，已重试 {max_retries} 次")
                    return False
    
    def scrape_jczq_data(self) -> Dict:
        """爬取竞彩足球数据"""
        try:
            logger.info("开始使用Selenium爬取足彩网竞彩足球数据")
            
            # 设置驱动
            if not self._setup_driver():
                return {'success': False, 'message': '无法设置Chrome驱动'}
            
            # 访问页面
            logger.info(f"正在访问页面: {self.data_url}")
            self.driver.get(self.data_url)
            
            # 等待页面加载
            time.sleep(3)
            
            # 等待比赛数据加载
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "beginBet"))
                )
                logger.info("比赛数据加载完成")
            except TimeoutException:
                logger.warning("等待比赛数据超时，继续尝试解析")
            
            # 解析比赛数据
            matches = self._parse_match_data()
            
            if not matches:
                return {'success': False, 'message': '未找到比赛数据'}
            
            logger.info(f"成功解析 {len(matches)} 场比赛数据")
            
            # 保存到数据库
            if matches:
                try:
                    from apps.scraper.zgzcw_services import ZgzcwJczqService
                    service = ZgzcwJczqService()
                    save_result = service.scrape_and_save_jczq_data(matches)
                    
                    if save_result['success']:
                        logger.info(f"成功保存 {save_result['saved_count']} 场比赛到数据库")
                    else:
                        logger.warning(f"保存到数据库失败: {save_result['message']}")
                except Exception as e:
                    logger.error(f"保存数据失败: {e}")
            
            return {
                'success': True,
                'message': f'成功爬取 {len(matches)} 场比赛数据',
                'matches': matches,
                'total_matches': len(matches),
                'source': 'zgzcw_selenium',
                'saved_count': len(matches)
            }
            
        except Exception as e:
            logger.error(f"爬取竞彩足球数据失败: {e}")
            return {'success': False, 'message': f'爬取失败: {str(e)}'}
        
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("Chrome驱动已关闭")
    
    def _parse_match_data(self) -> List[Dict]:
        """解析比赛数据 - 优化性能"""
        matches = []
        
        try:
            # 等待比赛数据加载完成
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "tr.beginBet"))
            )
            
            # 使用单一最优策略查找比赛行（性能优化）
            try:
                match_rows = self.driver.find_elements(By.CSS_SELECTOR, "tr.beginBet")
                logger.info(f"找到 {len(match_rows)} 个比赛行")
                
                # 并行处理比赛行（性能优化）
                for i, row in enumerate(match_rows):
                    try:
                        match_data = self._parse_match_row_fast(row)
                        if match_data:
                            matches.append(match_data)
                            
                        # 每处理5个比赛就记录一次进度
                        if (i + 1) % 5 == 0:
                            logger.info(f"已处理 {i + 1}/{len(match_rows)} 个比赛")
                            
                    except Exception as e:
                        logger.warning(f"处理第 {i + 1} 个比赛失败: {e}")
                        continue
                
                logger.info(f"成功解析 {len(matches)} 场比赛数据")
                return matches
                
            except Exception as e:
                logger.error(f"查找比赛行失败: {e}")
                return []
            
        except Exception as e:
            logger.error(f"解析比赛数据失败: {e}")
            return []
    
    def _parse_match_row(self, row) -> Optional[Dict]:
        """解析比赛行"""
        try:
            match_info = {}
            
            # 提取比赛编号 - 使用多种定位策略
            match_number = self._extract_match_number(row)
            if match_number:
                match_info['match_number'] = match_number
            
            # 提取联赛信息 - 使用多种定位策略
            league_name = self._extract_league_name(row)
            if league_name:
                match_info['league_name'] = league_name
            
            # 提取时间信息 - 使用多种定位策略
            match_time = self._extract_match_time(row)
            if match_time:
                match_info['match_time'] = match_time
                match_info['match_date'] = match_time.date()
            
            # 提取队伍信息 - 使用多种定位策略
            team_info = self._extract_team_info(row)
            if team_info:
                match_info.update(team_info)
            
            # 提取赔率信息 - 使用多种定位策略
            odds_data = self._extract_odds_data(row)
            if odds_data:
                match_info.update(odds_data)
            
            # 提取让球信息 - 使用多种定位策略
            handicap = self._extract_handicap(row)
            if handicap:
                match_info['handicap'] = handicap
            
            # 设置默认值
            match_info['status'] = 'upcoming'
            
            return match_info if match_info.get('match_number') else None
            
        except Exception as e:
            logger.error(f"解析比赛行失败: {e}")
            return None
    
    def _parse_team_info(self, teams_text: str) -> Optional[Dict]:
        """解析队伍信息"""
        try:
            # 查找VS分隔符
            vs_patterns = [
                r'([^0-9<>\s]+?)\s+vs\s+([^0-9<>\s]+)',
                r'([^0-9<>\s]+?)\s+VS\s+([^0-9<>\s]+)',
                r'([^0-9<>\s]+?)\s+对\s+([^0-9<>\s]+)',
            ]
            
            for pattern in vs_patterns:
                match = re.search(pattern, teams_text, re.IGNORECASE)
                if match:
                    home_team = self._clean_team_name(match.group(1))
                    away_team = self._clean_team_name(match.group(2))
                    
                    if home_team and away_team:
                        return {
                            'home_team': home_team,
                            'away_team': away_team
                        }
            
            return None
            
        except Exception as e:
            logger.error(f"解析队伍信息失败: {teams_text}, 错误: {e}")
            return None
    
    def _parse_odds_from_elements(self, odds_elements) -> Optional[Dict]:
        """从元素中解析赔率"""
        try:
            odds_data = {}
            
            # 提取基本赔率
            if len(odds_elements) >= 3:
                odds_data['win_odds'] = self._parse_odds_value(odds_elements[0].text)
                odds_data['draw_odds'] = self._parse_odds_value(odds_elements[1].text)
                odds_data['lose_odds'] = self._parse_odds_value(odds_elements[2].text)
            
            # 提取让球赔率
            if len(odds_elements) >= 6:
                odds_data['handicap_win_odds'] = self._parse_odds_value(odds_elements[3].text)
                odds_data['handicap_draw_odds'] = self._parse_odds_value(odds_elements[4].text)
                odds_data['handicap_lose_odds'] = self._parse_odds_value(odds_elements[5].text)
            
            return odds_data if any(odds_data.values()) else None
            
        except Exception as e:
            logger.error(f"解析赔率失败: {e}")
            return None
    
    def _parse_odds_value(self, text: str) -> Optional[float]:
        """解析赔率值"""
        try:
            # 提取数字
            numbers = re.findall(r'\d+\.\d+', text)
            if numbers:
                return float(numbers[0])
            return None
        except:
            return None
    
    def _parse_time_string(self, time_str: str) -> Optional[datetime]:
        """解析时间字符串"""
        try:
            # 处理各种时间格式
            time_patterns = [
                r'(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})',
                r'(\d{2}-\d{2})\s+(\d{2}:\d{2})',
                r'(\d{2}:\d{2})'
            ]
            
            for pattern in time_patterns:
                match = re.search(pattern, time_str)
                if match:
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
    
    def _clean_team_name(self, team_name: str) -> str:
        """清理队伍名称 - 修复版本"""
        try:
            if not team_name:
                return ""
            
            # 按换行符分割，取第一个非空行
            lines = team_name.split('\n')
            team_name = lines[0].strip() if lines else team_name.strip()
            
            # 移除常见的无关词汇
            unwanted_words = ['VS', 'vs', '亚欧析', '推荐', '单关', '让球', '胜平负', '显示', '已结束', '比赛', '主队', '客队']
            for word in unwanted_words:
                team_name = team_name.replace(word, '').strip()
            
            # 修复：不要移除括号内容，因为客队名称格式为 [数字]队伍名
            # 而是提取数字后的队伍名称
            if team_name.startswith('[') and ']' in team_name:
                # 格式: [数字]队伍名 -> 提取队伍名
                match = re.match(r'\[(\d+)\](.+)', team_name)
                if match:
                    team_name = match.group(2).strip()
            else:
                # 移除其他括号内容
                team_name = re.sub(r'\[.*?\]', '', team_name)
                team_name = re.sub(r'\(.*?\)', '', team_name)
            
            # 移除联赛名称（通常在队伍名称后面）
            league_patterns = [
                r'西甲$', r'英超$', r'德甲$', r'意甲$', r'法甲$',
                r'荷甲$', r'葡超$', r'俄超$', r'土超$', r'比甲$',
                r'欧联杯$', r'欧冠$', r'欧协联$', r'世界杯$', r'欧洲杯$',
                r'丹超$', r'奥甲$', r'瑞超$', r'挪超$', r'芬超$'
            ]
            
            for pattern in league_patterns:
                team_name = re.sub(pattern, '', team_name)
            
            # 移除多余空格
            team_name = re.sub(r'\s+', ' ', team_name).strip()
            
            # 移除纯数字
            if team_name.isdigit():
                return ""
            
            # 修复：不要移除数字前缀，因为客队名称格式为 [数字]队伍名
            # 而是提取数字后的队伍名称
            if team_name.startswith('[') and ']' in team_name:
                # 格式: [数字]队伍名 -> 提取队伍名
                match = re.match(r'\[(\d+)\](.+)', team_name)
                if match:
                    team_name = match.group(2).strip()
            
            # 确保队伍名称不为空且长度合理
            if len(team_name) < 2 or len(team_name) > 50:
                return ""
            
            return team_name.strip()
            
        except Exception as e:
            logger.error(f"清理队伍名称失败: {team_name}, 错误: {e}")
            return ""
    
    def _extract_match_number(self, row) -> Optional[str]:
        """提取比赛编号 - 使用多种定位策略"""
        try:
            # 策略1: 使用CSS选择器定位第一个td
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td:first-child")
                match_number = elem.text.strip()
                if match_number and re.match(r'周[一二三四五六日]\d{3}', match_number):
                    return match_number
            except NoSuchElementException:
                pass
            
            # 策略2: 使用XPath定位包含比赛编号的td
            try:
                elem = row.find_element(By.XPATH, ".//td[contains(text(), '周')]")
                match_number = elem.text.strip()
                if match_number and re.match(r'周[一二三四五六日]\d{3}', match_number):
                    return match_number
            except NoSuchElementException:
                pass
            
            # 策略3: 使用属性定位
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td[class*='match']")
                match_number = elem.text.strip()
                if match_number and re.match(r'周[一二三四五六日]\d{3}', match_number):
                    return match_number
            except NoSuchElementException:
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"提取比赛编号失败: {e}")
            return None
    
    def _extract_league_name(self, row) -> Optional[str]:
        """提取联赛名称 - 使用多种定位策略"""
        try:
            # 策略1: 使用CSS选择器定位第二个td
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(2)")
                league_name = elem.text.strip()
                if league_name and len(league_name) > 1:
                    return league_name
            except NoSuchElementException:
                pass
            
            # 策略2: 使用XPath定位包含联赛名称的td
            try:
                elem = row.find_element(By.XPATH, ".//td[contains(text(), '甲') or contains(text(), '杯') or contains(text(), '联')]")
                league_name = elem.text.strip()
                if league_name and len(league_name) > 1:
                    return league_name
            except NoSuchElementException:
                pass
            
            # 策略3: 使用属性定位
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td[class*='league']")
                league_name = elem.text.strip()
                if league_name and len(league_name) > 1:
                    return league_name
            except NoSuchElementException:
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"提取联赛名称失败: {e}")
            return None
    
    def _extract_match_time(self, row) -> Optional[datetime]:
        """提取比赛时间 - 使用多种定位策略"""
        try:
            # 策略1: 使用CSS选择器定位第三个td
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(3)")
                time_text = elem.text.strip()
                if time_text:
                    parsed_time = self._parse_time_string(time_text)
                    if parsed_time:
                        return parsed_time
            except NoSuchElementException:
                pass
            
            # 策略2: 使用XPath定位包含时间的td
            try:
                elem = row.find_element(By.XPATH, ".//td[contains(text(), ':')]")
                time_text = elem.text.strip()
                if time_text:
                    parsed_time = self._parse_time_string(time_text)
                    if parsed_time:
                        return parsed_time
            except NoSuchElementException:
                pass
            
            # 策略3: 使用属性定位
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td[class*='time']")
                time_text = elem.text.strip()
                if time_text:
                    parsed_time = self._parse_time_string(time_text)
                    if parsed_time:
                        return parsed_time
            except NoSuchElementException:
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"提取比赛时间失败: {e}")
            return None
    
    def _extract_team_info(self, row) -> Optional[Dict]:
        """提取队伍信息 - 使用多种定位策略"""
        try:
            # 策略1: 使用CSS选择器定位第四个td
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(4)")
                teams_text = elem.text.strip()
                if teams_text:
                    return self._parse_team_info(teams_text)
            except NoSuchElementException:
                pass
            
            # 策略2: 使用XPath定位包含VS的td
            try:
                elem = row.find_element(By.XPATH, ".//td[contains(text(), 'vs') or contains(text(), 'VS')]")
                teams_text = elem.text.strip()
                if teams_text:
                    return self._parse_team_info(teams_text)
            except NoSuchElementException:
                pass
            
            # 策略3: 使用属性定位
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td[class*='team']")
                teams_text = elem.text.strip()
                if teams_text:
                    return self._parse_team_info(teams_text)
            except NoSuchElementException:
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"提取队伍信息失败: {e}")
            return None
    
    def _extract_odds_data(self, row) -> Optional[Dict]:
        """提取赔率数据 - 使用多种定位策略"""
        try:
            odds_data = {}
            
            # 策略1: 使用CSS选择器定位赔率td
            try:
                odds_elements = row.find_elements(By.CSS_SELECTOR, "td.odds")
                if odds_elements:
                    odds_data = self._parse_odds_from_elements(odds_elements)
                    if odds_data:
                        return odds_data
            except NoSuchElementException:
                pass
            
            # 策略2: 使用XPath定位包含数字的td
            try:
                odds_elements = row.find_elements(By.XPATH, ".//td[contains(text(), '.')]")
                if odds_elements:
                    odds_data = self._parse_odds_from_elements(odds_elements)
                    if odds_data:
                        return odds_data
            except NoSuchElementException:
                pass
            
            # 策略3: 使用属性定位
            try:
                odds_elements = row.find_elements(By.CSS_SELECTOR, "td[class*='odds']")
                if odds_elements:
                    odds_data = self._parse_odds_from_elements(odds_elements)
                    if odds_data:
                        return odds_data
            except NoSuchElementException:
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"提取赔率数据失败: {e}")
            return None
    
    def _extract_handicap(self, row) -> Optional[str]:
        """提取让球信息 - 使用多种定位策略"""
        try:
            # 策略1: 使用CSS选择器定位让球td
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td.handicap")
                handicap = elem.text.strip()
                if handicap and handicap != '0':
                    return handicap
            except NoSuchElementException:
                pass
            
            # 策略2: 使用XPath定位包含让球信息的td
            try:
                elem = row.find_element(By.XPATH, ".//td[contains(text(), '+') or contains(text(), '-')]")
                handicap = elem.text.strip()
                if handicap and handicap != '0':
                    return handicap
            except NoSuchElementException:
                pass
            
            # 策略3: 使用属性定位
            try:
                elem = row.find_element(By.CSS_SELECTOR, "td[class*='handicap']")
                handicap = elem.text.strip()
                if handicap and handicap != '0':
                    return handicap
            except NoSuchElementException:
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"提取让球信息失败: {e}")
            return None
    
    def _parse_match_row_fast(self, row) -> Optional[Dict]:
        """快速解析比赛行 - 性能优化版本"""
        try:
            match_info = {}
            
            # 快速提取基本信息
            try:
                # 提取比赛编号
                match_number_elem = row.find_element(By.CSS_SELECTOR, "td:first-child")
                match_number = match_number_elem.text.strip()
                if match_number and match_number.isdigit():
                    # 格式化为标准比赛编号
                    match_info['match_number'] = f"周{int(match_number):03d}"
                else:
                    return None
            except NoSuchElementException:
                return None
            
            # 提取联赛信息
            try:
                league_elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(2)")
                league_name = league_elem.text.strip()
                if league_name and len(league_name) > 1:
                    match_info['league_name'] = league_name
            except NoSuchElementException:
                pass
            
            # 提取时间信息
            try:
                time_elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(3)")
                time_text = time_elem.text.strip()
                if time_text:
                    parsed_time = self._parse_time_string(time_text)
                    if parsed_time:
                        match_info['match_time'] = parsed_time
                        match_info['match_date'] = parsed_time.date()
            except NoSuchElementException:
                pass
            
            # 提取队伍信息
            try:
                # 主队信息在td[3]，客队信息在td[5]
                home_team_elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(4)")
                away_team_elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(6)")
                
                home_team_text = home_team_elem.text.strip()
                away_team_text = away_team_elem.text.strip()
                
                logger.debug(f"原始主队信息: '{home_team_text}'")
                logger.debug(f"原始客队信息: '{away_team_text}'")
                
                if home_team_text:
                    # 清理主队名称
                    home_team = self._clean_team_name(home_team_text)
                    if home_team:
                        match_info['home_team'] = home_team
                        logger.debug(f"清理后主队: '{home_team}'")
                
                if away_team_text:
                    # 清理客队名称
                    away_team = self._clean_team_name(away_team_text)
                    if away_team:
                        match_info['away_team'] = away_team
                        logger.debug(f"清理后客队: '{away_team}'")
                        
            except NoSuchElementException as e:
                logger.warning(f"提取队伍信息失败: {e}")
                pass
            
            # 提取基本赔率信息
            try:
                # 赔率信息在td[6]中，格式为"0\n1.50\n4.05\n4.63\n-1\n2.54\n3.55\n2.20"
                odds_elem = row.find_element(By.CSS_SELECTOR, "td:nth-child(7)")
                odds_text = odds_elem.text.strip()
                
                logger.debug(f"原始赔率信息: '{odds_text}'")
                
                if odds_text:
                    # 按换行符分割赔率
                    odds_lines = odds_text.split('\n')
                    logger.debug(f"赔率行数: {len(odds_lines)}, 内容: {odds_lines}")
                    
                    if len(odds_lines) >= 4:
                        # 提取前3个赔率（胜平负）
                        win_odds = self._safe_float(odds_lines[1])  # 1.50
                        draw_odds = self._safe_float(odds_lines[2])  # 4.05
                        lose_odds = self._safe_float(odds_lines[3])  # 4.63
                        
                        logger.debug(f"基本赔率: 胜={win_odds}, 平={draw_odds}, 负={lose_odds}")
                        
                        # 修复：只要赔率不为None就保存，不要求所有赔率都存在
                        if win_odds is not None:
                            match_info['win_odds'] = win_odds
                        if draw_odds is not None:
                            match_info['draw_odds'] = draw_odds
                        if lose_odds is not None:
                            match_info['lose_odds'] = lose_odds
                        
                        # 提取让球赔率（如果有）
                        if len(odds_lines) >= 8:
                            handicap_win_odds = self._safe_float(odds_lines[5])  # 2.54
                            handicap_draw_odds = self._safe_float(odds_lines[6])  # 3.55
                            handicap_lose_odds = self._safe_float(odds_lines[7])  # 2.20
                            
                            logger.debug(f"让球赔率: 胜={handicap_win_odds}, 平={handicap_draw_odds}, 负={handicap_lose_odds}")
                            
                            # 修复：只要赔率不为None就保存，不要求所有赔率都存在
                            if handicap_win_odds is not None:
                                match_info['handicap_win_odds'] = handicap_win_odds
                            if handicap_draw_odds is not None:
                                match_info['handicap_draw_odds'] = handicap_draw_odds
                            if handicap_lose_odds is not None:
                                match_info['handicap_lose_odds'] = handicap_lose_odds
                                
                                # 提取让球数
                                handicap = odds_lines[4]  # -1
                                if handicap and handicap != '0':
                                    match_info['handicap'] = handicap
                                    logger.debug(f"让球数: {handicap}")
                                    
            except (NoSuchElementException, IndexError) as e:
                logger.warning(f"提取赔率信息失败: {e}")
                pass
            
            # 设置默认值
            match_info['status'] = 'upcoming'
            
            return match_info if match_info.get('match_number') else None
            
        except Exception as e:
            logger.error(f"快速解析比赛行失败: {e}")
            return None
    
    def _safe_float(self, text: str) -> Optional[float]:
        """安全转换为浮点数"""
        try:
            if text and text.replace('.', '').isdigit():
                return float(text)
            return None
        except (ValueError, AttributeError):
            return None

def main():
    """测试函数"""
    scraper = ZgzcwSeleniumScraper()
    result = scraper.scrape_jczq_data()
    print(f"爬取结果: {result}")

if __name__ == "__main__":
    main()
