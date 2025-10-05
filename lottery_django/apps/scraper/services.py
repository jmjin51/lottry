import requests
from bs4 import BeautifulSoup
import json
import re
from datetime import datetime, timedelta
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
import logging
import random
import time
from urllib.parse import urljoin
from functools import wraps
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .models import LotteryMatch, OddsRecord, ScrapingLog, OddsAnalysis, LotteryResult

logger = logging.getLogger('lottery_django.scraper')


class SportteryScraper:
    """体彩竞彩足球胜平负赔率爬虫"""
    
    def __init__(self):
        self.base_url = "https://www.sporttery.cn"
        self.target_url = "https://www.sporttery.cn/jc/jsq/zqspf/"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def scrape_odds_data(self):
        """爬取赔率数据"""
        log_entry = ScrapingLog.objects.create(
            source_url=self.target_url,
            status='success'
        )
        
        try:
            logger.info(f"开始爬取体彩竞彩足球胜平负赔率数据: {self.target_url}")
            
            # 获取页面内容
            response = self.session.get(self.target_url, timeout=30)
            response.raise_for_status()
            
            # 解析HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 查找比赛数据
            matches_data = self._extract_matches_data(soup)
            
            # 处理比赛数据
            processed_matches = 0
            created_odds = 0
            
            for match_data in matches_data:
                try:
                    match, odds_created = self._process_match_data(match_data)
                    if match:
                        processed_matches += 1
                        created_odds += odds_created
                except Exception as e:
                    logger.error(f"处理比赛数据失败: {e}")
                    continue
            
            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.odds_records_created = created_odds
            log_entry.status = 'success' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()
            
            logger.info(f"爬取完成: 发现{len(matches_data)}场比赛, 创建{created_odds}条赔率记录")
            
            return {
                'success': True,
                'matches_found': len(matches_data),
                'odds_created': created_odds,
                'log_id': log_entry.id
            }
            
        except Exception as e:
            logger.error(f"爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()
            
            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }
    
    def _extract_matches_data(self, soup):
        """从HTML中提取比赛数据"""
        matches_data = []
        
        try:
            # 查找包含比赛数据的容器
            # 根据实际网站结构调整选择器
            match_containers = soup.find_all('div', class_=re.compile(r'match|game|item'))
            
            for container in match_containers:
                match_data = self._parse_match_container(container)
                if match_data:
                    matches_data.append(match_data)
            
            # 如果没找到，尝试其他选择器
            if not matches_data:
                # 尝试查找表格数据
                tables = soup.find_all('table')
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        match_data = self._parse_table_row(row)
                        if match_data:
                            matches_data.append(match_data)
            
            # 如果还是没找到，尝试查找JSON数据
            if not matches_data:
                scripts = soup.find_all('script')
                for script in scripts:
                    if script.string and 'match' in script.string.lower():
                        json_data = self._extract_json_from_script(script.string)
                        if json_data:
                            matches_data.extend(json_data)
            
        except Exception as e:
            logger.error(f"提取比赛数据失败: {e}")
        
        return matches_data
    
    def _parse_match_container(self, container):
        """解析比赛容器"""
        try:
            # 提取比赛基本信息
            match_data = {
                'home_team': '',
                'away_team': '',
                'match_time': '',
                'league_name': '',
                'odds': {}
            }
            
            # 查找队伍名称
            team_elements = container.find_all(['span', 'div'], class_=re.compile(r'team|home|away'))
            if len(team_elements) >= 2:
                match_data['home_team'] = team_elements[0].get_text(strip=True)
                match_data['away_team'] = team_elements[1].get_text(strip=True)
            
            # 查找时间信息
            time_element = container.find(['span', 'div'], class_=re.compile(r'time|date'))
            if time_element:
                match_data['match_time'] = time_element.get_text(strip=True)
            
            # 查找联赛信息
            league_element = container.find(['span', 'div'], class_=re.compile(r'league|competition'))
            if league_element:
                match_data['league_name'] = league_element.get_text(strip=True)
            
            # 查找赔率信息
            odds_elements = container.find_all(['span', 'div'], class_=re.compile(r'odds|rate|price'))
            for i, odds_elem in enumerate(odds_elements[:3]):  # 最多3个赔率
                odds_value = self._parse_odds_value(odds_elem.get_text(strip=True))
                if odds_value:
                    bet_types = ['win', 'draw', 'lose']
                    if i < len(bet_types):
                        match_data['odds'][bet_types[i]] = odds_value
            
            # 验证数据完整性
            if match_data['home_team'] and match_data['away_team']:
                return match_data
            
        except Exception as e:
            logger.error(f"解析比赛容器失败: {e}")
        
        return None
    
    def _parse_table_row(self, row):
        """解析表格行"""
        try:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4:  # 至少需要队伍名、时间、赔率
                return None
            
            match_data = {
                'home_team': '',
                'away_team': '',
                'match_time': '',
                'league_name': '',
                'odds': {}
            }
            
            # 假设表格结构: 联赛 | 主队 | 客队 | 时间 | 胜赔 | 平赔 | 负赔
            if len(cells) >= 7:
                match_data['league_name'] = cells[0].get_text(strip=True)
                match_data['home_team'] = cells[1].get_text(strip=True)
                match_data['away_team'] = cells[2].get_text(strip=True)
                match_data['match_time'] = cells[3].get_text(strip=True)
                
                # 赔率
                odds_values = []
                for i in range(4, min(7, len(cells))):
                    odds_value = self._parse_odds_value(cells[i].get_text(strip=True))
                    if odds_value:
                        odds_values.append(odds_value)
                
                if len(odds_values) >= 3:
                    match_data['odds'] = {
                        'win': odds_values[0],
                        'draw': odds_values[1],
                        'lose': odds_values[2]
                    }
            
            if match_data['home_team'] and match_data['away_team']:
                return match_data
            
        except Exception as e:
            logger.error(f"解析表格行失败: {e}")
        
        return None
    
    def _extract_json_from_script(self, script_content):
        """从脚本中提取JSON数据"""
        try:
            # 查找JSON数据
            json_pattern = r'\{.*"matches".*\}'
            matches = re.findall(json_pattern, script_content, re.DOTALL)
            
            matches_data = []
            for match_json in matches:
                try:
                    data = json.loads(match_json)
                    if 'matches' in data:
                        matches_data.extend(data['matches'])
                except json.JSONDecodeError:
                    continue
            
            return matches_data
            
        except Exception as e:
            logger.error(f"提取JSON数据失败: {e}")
        
        return []
    
    def _parse_odds_value(self, odds_text):
        """解析赔率值"""
        try:
            # 清理文本
            odds_text = re.sub(r'[^\d.]', '', odds_text)
            if odds_text:
                return Decimal(odds_text)
        except Exception as e:
            logger.error(f"解析赔率值失败: {e}")
        
        return None
    
    def _parse_match_time(self, time_text):
        """解析比赛时间"""
        try:
            # 处理各种时间格式
            if not time_text:
                return None
            
            # 移除多余的空格和字符
            time_text = re.sub(r'\s+', ' ', time_text.strip())
            
            # 尝试解析不同的时间格式
            time_formats = [
                '%Y-%m-%d %H:%M',
                '%m-%d %H:%M',
                '%Y/%m/%d %H:%M',
                '%m/%d %H:%M',
                '%H:%M',
            ]
            
            for fmt in time_formats:
                try:
                    parsed_time = datetime.strptime(time_text, fmt)
                    # 如果是只有时间没有日期，使用今天
                    if fmt == '%H:%M':
                        today = timezone.now().date()
                        parsed_time = datetime.combine(today, parsed_time.time())
                    return timezone.make_aware(parsed_time)
                except ValueError:
                    continue
            
            # 如果都解析失败，返回None
            return None
            
        except Exception as e:
            logger.error(f"解析比赛时间失败: {e}")
            return None
    
    @transaction.atomic
    def _process_match_data(self, match_data):
        """处理比赛数据"""
        try:
            # 解析比赛时间
            match_time = self._parse_match_time(match_data.get('match_time'))
            if not match_time:
                logger.warning(f"无法解析比赛时间: {match_data.get('match_time')}")
                return None, 0
            
            # 创建或获取比赛记录
            match_id = f"{match_data['home_team']}_{match_data['away_team']}_{match_time.strftime('%Y%m%d%H%M')}"
            
            match, created = LotteryMatch.objects.get_or_create(
                match_id=match_id,
                defaults={
                    'league_name': match_data.get('league_name', '未知联赛'),
                    'home_team': match_data['home_team'],
                    'away_team': match_data['away_team'],
                    'match_time': match_time,
                    'match_date': match_time.date(),
                }
            )
            
            # 创建赔率记录
            odds_created = 0
            for bet_type, odds_value in match_data.get('odds', {}).items():
                if odds_value:
                    odds_record, created = OddsRecord.objects.get_or_create(
                        match=match,
                        bet_type=bet_type,
                        recorded_at__date=match_time.date(),
                        defaults={
                            'odds_value': odds_value,
                            'source': 'sporttery'
                        }
                    )
                    if created:
                        odds_created += 1
            
            return match, odds_created
            
        except Exception as e:
            logger.error(f"处理比赛数据失败: {e}")
            return None, 0
    
    def analyze_odds_trends(self, match_id=None):
        """分析赔率趋势"""
        try:
            if match_id:
                matches = LotteryMatch.objects.filter(match_id=match_id)
            else:
                # 分析最近7天的比赛
                week_ago = timezone.now() - timedelta(days=7)
                matches = LotteryMatch.objects.filter(match_time__gte=week_ago)
            
            for match in matches:
                self._analyze_match_odds(match)
            
            logger.info(f"完成赔率趋势分析: {matches.count()}场比赛")
            
        except Exception as e:
            logger.error(f"分析赔率趋势失败: {e}")
    
    def _analyze_match_odds(self, match):
        """分析单场比赛的赔率趋势"""
        try:
            # 获取该比赛的所有赔率记录
            odds_records = OddsRecord.objects.filter(match=match).order_by('recorded_at')
            
            if not odds_records.exists():
                return
            
            # 计算平均赔率
            win_odds = odds_records.filter(bet_type='win').values_list('odds_value', flat=True)
            draw_odds = odds_records.filter(bet_type='draw').values_list('odds_value', flat=True)
            lose_odds = odds_records.filter(bet_type='lose').values_list('odds_value', flat=True)
            
            avg_win = sum(win_odds) / len(win_odds) if win_odds else Decimal('0')
            avg_draw = sum(draw_odds) / len(draw_odds) if draw_odds else Decimal('0')
            avg_lose = sum(lose_odds) / len(lose_odds) if lose_odds else Decimal('0')
            
            # 计算赔率变化
            win_change = None
            draw_change = None
            lose_change = None
            
            if len(win_odds) >= 2:
                win_change = win_odds[-1] - win_odds[0]
            if len(draw_odds) >= 2:
                draw_change = draw_odds[-1] - draw_odds[0]
            if len(lose_odds) >= 2:
                lose_change = lose_odds[-1] - lose_odds[0]
            
            # 创建分析记录
            OddsAnalysis.objects.create(
                match=match,
                avg_win_odds=avg_win,
                avg_draw_odds=avg_draw,
                avg_lose_odds=avg_lose,
                win_odds_change=win_change,
                draw_odds_change=draw_change,
                lose_odds_change=lose_change,
            )
            
        except Exception as e:
            logger.error(f"分析比赛赔率失败: {e}")


class MockScraper(SportteryScraper):
    """模拟爬虫，用于测试"""
    
    def scrape_odds_data(self):
        """模拟爬取数据"""
        log_entry = ScrapingLog.objects.create(
            source_url=self.target_url,
            status='success'
        )
        
        try:
            # 创建模拟数据
            mock_matches = [
                {
                    'home_team': '曼城',
                    'away_team': '利物浦',
                    'match_time': '2024-01-15 20:00',
                    'league_name': '英超',
                    'odds': {
                        'win': Decimal('2.10'),
                        'draw': Decimal('3.20'),
                        'lose': Decimal('3.50')
                    }
                },
                {
                    'home_team': '皇马',
                    'away_team': '巴萨',
                    'match_time': '2024-01-16 21:00',
                    'league_name': '西甲',
                    'odds': {
                        'win': Decimal('2.50'),
                        'draw': Decimal('3.00'),
                        'lose': Decimal('2.80')
                    }
                },
                {
                    'home_team': '拜仁',
                    'away_team': '多特蒙德',
                    'match_time': '2024-01-17 19:30',
                    'league_name': '德甲',
                    'odds': {
                        'win': Decimal('1.85'),
                        'draw': Decimal('3.40'),
                        'lose': Decimal('4.20')
                    }
                }
            ]
            
            processed_matches = 0
            created_odds = 0
            
            for match_data in mock_matches:
                match, odds_created = self._process_match_data(match_data)
                if match:
                    processed_matches += 1
                    created_odds += odds_created
            
            # 更新日志
            log_entry.matches_found = len(mock_matches)
            log_entry.odds_records_created = created_odds
            log_entry.status = 'success'
            log_entry.completed_at = timezone.now()
            log_entry.save()
            
            logger.info(f"模拟爬取完成: 发现{len(mock_matches)}场比赛, 创建{created_odds}条赔率记录")
            
            return {
                'success': True,
                'matches_found': len(mock_matches),
                'odds_created': created_odds,
                'log_id': log_entry.id
            }
            
        except Exception as e:
            logger.error(f"模拟爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()
            
            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }


def retry_on_failure(max_retries=3, delay=1, backoff=2):
    """重试装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    if retries >= max_retries:
                        logger.error(f"函数 {func.__name__} 重试 {max_retries} 次后仍然失败: {str(e)}")
                        raise e
                    
                    wait_time = delay * (backoff ** (retries - 1))
                    logger.warning(f"函数 {func.__name__} 第 {retries} 次失败，{wait_time}秒后重试: {str(e)}")
                    time.sleep(wait_time)
            return None
        return wrapper
    return decorator


class Lottery500Scraper:
    """500.com彩票数据爬虫"""
    
    def __init__(self):
        self.base_url = "https://datachart.500.com"
        self.session = requests.Session()
        
        # 配置重试策略
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=1
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # 设置请求头
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # 彩票配置
        self.lottery_configs = {
            'ssq': {
                'name': '双色球',
                'url': f'{self.base_url}/ssq/history/newinc/history.php',
                'params': {'limit': 100, 'sort': 0}
            },
            'dlt': {
                'name': '大乐透',
                'url': f'{self.base_url}/dlt/history/newinc/history.php',
                'params': {'limit': 100, 'sort': 0}
            },
            'qlc': {
                'name': '七乐彩',
                'url': f'{self.base_url}/qlc/history/newinc/history.php',
                'params': {'limit': 100, 'sort': 0}
            },
            'kl8': {
                'name': '快乐8',
                'url': 'https://kaijiang.500.com/kl8.shtml',
                'params': {}
            },
            'fc3d': {
                'name': '福彩3D',
                'url': 'https://datachart.500.com/sd/',
                'params': {}
            },
            'pl3': {
                'name': '排列3',
                'url': 'https://datachart.500.com/pls/',
                'params': {}
            },
            'pl5': {
                'name': '排列5',
                'url': 'https://datachart.500.com/plw/zoushi/jozs.shtml',
                'params': {}
            },
            'qxc': {
                'name': '七星彩',
                'url': 'https://datachart.500.com/qxc/',
                'params': {}
            }
        }
        
        # 错误统计
        self.error_stats = {
            'network_errors': 0,
            'parse_errors': 0,
            'data_errors': 0,
            'total_errors': 0
        }
    
    @retry_on_failure(max_retries=3, delay=2, backoff=2)
    def _make_request(self, url, params=None, timeout=30):
        """发送HTTP请求，带重试机制和编码修复"""
        try:
            # 随机延迟，避免被反爬虫
            time.sleep(random.uniform(1, 3))
            
            response = self.session.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            
            # 检测并修复编码
            try:
                import chardet
                detected_encoding = chardet.detect(response.content)['encoding']
                if detected_encoding:
                    response.encoding = detected_encoding
                    logger.debug(f"检测到编码: {detected_encoding}")
            except ImportError:
                logger.warning("chardet库未安装，使用默认编码")
            except Exception as e:
                logger.warning(f"编码检测失败: {e}")
            
            # 检查响应内容
            if not response.text or len(response.text) < 100:
                raise ValueError("响应内容为空或过短")
            
            return response
            
        except requests.exceptions.RequestException as e:
            self.error_stats['network_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"网络请求失败: {url}, 错误: {str(e)}")
            raise
        except Exception as e:
            self.error_stats['total_errors'] += 1
            logger.error(f"请求处理失败: {url}, 错误: {str(e)}")
            raise
    
    def _validate_lottery_data(self, data, lottery_type):
        """验证彩票数据的完整性"""
        required_fields = ['draw_number', 'draw_date', 'result_numbers']
        
        if not isinstance(data, dict):
            raise ValueError("数据格式错误：不是字典类型")
        
        for field in required_fields:
            if field not in data or not data[field]:
                raise ValueError(f"缺少必要字段: {field}")
        
        # 验证期号格式
        if not data['draw_number'].isdigit():
            raise ValueError(f"期号格式错误: {data['draw_number']}")
        
        # 验证开奖号码
        if not data['result_numbers'] or len(data['result_numbers'].strip()) < 3:
            raise ValueError(f"开奖号码格式错误: {data['result_numbers']}")
        
        # 针对不同彩票类型的特殊验证
        if lottery_type == 'ssq':
            # 双色球：6个红球 + 1个蓝球
            numbers = data['result_numbers'].split()
            if len(numbers) != 7:
                raise ValueError(f"双色球号码数量错误: 期望7个，实际{len(numbers)}个")
        elif lottery_type == 'qlc':
            # 七乐彩：8个号码（7个基本号码 + 1个特色号码）
            numbers = data['result_numbers'].split()
            if len(numbers) != 8:
                raise ValueError(f"七乐彩号码数量错误: 期望8个，实际{len(numbers)}个")
        elif lottery_type == 'pl3':
            # 排列三：3个号码
            numbers = data['result_numbers'].split()
            if len(numbers) != 3:
                raise ValueError(f"排列三号码数量错误: 期望3个，实际{len(numbers)}个")
            
            # 验证号码范围（0-9）
            for num in numbers:
                try:
                    num_int = int(num)
                    if not (0 <= num_int <= 9):
                        raise ValueError(f"排列三号码范围错误: {num} 不在0-9范围内")
                except ValueError:
                    raise ValueError(f"排列三号码格式错误: {num}")
            
            # 验证号码长度（每个号码应该是1位数字）
            for num in numbers:
                if len(num) != 1:
                    raise ValueError(f"排列三号码长度错误: {num} 应该是1位数字")
        elif lottery_type == 'pl5':
            # 排列五：5个号码
            numbers = data['result_numbers'].split()
            if len(numbers) != 5:
                raise ValueError(f"排列五号码数量错误: 期望5个，实际{len(numbers)}个")
            
            # 验证号码范围（0-9）
            for num in numbers:
                try:
                    num_int = int(num)
                    if not (0 <= num_int <= 9):
                        raise ValueError(f"排列五号码范围错误: {num} 不在0-9范围内")
                except ValueError:
                    raise ValueError(f"排列五号码格式错误: {num}")
            
            # 验证号码长度（每个号码应该是1位数字）
            for num in numbers:
                if len(num) != 1:
                    raise ValueError(f"排列五号码长度错误: {num} 应该是1位数字")
        
        elif lottery_type == 'qxc':
            # 七星彩：7个号码
            numbers = data['result_numbers'].split()
            if len(numbers) != 7:
                raise ValueError(f"七星彩号码数量错误: 期望7个，实际{len(numbers)}个")
            
            # 验证号码范围（0-14，七星彩可能包含两位数）
            for num in numbers:
                try:
                    num_int = int(num)
                    if not (0 <= num_int <= 14):
                        raise ValueError(f"七星彩号码范围错误: {num} 不在0-14范围内")
                except ValueError:
                    raise ValueError(f"七星彩号码格式错误: {num}")
            
            # 验证号码长度（每个号码应该是1-2位数字）
            for num in numbers:
                if not (1 <= len(num) <= 2):
                    raise ValueError(f"七星彩号码长度错误: {num} 应该是1-2位数字")
        elif lottery_type == 'dlt':
            # 大乐透：5个前区号码 + 2个后区号码
            result_str = data['result_numbers']
            if ' + ' not in result_str:
                raise ValueError("大乐透号码格式错误: 缺少分隔符")
            
            parts = result_str.split(' + ')
            if len(parts) != 2:
                raise ValueError("大乐透号码格式错误: 应该包含前区和后区")
            
            front_numbers = parts[0].split()
            back_numbers = parts[1].split()
            
            # 验证前区号码数量
            if len(front_numbers) != 5:
                raise ValueError(f"大乐透前区号码数量错误: 期望5个，实际{len(front_numbers)}个")
            
            # 验证后区号码数量
            if len(back_numbers) != 2:
                raise ValueError(f"大乐透后区号码数量错误: 期望2个，实际{len(back_numbers)}个")
            
            # 验证前区号码范围（01-35）
            for num in front_numbers:
                try:
                    num_int = int(num)
                    if not (1 <= num_int <= 35):
                        raise ValueError(f"大乐透前区号码范围错误: {num} 不在01-35范围内")
                except ValueError:
                    raise ValueError(f"大乐透前区号码格式错误: {num}")
            
            # 验证后区号码范围（01-12）
            for num in back_numbers:
                try:
                    num_int = int(num)
                    if not (1 <= num_int <= 12):
                        raise ValueError(f"大乐透后区号码范围错误: {num} 不在01-12范围内")
                except ValueError:
                    raise ValueError(f"大乐透后区号码格式错误: {num}")
            
            # 验证前区号码唯一性
            if len(set(front_numbers)) != len(front_numbers):
                raise ValueError("大乐透前区号码重复")
            
            # 验证后区号码唯一性
            if len(set(back_numbers)) != len(back_numbers):
                raise ValueError("大乐透后区号码重复")
        elif lottery_type == 'fc3d':
            # 福彩3D：3个号码
            numbers = data['result_numbers'].split()
            if len(numbers) != 3:
                raise ValueError(f"福彩3D号码数量错误: 期望3个，实际{len(numbers)}个")
            
            # 验证号码范围（0-9）
            for num in numbers:
                try:
                    num_int = int(num)
                    if not (0 <= num_int <= 9):
                        raise ValueError(f"福彩3D号码范围错误: {num} 不在0-9范围内")
                except ValueError:
                    raise ValueError(f"福彩3D号码格式错误: {num}")
            
            # 验证号码长度（每个号码应该是1位数字）
            for num in numbers:
                if len(num) != 1:
                    raise ValueError(f"福彩3D号码长度错误: {num} 应该是1位数字")
        elif lottery_type == 'kl8':
            # 快乐8：20个号码
            numbers = data['result_numbers'].split()
            if len(numbers) != 20:
                raise ValueError(f"快乐8号码数量错误: 期望20个，实际{len(numbers)}个")
            
            # 验证号码范围（01-80）
            for num in numbers:
                try:
                    num_int = int(num)
                    if not (1 <= num_int <= 80):
                        raise ValueError(f"快乐8号码范围错误: {num} 不在01-80范围内")
                except ValueError:
                    raise ValueError(f"快乐8号码格式错误: {num}")
            
            # 验证号码唯一性
            if len(set(numbers)) != len(numbers):
                raise ValueError("快乐8号码重复")
        
        return True
    
    @retry_on_failure(max_retries=2, delay=1, backoff=1.5)
    def _parse_lottery_data(self, html_content, lottery_type):
        """解析彩票数据，带错误处理"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            results = []
            
            # 双色球使用特殊的解析逻辑
            if lottery_type == 'ssq':
                return self._parse_ssq_data(soup)
            
            # 七乐彩使用特殊的解析逻辑
            if lottery_type == 'qlc':
                return self._parse_qlc_data(soup)
            
            # 排列三使用特殊的解析逻辑
            if lottery_type == 'pl3':
                return self._parse_pl3_data(soup)
            
            # 排列五使用特殊的解析逻辑
            if lottery_type == 'pl5':
                return self._parse_pl5_data(soup)
            
            # 七星彩使用特殊的解析逻辑
            if lottery_type == 'qxc':
                return self._parse_qxc_data(soup)
            
            # 大乐透使用特殊的解析逻辑
            if lottery_type == 'dlt':
                return self._parse_dlt_data(soup)
            
            # 福彩3D使用特殊的解析逻辑
            if lottery_type == 'fc3d':
                return self._parse_fc3d_data(soup)
            
            # 快乐8使用特殊的解析逻辑
            if lottery_type == 'kl8':
                return self._parse_kl8_data(soup)
            
            # 其他彩票类型的通用解析逻辑
            # 查找数据表格
            table = soup.find('table', {'class': 'chart'}) or soup.find('table')
            if not table:
                raise ValueError("未找到数据表格")
            
            rows = table.find_all('tr')[1:]  # 跳过表头
            if not rows:
                raise ValueError("表格中没有数据行")
            
            for row in rows:
                try:
                    cells = row.find_all('td')
                    if len(cells) < 3:
                        continue
                    
                    # 提取基本信息
                    draw_number = cells[0].get_text(strip=True)
                    draw_date = cells[1].get_text(strip=True)
                    result_numbers = cells[2].get_text(strip=True)
                    
                    # 构建数据字典
                    lottery_data = {
                        'lottery_type': lottery_type,
                        'draw_number': draw_number,
                        'draw_date': self._parse_date(draw_date),
                        'result_numbers': result_numbers,
                        'source': '500.com'
                    }
                    
                    # 提取奖金信息（如果存在）
                    if len(cells) > 3:
                        lottery_data.update(self._extract_prize_info(cells[3:], lottery_type))
                    
                    # 验证数据
                    self._validate_lottery_data(lottery_data, lottery_type)
                    results.append(lottery_data)
                    
                except Exception as e:
                    self.error_stats['parse_errors'] += 1
                    self.error_stats['total_errors'] += 1
                    logger.warning(f"解析单行数据失败 ({lottery_type}): {str(e)}")
                    continue
            
            if not results:
                raise ValueError("没有解析到有效数据")
            
            logger.info(f"成功解析 {lottery_type} 数据 {len(results)} 条")
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"解析 {lottery_type} 数据失败: {str(e)}")
            raise
    
    def _parse_ssq_data(self, soup):
        """专门解析双色球数据"""
        try:
            results = []
            
            # 查找id为tablelist的表格
            table = soup.find('table', {'id': 'tablelist'})
            if not table:
                raise ValueError("未找到双色球数据表格")
            
            rows = table.find_all('tr')
            if len(rows) < 3:
                raise ValueError("双色球表格数据不足")
            
            # 跳过表头（前2行），处理数据行
            data_rows = rows[2:]
            
            for i, row in enumerate(data_rows):
                try:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) < 8:  # 确保有足够的列
                        continue
                    
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（期号应该是5位数字）
                    if not cell_texts[0].isdigit() or len(cell_texts[0]) != 5:
                        continue
                    
                    # 解析期号
                    draw_number = cell_texts[0]
                    
                    # 解析开奖号码
                    # 根据HTML结构分析，数据格式为：
                    # [期号, 红球1, 红球2, 红球3, 红球4, 红球5, 红球6, 蓝球, 快乐星期天, 奖池奖金, 一等奖注数, 一等奖奖金, 二等奖注数, 二等奖奖金, 总投注额, 开奖日期]
                    
                    red_balls = []
                    blue_ball = ""
                    
                    # 红球（第2-7列）
                    for j in range(1, 7):
                        if j < len(cell_texts) and cell_texts[j].isdigit():
                            red_balls.append(cell_texts[j].zfill(2))
                    
                    # 蓝球（第8列）
                    if len(cell_texts) > 7 and cell_texts[7].isdigit():
                        blue_ball = cell_texts[7].zfill(2)
                    
                    # 验证号码格式
                    if len(red_balls) == 6 and blue_ball:
                        result_numbers = " ".join(red_balls) + " + " + blue_ball
                    else:
                        logger.warning(f"双色球行{i+1}: 号码解析失败 - 红球:{len(red_balls)}, 蓝球:{blue_ball}")
                        continue
                    
                    # 解析日期（最后一列）
                    draw_date_str = cell_texts[-1] if cell_texts else ""
                    try:
                        draw_date = self._parse_date(draw_date_str)
                    except:
                        draw_date = datetime.now().date()
                    
                    # 解析奖金信息
                    first_prize_amount = None
                    first_prize_count = None
                    
                    # 一等奖注数（第11列）
                    if len(cell_texts) > 10 and cell_texts[10].isdigit():
                        first_prize_count = int(cell_texts[10])
                    
                    # 一等奖奖金（第12列）
                    if len(cell_texts) > 11:
                        try:
                            amount_str = cell_texts[11].replace(',', '')
                            if amount_str.isdigit():
                                first_prize_amount = Decimal(amount_str)
                        except:
                            pass
                    
                    # 构建数据字典
                    lottery_data = {
                        'lottery_type': 'ssq',
                        'draw_number': draw_number,
                        'draw_date': draw_date,
                        'result_numbers': result_numbers,
                        'source': '500.com',
                        'first_prize_amount': first_prize_amount,
                        'first_prize_count': first_prize_count
                    }
                    
                    # 验证数据
                    self._validate_lottery_data(lottery_data, 'ssq')
                    results.append(lottery_data)
                    
                    logger.debug(f"双色球解析成功: {draw_number} - {result_numbers}")
                    
                except Exception as e:
                    self.error_stats['parse_errors'] += 1
                    self.error_stats['total_errors'] += 1
                    logger.warning(f"双色球解析行{i+1}失败: {str(e)}")
                    continue
            
            if not results:
                raise ValueError("没有解析到有效的双色球数据")
            
            logger.info(f"成功解析双色球数据 {len(results)} 条")
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"双色球数据解析失败: {str(e)}")
            raise
    
    def _parse_date(self, date_str):
        """解析日期字符串"""
        try:
            # 尝试多种日期格式
            date_formats = ['%Y-%m-%d', '%Y/%m/%d', '%m-%d', '%m/%d']
            
            for fmt in date_formats:
                try:
                    if fmt in ['%m-%d', '%m/%d']:
                        # 补充年份
                        current_year = datetime.now().year
                        date_str = f"{current_year}-{date_str}" if '-' in date_str else f"{current_year}/{date_str}"
                        fmt = '%Y-%m-%d' if '-' in date_str else '%Y/%m/%d'
                    
                    return datetime.strptime(date_str, fmt).date()
                except ValueError:
                    continue
            
            raise ValueError(f"无法解析日期格式: {date_str}")
            
        except Exception as e:
            logger.warning(f"日期解析失败: {date_str}, 错误: {str(e)}")
            return datetime.now().date()
    
    def _extract_prize_info(self, cells, lottery_type):
        """提取奖金信息"""
        prize_info = {}
        
        try:
            # 根据不同彩票类型提取奖金信息
            if lottery_type in ['ssq', 'dlt']:
                # 双色球和大乐透通常有多个奖级
                if len(cells) >= 2:
                    prize_info['first_prize_amount'] = self._parse_amount(cells[0].get_text(strip=True))
                    prize_info['first_prize_count'] = self._parse_count(cells[1].get_text(strip=True))
                
                if len(cells) >= 4:
                    prize_info['second_prize_amount'] = self._parse_amount(cells[2].get_text(strip=True))
                    prize_info['second_prize_count'] = self._parse_count(cells[3].get_text(strip=True))
            
            elif lottery_type in ['fc3d', 'pl3', 'pl5']:
                # 3D类彩票
                if len(cells) >= 1:
                    prize_info['first_prize_amount'] = self._parse_amount(cells[0].get_text(strip=True))
            
            # 提取销售额信息
            if len(cells) >= 6:
                prize_info['total_sales'] = self._parse_amount(cells[-2].get_text(strip=True))
                prize_info['prize_pool'] = self._parse_amount(cells[-1].get_text(strip=True))
                
        except Exception as e:
            logger.warning(f"提取奖金信息失败 ({lottery_type}): {str(e)}")
        
        return prize_info
    
    def _parse_amount(self, amount_str):
        """解析金额字符串"""
        try:
            if not amount_str or amount_str in ['-', '—', '']:
                return None
            
            # 移除非数字字符（保留小数点）
            amount_str = re.sub(r'[^\d.]', '', amount_str)
            if not amount_str:
                return None
            
            return Decimal(amount_str)
        except:
            return None
    
    def _parse_count(self, count_str):
        """解析注数字符串"""
        try:
            if not count_str or count_str in ['-', '—', '']:
                return None
            
            # 移除非数字字符
            count_str = re.sub(r'[^\d]', '', count_str)
            if not count_str:
                return None
            
            return int(count_str)
        except:
            return None
    
    def _save_lottery_data(self, lottery_data_list):
        """保存彩票数据到数据库，带错误处理和数据清理"""
        saved_count = 0
        error_count = 0
        
        for data in lottery_data_list:
            try:
                # 检查是否已存在
                existing = LotteryResult.objects.filter(
                    lottery_type=data['lottery_type'],
                    draw_number=data['draw_number']
                ).first()
                
                if existing:
                    # 更新现有记录
                    for key, value in data.items():
                        if key not in ['lottery_type', 'draw_number'] and value is not None:
                            setattr(existing, key, value)
                    existing.status = 'verified'
                    existing.save()
                    logger.debug(f"更新彩票数据: {data['lottery_type']} - {data['draw_number']}")
                else:
                    # 创建新记录
                    data['status'] = 'verified'
                    LotteryResult.objects.create(**data)
                    logger.debug(f"创建彩票数据: {data['lottery_type']} - {data['draw_number']}")
                
                saved_count += 1
                
            except Exception as e:
                error_count += 1
                self.error_stats['data_errors'] += 1
                self.error_stats['total_errors'] += 1
                logger.error(f"保存彩票数据失败: {data.get('lottery_type', 'unknown')} - {data.get('draw_number', 'unknown')}, 错误: {str(e)}")
        
        # 保存完成后，清理旧数据，只保留最新30条
        if saved_count > 0:
            self._cleanup_old_lottery_data(lottery_data_list[0]['lottery_type'] if lottery_data_list else None)
        
        return saved_count, error_count
    
    def _cleanup_old_lottery_data(self, lottery_type, keep_count=30):
        """清理旧数据，只保留最新的指定数量"""
        try:
            if not lottery_type:
                return
            
            # 获取该彩票类型的所有记录，按开奖日期降序排列
            all_records = LotteryResult.objects.filter(
                lottery_type=lottery_type
            ).order_by('-draw_date', '-draw_number')
            
            total_count = all_records.count()
            
            if total_count <= keep_count:
                logger.debug(f"{lottery_type} 数据量({total_count})不超过保留数量({keep_count})，无需清理")
                return {
                    'success': True,
                    'message': f'{lottery_type} 数据量({total_count})不超过保留数量({keep_count})，无需清理',
                    'data': {
                        'total_count': total_count,
                        'keep_count': keep_count,
                        'deleted_count': 0
                    }
                }
            
            # 获取需要保留的记录ID
            keep_records = all_records[:keep_count]
            keep_ids = [record.id for record in keep_records]
            
            # 删除超出保留数量的记录
            records_to_delete = all_records.exclude(id__in=keep_ids)
            deleted_count = records_to_delete.count()
            
            if deleted_count > 0:
                records_to_delete.delete()
                logger.info(f"清理 {lottery_type} 旧数据: 删除 {deleted_count} 条，保留 {keep_count} 条")
            else:
                logger.debug(f"{lottery_type} 无需清理旧数据")
                
        except Exception as e:
            logger.error(f"清理 {lottery_type} 旧数据失败: {str(e)}")
    
    def cleanup_ssq_data_for_trend_chart(self, keep_count=30):
        """专门清理双色球数据，保留最新数据用于走势图显示"""
        try:
            logger.info(f"开始清理双色球数据，保留最新 {keep_count} 条")
            
            # 获取所有双色球记录，按开奖日期和期号降序排列
            all_ssq_records = LotteryResult.objects.filter(
                lottery_type='ssq'
            ).order_by('-draw_date', '-draw_number')
            
            total_count = all_ssq_records.count()
            logger.info(f"当前双色球数据总量: {total_count} 条")
            
            if total_count <= keep_count:
                logger.info(f"双色球数据量({total_count})不超过保留数量({keep_count})，无需清理")
                return {
                    'success': True,
                    'message': f'双色球数据量({total_count})不超过保留数量({keep_count})，无需清理',
                    'total_count': total_count,
                    'deleted_count': 0,
                    'kept_count': total_count
                }
            
            # 获取需要保留的记录ID
            keep_records = all_ssq_records[:keep_count]
            keep_ids = [record.id for record in keep_records]
            
            # 删除超出保留数量的记录
            records_to_delete = all_ssq_records.exclude(id__in=keep_ids)
            deleted_count = records_to_delete.count()
            
            if deleted_count > 0:
                # 记录要删除的期号，用于日志
                deleted_periods = [record.draw_number for record in records_to_delete[:10]]  # 只记录前10个
                records_to_delete.delete()
                
                logger.info(f"清理双色球旧数据完成: 删除 {deleted_count} 条，保留 {keep_count} 条")
                logger.info(f"删除的期号示例: {deleted_periods}")
                
                return {
                    'success': True,
                    'message': f'清理双色球旧数据完成: 删除 {deleted_count} 条，保留 {keep_count} 条',
                    'total_count': total_count,
                    'deleted_count': deleted_count,
                    'kept_count': keep_count,
                    'deleted_periods': deleted_periods
                }
            else:
                logger.info(f"双色球无需清理旧数据")
                return {
                    'success': True,
                    'message': '双色球无需清理旧数据',
                    'total_count': total_count,
                    'deleted_count': 0,
                    'kept_count': total_count
                }
                
        except Exception as e:
            logger.error(f"清理双色球旧数据失败: {str(e)}")
            return {
                'success': False,
                'message': f'清理双色球旧数据失败: {str(e)}',
                'error': str(e)
            }
    
    def cleanup_qlc_data_for_trend_chart(self, keep_count=30):
        """清理七乐彩旧数据，只保留最新30条用于走势图显示"""
        try:
            logger.info(f"开始清理七乐彩旧数据，保留最新{keep_count}条")
            
            # 获取所有七乐彩记录，按日期和期号降序排列
            all_qlc_records = LotteryResult.objects.filter(
                lottery_type='qlc'
            ).order_by('-draw_date', '-draw_number')
            
            total_count = all_qlc_records.count()
            logger.info(f"当前七乐彩数据总数: {total_count}")
            
            if total_count <= keep_count:
                logger.info(f"七乐彩数据数量({total_count})不超过保留数量({keep_count})，无需清理")
                return {
                    'success': True,
                    'message': f'七乐彩数据数量({total_count})不超过保留数量({keep_count})，无需清理',
                    'total_count': total_count,
                    'deleted_count': 0,
                    'kept_count': total_count
                }
            
            # 获取需要保留的记录
            keep_records = all_qlc_records[:keep_count]
            keep_ids = [record.id for record in keep_records]
            
            # 删除不需要的记录
            records_to_delete = all_qlc_records.exclude(id__in=keep_ids)
            deleted_count = records_to_delete.count()
            
            if deleted_count > 0:
                # 记录被删除的期号
                deleted_periods = list(records_to_delete.values_list('draw_number', flat=True))
                records_to_delete.delete()
                logger.info(f"成功删除七乐彩旧数据 {deleted_count} 条，保留最新 {keep_count} 条")
                logger.info(f"被删除的期号: {deleted_periods[:10]}{'...' if len(deleted_periods) > 10 else ''}")
            else:
                logger.info("没有需要删除的七乐彩旧数据")
                deleted_periods = []
            
            return {
                'success': True,
                'message': f'七乐彩数据清理完成: 删除 {deleted_count} 条，保留 {keep_count} 条',
                'total_count': total_count,
                'deleted_count': deleted_count,
                'kept_count': keep_count,
                'deleted_periods': deleted_periods
            }
            
        except Exception as e:
            logger.error(f"清理七乐彩旧数据失败: {str(e)}")
            return {
                'success': False,
                'message': f'清理七乐彩旧数据失败: {str(e)}',
                'error': str(e)
            }
    
    def cleanup_kl8_data_for_trend_chart(self, keep_count=30):
        """清理快乐8旧数据，只保留最新30条用于走势图显示"""
        try:
            logger.info(f"开始清理快乐8旧数据，保留最新{keep_count}条")
            
            # 获取所有快乐8记录，按日期和期号降序排列
            all_kl8_records = LotteryResult.objects.filter(
                lottery_type='kl8'
            ).order_by('-draw_date', '-draw_number')
            
            total_count = all_kl8_records.count()
            logger.info(f"当前快乐8数据总数: {total_count}")
            
            if total_count <= keep_count:
                logger.info(f"快乐8数据数量({total_count})不超过保留数量({keep_count})，无需清理")
                return {
                    'success': True,
                    'message': f'快乐8数据数量({total_count})不超过保留数量({keep_count})，无需清理',
                    'total_count': total_count,
                    'deleted_count': 0,
                    'kept_count': total_count
                }
            
            # 获取需要保留的记录
            keep_records = all_kl8_records[:keep_count]
            keep_ids = [record.id for record in keep_records]
            
            # 删除不需要的记录
            records_to_delete = all_kl8_records.exclude(id__in=keep_ids)
            deleted_count = records_to_delete.count()
            
            if deleted_count > 0:
                # 记录被删除的期号
                deleted_periods = list(records_to_delete.values_list('draw_number', flat=True))
                records_to_delete.delete()
                logger.info(f"成功删除快乐8旧数据 {deleted_count} 条，保留最新 {keep_count} 条")
                logger.info(f"被删除的期号: {deleted_periods[:10]}{'...' if len(deleted_periods) > 10 else ''}")
            else:
                logger.info("没有需要删除的快乐8旧数据")
                deleted_periods = []
            
            return {
                'success': True,
                'message': f'快乐8数据清理完成: 删除 {deleted_count} 条，保留 {keep_count} 条',
                'total_count': total_count,
                'deleted_count': deleted_count,
                'kept_count': keep_count,
                'deleted_periods': deleted_periods
            }
            
        except Exception as e:
            logger.error(f"清理快乐8旧数据失败: {str(e)}")
            return {
                'success': False,
                'message': f'清理快乐8旧数据失败: {str(e)}',
                'error': str(e)
            }
    
    def _parse_qlc_data(self, soup):
        """专门解析七乐彩数据"""
        try:
            results = []
            
            # 查找id为tablelist的表格
            table = soup.find('table', {'id': 'tablelist'})
            if not table:
                raise ValueError("未找到七乐彩数据表格")
            
            rows = table.find_all('tr')
            if len(rows) < 3:
                raise ValueError("七乐彩表格数据不足")
            
            # 跳过表头（前2行），处理数据行
            data_rows = rows[2:]
            
            for i, row in enumerate(data_rows):
                try:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) < 6:  # 确保有足够的列
                        continue
                    
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（期号应该是5位数字）
                    if not cell_texts[0].isdigit() or len(cell_texts[0]) != 5:
                        continue
                    
                    # 解析期号
                    draw_number = cell_texts[0]
                    
                    # 解析开奖号码
                    # 根据HTML结构分析，数据格式为：
                    # [期号, 开奖号码, 和值, 销量, 奖池, 开奖日期]
                    # 开奖号码格式: "04 13 14 19 22 25 2818" (7个号码)
                    
                    result_numbers_str = cell_texts[1] if len(cell_texts) > 1 else ""
                    
                    # 解析开奖号码 - 七乐彩有7个基本号码 + 1个特色号码
                    numbers = []
                    if result_numbers_str:
                        # 使用正则表达式按2位数字分割，处理连在一起的号码
                        import re
                        number_parts = re.findall(r'\d{2}', result_numbers_str)
                        
                        # 七乐彩应该有8个号码（7个基本号码 + 1个特色号码）
                        if len(number_parts) >= 8:
                            # 取前8个号码
                            numbers = number_parts[:8]
                        elif len(number_parts) == 7:
                            # 如果只有7个，可能是格式问题，尝试其他方法
                            # 按空格分割，然后处理最后一个连在一起的号码
                            space_parts = result_numbers_str.split()
                            if len(space_parts) == 7:
                                # 处理最后一个连在一起的号码
                                last_part = space_parts[-1]
                                if len(last_part) == 4:  # 如 "2904"
                                    # 分割成两个2位数字
                                    first_num = last_part[:2]
                                    second_num = last_part[2:]
                                    numbers = space_parts[:-1] + [first_num, second_num]
                                else:
                                    numbers = space_parts
                            else:
                                numbers = number_parts
                        else:
                            numbers = number_parts
                    
                    # 验证号码格式 - 七乐彩应该有8个号码
                    if len(numbers) == 8:
                        result_numbers = " ".join(numbers)
                    else:
                        logger.warning(f"七乐彩行{i+1}: 号码解析失败 - 找到{len(numbers)}个号码，期望8个")
                        continue
                    
                    # 解析日期（最后一列）
                    draw_date_str = cell_texts[-1] if cell_texts else ""
                    try:
                        draw_date = self._parse_date(draw_date_str)
                    except:
                        draw_date = datetime.now().date()
                    
                    # 解析和值（第3列）
                    sum_value = None
                    if len(cell_texts) > 2:
                        try:
                            sum_value = int(cell_texts[2])
                        except:
                            pass
                    
                    # 解析销量（第4列）
                    sales_amount = None
                    if len(cell_texts) > 3:
                        try:
                            sales_str = cell_texts[3].replace(',', '')
                            if sales_str.isdigit():
                                sales_amount = Decimal(sales_str)
                        except:
                            pass
                    
                    # 解析奖池（第5列）
                    pool_amount = None
                    if len(cell_texts) > 4:
                        try:
                            pool_str = cell_texts[4].replace(',', '')
                            if pool_str.isdigit():
                                pool_amount = Decimal(pool_str)
                        except:
                            pass
                    
                    # 构建数据字典
                    lottery_data = {
                        'lottery_type': 'qlc',
                        'draw_number': draw_number,
                        'draw_date': draw_date,
                        'result_numbers': result_numbers,
                        'source': '500.com',
                        'sum_value': sum_value,
                        'sales_amount': sales_amount,
                        'pool_amount': pool_amount
                    }
                    
                    # 验证数据
                    self._validate_lottery_data(lottery_data, 'qlc')
                    results.append(lottery_data)
                    
                    logger.debug(f"七乐彩解析成功: {draw_number} - {result_numbers}")
                    
                except Exception as e:
                    self.error_stats['parse_errors'] += 1
                    self.error_stats['total_errors'] += 1
                    logger.warning(f"七乐彩解析行{i+1}失败: {str(e)}")
                    continue
            
            if not results:
                raise ValueError("没有解析到有效的七乐彩数据")
            
            logger.info(f"成功解析七乐彩数据 {len(results)} 条")
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"七乐彩数据解析失败: {str(e)}")
            raise
    
    def _parse_pl3_data(self, soup):
        """专门解析排列三数据 - 从走势图页面解析"""
        try:
            results = []
            
            # 查找包含开奖数据的表格
            tables = soup.find_all('table')
            target_table = None
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 10:  # 找到有足够数据的表格
                    table_text = table.get_text()
                    if '排列3' in table_text and '开奖号码' in table_text:
                        target_table = table
                        break
            
            if not target_table:
                raise ValueError("未找到排列三开奖数据表格")
            
            rows = target_table.find_all('tr')
            if len(rows) < 5:
                raise ValueError("排列三表格数据不足")
            
            # 解析开奖信息
            for row in rows[5:]:  # 跳过表头，从第6行开始
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 6:
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（第一列是日期格式）
                    if len(cell_texts) > 0 and '-' in cell_texts[0] and len(cell_texts[0]) >= 8:
                        try:
                            # 解析日期
                            draw_date_str = cell_texts[0]
                            from datetime import datetime
                            draw_date = datetime.strptime(draw_date_str, '%Y-%m-%d').date()
                            
                            # 解析期号
                            period_info = cell_texts[1]
                            
                            # 解析开奖号码（百位、十位、个位）
                            if len(cell_texts) >= 5:
                                hundred = cell_texts[2]  # 百位
                                ten = cell_texts[3]      # 十位
                                unit = cell_texts[4]     # 个位
                                
                                # 验证号码格式
                                if hundred.isdigit() and ten.isdigit() and unit.isdigit():
                                    if len(hundred) == 1 and len(ten) == 1 and len(unit) == 1:
                                        result_numbers = f"{hundred} {ten} {unit}"
                                        
                                        # 计算和值
                                        sum_value = int(hundred) + int(ten) + int(unit)
                                        
                                        # 构建数据字典
                                        lottery_data = {
                                            'lottery_type': 'pl3',
                                            'draw_number': period_info,
                                            'draw_date': draw_date,
                                            'result_numbers': result_numbers,
                                            'source': '500.com',
                                            'sum_value': sum_value,
                                            'sales_amount': None,  # 走势图页面没有销量信息
                                            'pool_amount': None    # 走势图页面没有奖池信息
                                        }
                                        
                                        # 验证数据
                                        self._validate_lottery_data(lottery_data, 'pl3')
                                        results.append(lottery_data)
                                        
                                        logger.info(f"成功解析排列三数据: {period_info} - {result_numbers}")
                                        
                        except Exception as e:
                            logger.warning(f"解析排列三数据行失败: {str(e)}")
                            continue
            
            if not results:
                raise ValueError("未找到有效的排列三开奖数据")
            
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"排列三数据解析失败: {str(e)}")
            raise

    def _parse_pl5_data(self, soup):
        """专门解析排列五数据 - 从奇偶走势页面解析"""
        try:
            results = []
            from datetime import datetime
            
            # 查找包含开奖数据的表格
            tables = soup.find_all('table')
            target_table = None
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 10:  # 找到有足够数据的表格
                    table_text = table.get_text()
                    if '排列5' in table_text and '期号' in table_text:
                        target_table = table
                        break
            
            if not target_table:
                raise ValueError("未找到排列五开奖数据表格")
            
            rows = target_table.find_all('tr')
            if len(rows) < 5:
                raise ValueError("排列五表格数据不足")
            
            # 解析开奖信息 - 从第6行开始（跳过表头）
            for row in rows[5:]:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 8:
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（第一列是日期格式）
                    if len(cell_texts) > 0 and '-' in cell_texts[0] and len(cell_texts[0]) >= 8:
                        try:
                            # 解析日期
                            draw_date_str = cell_texts[0]
                            draw_date = datetime.strptime(draw_date_str, '%Y-%m-%d').date()
                            
                            # 解析期号
                            period_info = cell_texts[1]
                            
                            # 解析开奖号码（第3-7列是开奖号码）
                            if len(cell_texts) >= 7:
                                digits = cell_texts[2:7]  # 取第3-7列作为开奖号码
                                
                                # 验证号码格式
                                if all(num.isdigit() and len(num) == 1 for num in digits):
                                    result_numbers = " ".join(digits)
                                    
                                    # 计算和值
                                    sum_value = sum(int(d) for d in digits)
                                    
                                    # 构建数据字典
                                    lottery_data = {
                                        'lottery_type': 'pl5',
                                        'draw_number': period_info,
                                        'draw_date': draw_date,
                                        'result_numbers': result_numbers,
                                        'source': '500.com',
                                        'sum_value': sum_value,
                                        'sales_amount': None,  # 走势图页面没有销量信息
                                        'pool_amount': None    # 走势图页面没有奖池信息
                                    }
                                    
                                    # 验证数据
                                    self._validate_lottery_data(lottery_data, 'pl5')
                                    results.append(lottery_data)
                                    
                                    logger.info(f"成功解析排列五数据: {period_info} - {result_numbers}")
                                    
                        except Exception as e:
                            logger.warning(f"解析排列五数据行失败: {str(e)}")
                            continue
            
            if not results:
                raise ValueError("未找到有效的排列五开奖数据")
            
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"排列五数据解析失败: {str(e)}")
            raise

    def _parse_qxc_data(self, soup):
        """专门解析七星彩数据 - 从基本走势页面解析"""
        try:
            results = []
            from datetime import datetime
            
            # 查找包含开奖数据的表格
            tables = soup.find_all('table')
            target_table = None
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 10:  # 找到有足够数据的表格
                    table_text = table.get_text()
                    if '七星彩' in table_text and '期号' in table_text:
                        target_table = table
                        break
            
            if not target_table:
                raise ValueError("未找到七星彩开奖数据表格")
            
            rows = target_table.find_all('tr')
            if len(rows) < 5:
                raise ValueError("七星彩表格数据不足")
            
            # 解析开奖信息 - 从第6行开始（跳过表头）
            for row in rows[5:]:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 8:
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（第一列是期号格式）
                    if len(cell_texts) > 0 and cell_texts[0].isdigit() and len(cell_texts[0]) == 5:
                        try:
                            # 解析期号
                            period_info = cell_texts[0]
                            
                            # 解析开奖号码（第2-8列是开奖号码）
                            if len(cell_texts) >= 8:
                                digits = cell_texts[1:8]  # 取第2-8列作为开奖号码
                                
                                # 验证号码格式（七星彩可能包含两位数0-14）
                                if all(num.isdigit() and 1 <= len(num) <= 2 for num in digits):
                                    result_numbers = " ".join(digits)
                                    
                                    # 计算和值
                                    sum_value = sum(int(d) for d in digits)
                                    
                                    # 构建数据字典
                                    lottery_data = {
                                        'lottery_type': 'qxc',
                                        'draw_number': period_info,
                                        'draw_date': datetime.now().date(),  # 走势图页面没有日期信息
                                        'result_numbers': result_numbers,
                                        'source': '500.com',
                                        'sum_value': sum_value,
                                        'sales_amount': None,  # 走势图页面没有销量信息
                                        'pool_amount': None    # 走势图页面没有奖池信息
                                    }
                                    
                                    # 验证数据
                                    self._validate_lottery_data(lottery_data, 'qxc')
                                    results.append(lottery_data)
                                    
                                    logger.info(f"成功解析七星彩数据: {period_info} - {result_numbers}")
                                    
                        except Exception as e:
                            logger.warning(f"解析七星彩数据行失败: {str(e)}")
                            continue
            
            if not results:
                raise ValueError("未找到有效的七星彩开奖数据")
            
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"七星彩数据解析失败: {str(e)}")
            raise

    def _parse_dlt_data(self, soup):
        """专门解析大乐透数据 - 从历史数据页面解析"""
        try:
            results = []
            
            # 查找包含开奖数据的表格
            tables = soup.find_all('table')
            target_table = None
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 10:  # 找到有足够数据的表格
                    table_text = table.get_text()
                    if '大乐透' in table_text and '前区号码' in table_text:
                        target_table = table
                        break
            
            if not target_table:
                raise ValueError("未找到大乐透开奖数据表格")
            
            rows = target_table.find_all('tr')
            if len(rows) < 5:
                raise ValueError("大乐透表格数据不足")
            
            # 解析开奖信息
            for row in rows[4:]:  # 跳过表头，从第5行开始
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 8:
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（第一列是期号格式）
                    if len(cell_texts) > 0 and cell_texts[0].isdigit() and len(cell_texts[0]) >= 5:
                        try:
                            # 解析期号
                            period_info = cell_texts[0]
                            
                            # 解析前区号码（5个）
                            front_numbers = []
                            for i in range(1, 6):  # 第2-6列是前区号码
                                if i < len(cell_texts) and cell_texts[i].isdigit():
                                    front_numbers.append(cell_texts[i])
                            
                            # 解析后区号码（2个）
                            back_numbers = []
                            for i in range(6, 8):  # 第7-8列是后区号码
                                if i < len(cell_texts) and cell_texts[i].isdigit():
                                    back_numbers.append(cell_texts[i])
                            
                            # 验证号码格式
                            if len(front_numbers) == 5 and len(back_numbers) == 2:
                                # 验证前区号码范围（01-35）
                                for num in front_numbers:
                                    num_int = int(num)
                                    if not (1 <= num_int <= 35):
                                        raise ValueError(f"大乐透前区号码范围错误: {num} 不在01-35范围内")
                                
                                # 验证后区号码范围（01-12）
                                for num in back_numbers:
                                    num_int = int(num)
                                    if not (1 <= num_int <= 12):
                                        raise ValueError(f"大乐透后区号码范围错误: {num} 不在01-12范围内")
                                
                                # 验证前区号码唯一性
                                if len(set(front_numbers)) != len(front_numbers):
                                    raise ValueError("大乐透前区号码重复")
                                
                                # 验证后区号码唯一性
                                if len(set(back_numbers)) != len(back_numbers):
                                    raise ValueError("大乐透后区号码重复")
                                
                                # 构建开奖号码字符串
                                result_numbers = " ".join(front_numbers) + " + " + " ".join(back_numbers)
                                
                                # 计算和值（前区号码和）
                                sum_value = sum(int(num) for num in front_numbers)
                                
                                # 解析开奖日期（最后一列）
                                draw_date = None
                                if len(cell_texts) >= 8:
                                    date_str = cell_texts[-1]  # 最后一列是日期
                                    if '-' in date_str and len(date_str) >= 8:
                                        try:
                                            from datetime import datetime
                                            draw_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                                        except:
                                            draw_date = datetime.now().date()
                                
                                # 解析奖池金额（第8列）
                                pool_amount = None
                                if len(cell_texts) >= 9:
                                    pool_str = cell_texts[8]
                                    if pool_str.isdigit():
                                        pool_amount = int(pool_str)
                                
                                # 解析销售额（倒数第2列）
                                sales_amount = None
                                if len(cell_texts) >= 9:
                                    sales_str = cell_texts[-2]
                                    if sales_str.isdigit():
                                        sales_amount = int(sales_str)
                                
                                # 构建数据字典
                                lottery_data = {
                                    'lottery_type': 'dlt',
                                    'draw_number': period_info,
                                    'draw_date': draw_date or datetime.now().date(),
                                    'result_numbers': result_numbers,
                                    'source': '500.com',
                                    'sum_value': sum_value,
                                    'sales_amount': sales_amount,
                                    'pool_amount': pool_amount
                                }
                                
                                # 验证数据
                                self._validate_lottery_data(lottery_data, 'dlt')
                                results.append(lottery_data)
                                
                                logger.info(f"成功解析大乐透数据: {period_info} - {result_numbers}")
                                
                        except Exception as e:
                            logger.warning(f"解析大乐透数据行失败: {str(e)}")
                            continue
            
            if not results:
                raise ValueError("未找到有效的大乐透开奖数据")
            
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"大乐透数据解析失败: {str(e)}")
            raise

    def _parse_fc3d_data(self, soup):
        """专门解析福彩3D数据 - 从走势图页面解析"""
        try:
            results = []
            
            # 查找包含开奖数据的表格
            tables = soup.find_all('table')
            target_table = None
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 10:  # 找到有足够数据的表格
                    table_text = table.get_text()
                    if '福彩3D' in table_text and '开奖号码' in table_text:
                        target_table = table
                        break
            
            if not target_table:
                raise ValueError("未找到福彩3D开奖数据表格")
            
            rows = target_table.find_all('tr')
            if len(rows) < 5:
                raise ValueError("福彩3D表格数据不足")
            
            # 解析开奖信息
            for row in rows[5:]:  # 跳过表头，从第6行开始
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 6:
                    cell_texts = [cell.get_text(strip=True) for cell in cells]
                    
                    # 检查是否是数据行（第一列是日期格式）
                    if len(cell_texts) > 0 and '-' in cell_texts[0] and len(cell_texts[0]) >= 8:
                        try:
                            # 解析日期
                            draw_date_str = cell_texts[0]
                            from datetime import datetime
                            draw_date = datetime.strptime(draw_date_str, '%Y-%m-%d').date()
                            
                            # 解析期号
                            period_info = cell_texts[1]
                            
                            # 解析开奖号码（百位、十位、个位）
                            if len(cell_texts) >= 5:
                                hundred = cell_texts[2]  # 百位
                                ten = cell_texts[3]      # 十位
                                unit = cell_texts[4]     # 个位
                                
                                # 验证号码格式
                                if hundred.isdigit() and ten.isdigit() and unit.isdigit():
                                    if len(hundred) == 1 and len(ten) == 1 and len(unit) == 1:
                                        result_numbers = f"{hundred} {ten} {unit}"
                                        
                                        # 计算和值
                                        sum_value = int(hundred) + int(ten) + int(unit)
                                        
                                        # 构建数据字典
                                        lottery_data = {
                                            'lottery_type': 'fc3d',
                                            'draw_number': period_info,
                                            'draw_date': draw_date,
                                            'result_numbers': result_numbers,
                                            'source': '500.com',
                                            'sum_value': sum_value,
                                            'sales_amount': None,  # 走势图页面没有销量信息
                                            'pool_amount': None    # 走势图页面没有奖池信息
                                        }
                                        
                                        # 验证数据
                                        self._validate_lottery_data(lottery_data, 'fc3d')
                                        results.append(lottery_data)
                                        
                                        logger.info(f"成功解析福彩3D数据: {period_info} - {result_numbers}")
                                        
                        except Exception as e:
                            logger.warning(f"解析福彩3D数据行失败: {str(e)}")
                            continue
            
            if not results:
                raise ValueError("未找到有效的福彩3D开奖数据")
            
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"福彩3D数据解析失败: {str(e)}")
            raise

    def _parse_kl8_data(self, soup):
        """专门解析快乐8数据 - 从开奖页面解析"""
        try:
            results = []
            
            # 查找包含开奖数据的表格
            tables = soup.find_all('table')
            target_table = None
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 1:
                    # 检查是否包含快乐8开奖信息
                    table_text = table.get_text()
                    if '快乐8' in table_text and '开奖号码' in table_text:
                        target_table = table
                        break
            
            if not target_table:
                raise ValueError("未找到快乐8开奖数据表格")
            
            rows = target_table.find_all('tr')
            if len(rows) < 2:
                raise ValueError("快乐8表格数据不足")
            
            # 解析开奖信息
            period_info = None
            draw_date = None
            result_numbers_str = None
            
            for row in rows:
                cells = row.find_all(['td', 'th'])
                cell_texts = [cell.get_text(strip=True) for cell in cells]
                
                # 查找期号信息
                for text in cell_texts:
                    if '快乐8' in text and '期' in text:
                        # 提取期号，格式如：快乐8 第2025254期
                        import re
                        period_match = re.search(r'第(\d+)期', text)
                        if period_match:
                            period_info = period_match.group(1)
                        
                        # 提取开奖日期
                        date_match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', text)
                        if date_match:
                            year, month, day = date_match.groups()
                            try:
                                from datetime import datetime
                                draw_date = datetime.strptime(f'{year}-{month.zfill(2)}-{day.zfill(2)}', '%Y-%m-%d').date()
                            except:
                                draw_date = datetime.now().date()
                        break
                
                # 查找开奖号码
                for text in cell_texts:
                    if '开奖号码' in text:
                        # 查找包含号码的单元格
                        for cell in cells:
                            cell_text = cell.get_text(strip=True)
                            # 检查是否是纯数字字符串（开奖号码）
                            if cell_text.isdigit() and len(cell_text) >= 20:
                                result_numbers_str = cell_text
                                break
                        break
            
            if not period_info or not result_numbers_str:
                raise ValueError("未找到完整的快乐8开奖信息")
            
            # 解析开奖号码
            # 开奖号码格式：1618202932363741525354555657656970747576
            # 需要每两个数字组成一个号码
            import re
            number_parts = re.findall(r'\d{2}', result_numbers_str)
            
            if len(number_parts) != 20:
                raise ValueError(f"快乐8开奖号码数量错误: 期望20个，实际{len(number_parts)}个")
            
            # 验证号码范围
            valid_numbers = []
            for num_str in number_parts:
                num_int = int(num_str)
                if 1 <= num_int <= 80:
                    valid_numbers.append(num_str)
                else:
                    raise ValueError(f"快乐8号码{num_str}超出范围01-80")
            
            # 验证号码唯一性
            if len(set(valid_numbers)) != len(valid_numbers):
                raise ValueError("快乐8号码重复")
            
            result_numbers = " ".join(valid_numbers)
            
            # 计算和值
            sum_value = sum(int(num) for num in valid_numbers)
            
            # 构建数据字典
            lottery_data = {
                'lottery_type': 'kl8',
                'draw_number': period_info,
                'draw_date': draw_date or datetime.now().date(),
                'result_numbers': result_numbers,
                'source': '500.com',
                'sum_value': sum_value,
                'sales_amount': None,  # 开奖页面没有销量信息
                'pool_amount': None    # 开奖页面没有奖池信息
            }
            
            # 验证数据
            self._validate_lottery_data(lottery_data, 'kl8')
            results.append(lottery_data)
            
            logger.info(f"成功解析快乐8数据: {period_info} - {result_numbers}")
            return results
            
        except Exception as e:
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
            logger.error(f"快乐8数据解析失败: {str(e)}")
            raise
    
    def scrape_single_lottery(self, lottery_type, limit=100):
        """爬取单个彩票类型的数据"""
        if lottery_type not in self.lottery_configs:
            return {
                'success': False,
                'message': f'不支持的彩票类型: {lottery_type}',
                'error': 'UNSUPPORTED_LOTTERY_TYPE'
            }
        
        config = self.lottery_configs[lottery_type]
        
        # 创建爬取日志
        log = ScrapingLog.objects.create(
            target_type=f'500.com_{lottery_type}',
            status='running'
        )
        log.started_at = timezone.now()
        log.save()
        
        try:
            logger.info(f"开始爬取 {config['name']} 数据...")
            
            # 设置请求参数
            params = config['params'].copy()
            params['limit'] = min(limit, 1000)  # 限制最大数量
            
            # 发送请求
            response = self._make_request(config['url'], params)
            
            # 解析数据
            lottery_data_list = self._parse_lottery_data(response.text, lottery_type)
            
            # 保存数据
            saved_count, error_count = self._save_lottery_data(lottery_data_list)
            
            # 更新日志
            log.status = 'completed'
            log.completed_at = timezone.now()
            log.results_found = len(lottery_data_list)
            log.save()
            
            result = {
                'success': True,
                'message': f'成功爬取 {config["name"]} 数据',
                'data': {
                    'lottery_type': lottery_type,
                    'lottery_name': config['name'],
                    'total_found': len(lottery_data_list),
                    'saved_count': saved_count,
                    'error_count': error_count,
                    'error_stats': self.error_stats.copy()
                }
            }
            
            logger.info(f"完成爬取 {config['name']}: 找到 {len(lottery_data_list)} 条，保存 {saved_count} 条")
            return result
            
        except Exception as e:
            # 更新日志
            log.status = 'failed'
            log.completed_at = timezone.now()
            log.error_message = str(e)
            log.save()
            
            logger.error(f"爬取 {config['name']} 失败: {str(e)}")
            return {
                'success': False,
                'message': f'爬取 {config["name"]} 失败: {str(e)}',
                'error': str(e),
                'error_stats': self.error_stats.copy()
            }
    
    def scrape_all_lottery_data(self, limit=100):
        """爬取所有彩票类型的数据"""
        logger.info("开始爬取所有彩票数据...")
        
        # 创建总体爬取日志
        main_log = ScrapingLog.objects.create(
            target_type='500.com_all_lottery',
            status='running'
        )
        main_log.started_at = timezone.now()
        main_log.save()
        
        results = {}
        total_saved = 0
        total_errors = 0
        
        try:
            for lottery_type, config in self.lottery_configs.items():
                try:
                    logger.info(f"正在爬取 {config['name']}...")
                    result = self.scrape_single_lottery(lottery_type, limit)
                    results[lottery_type] = result
                    
                    if result['success']:
                        total_saved += result['data']['saved_count']
                        total_errors += result['data']['error_count']
                    
                    # 在彩票类型之间添加延迟
                    time.sleep(random.uniform(2, 5))
                    
                except Exception as e:
                    logger.error(f"爬取 {config['name']} 时发生异常: {str(e)}")
                    results[lottery_type] = {
                        'success': False,
                        'message': f'爬取异常: {str(e)}',
                        'error': str(e)
                    }
                    total_errors += 1
            
            # 更新主日志
            main_log.status = 'completed'
            main_log.completed_at = timezone.now()
            main_log.results_found = total_saved
            main_log.save()
            
            success_count = sum(1 for r in results.values() if r['success'])
            
            return {
                'success': True,
                'message': f'批量爬取完成: 成功 {success_count}/{len(self.lottery_configs)} 个彩票类型',
                'data': {
                    'total_lottery_types': len(self.lottery_configs),
                    'success_count': success_count,
                    'total_saved': total_saved,
                    'total_errors': total_errors,
                    'results': results,
                    'error_stats': self.error_stats.copy()
                }
            }
            
        except Exception as e:
            # 更新主日志
            main_log.status = 'failed'
            main_log.completed_at = timezone.now()
            main_log.error_message = str(e)
            main_log.save()
            
            logger.error(f"批量爬取失败: {str(e)}")
            return {
                'success': False,
                'message': f'批量爬取失败: {str(e)}',
                'error': str(e),
                'partial_results': results,
                'error_stats': self.error_stats.copy()
            }
    
    def get_error_statistics(self):
        """获取错误统计信息"""
        return {
            'error_stats': self.error_stats.copy(),
            'error_rate': self.error_stats['total_errors'] / max(1, self.error_stats.get('total_requests', 1)),
            'most_common_error': max(
                ['network_errors', 'parse_errors', 'data_errors'],
                key=lambda x: self.error_stats[x]
            ) if self.error_stats['total_errors'] > 0 else None
        }


class FootballLotteryScraper(Lottery500Scraper):
    """足彩胜负彩和任选九数据爬虫"""
    
    def __init__(self):
        super().__init__()
        # 足彩特有的URL配置
        self.football_base_url = "https://trade.500.com"
        self.sfc_url = f"{self.football_base_url}/sfc/"
        self.rx9_url = f"{self.football_base_url}/rx9/"
        self.jqc_url = f"{self.football_base_url}/jqc/"
        self.bqc_url = f"{self.football_base_url}/bqc/"
        self.jczq_url = f"{self.football_base_url}/jczq/"
        self.jclq_url = f"{self.football_base_url}/jclq/"

        # 足彩配置
        self.football_configs = {
            'sfc': {
                'name': '胜负彩',
                'url': self.sfc_url,
                'params': {}
            },
            'rx9': {
                'name': '任选九',
                'url': self.rx9_url,
                'params': {}
            },
            'jqc': {
                'name': '进球彩',
                'url': self.jqc_url,
                'params': {}
            },
            'bqc': {
                'name': '半全场',
                'url': self.bqc_url,
                'params': {}
            },
            'jczq': {
                'name': '竞彩足球',
                'url': self.jczq_url,
                'params': {}
            },
            'jclq': {
                'name': '竞彩篮球',
                'url': self.jclq_url,
                'params': {}
            }
        }
    
    def scrape_sfc_data(self, expect_period=None):
        """爬取胜负彩数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='football_sfc',
            status='running',
            started_at=timezone.now()
        )

        try:
            logger.info(f"开始爬取胜负彩数据，期号: {expect_period}")

            # 构建URL
            url = self.sfc_url
            if expect_period:
                url = f"{url}?expect={expect_period}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析期号和截止时间
            period_info = self._extract_period_info(soup)
            deadline_time = None
            if period_info:
                expect_period = period_info.get('expect_period', expect_period)
                deadline_time = period_info.get('deadline_time')
                logger.info(f"解析到期号: {expect_period}, 截止时间: {deadline_time}")

            # 解析比赛数据
            matches_data = self._parse_sfc_page(soup, expect_period, deadline_time)

            # 处理比赛数据
            processed_matches = 0
            created_odds = 0

            for match_data in matches_data:
                try:
                    match, odds_created = self._process_sfc_match_data(match_data)
                    if match:
                        processed_matches += 1
                        created_odds += odds_created
                except Exception as e:
                    logger.error(f"处理胜负彩比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.odds_records_created = created_odds
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()

            logger.info(f"胜负彩爬取完成: 发现{len(matches_data)}场比赛, 创建{created_odds}条赔率记录")

            return {
                'success': True,
                'expect_period': expect_period,
                'deadline_time': deadline_time,
                'matches_found': len(matches_data),
                'odds_created': created_odds,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"胜负彩爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()

            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }
    
    def scrape_rx9_data(self, expect_period=None):
        """爬取任选九数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='football_rx9',
            status='running',
            started_at=timezone.now()
        )
        
        try:
            logger.info(f"开始爬取任选九数据，期号: {expect_period}")
            
            # 构建URL
            url = self.rx9_url
            if expect_period:
                url = f"{url}?expect={expect_period}"
            
            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 解析任选九数据
            rx9_data = self._parse_rx9_page(soup, expect_period)
            
            # 处理任选九数据
            processed_selections = 0
            
            for selection_data in rx9_data:
                try:
                    selection = self._process_rx9_selection_data(selection_data)
                    if selection:
                        processed_selections += 1
                except Exception as e:
                    logger.error(f"处理任选九选中数据失败: {e}")
                    continue
            
            # 更新日志
            log_entry.matches_found = len(rx9_data)
            log_entry.status = 'completed' if processed_selections > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()
            
            logger.info(f"任选九爬取完成: 处理{processed_selections}个选中场次")
            
            return {
                'success': True,
                'selections_processed': processed_selections,
                'log_id': log_entry.id
            }
            
        except Exception as e:
            logger.error(f"任选九爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()
            
            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }
    
    def _parse_sfc_page(self, soup, expect_period, deadline_time=None):
        """解析胜负彩页面"""
        matches_data = []

        try:
            # 查找比赛表格 - 500彩票网的实际结构
            table = None

            # 尝试多种可能的表格选择器
            table_selectors = [
                'table#vsTable',
                'table.bet-tb',
                'table.table-bordered',
                'table.table',
                'table',
                '.match-list table',
                '#matchList table',
                '.sfc-table'
            ]

            for selector in table_selectors:
                table = soup.select_one(selector)
                if table:
                    logger.info(f"找到比赛表格，使用选择器: {selector}")
                    break

            if not table:
                logger.warning("未找到比赛表格，尝试查找其他结构")
                # 尝试查找其他可能的结构
                matches_data = self._parse_alternative_structure(soup, expect_period)
                return matches_data

            # 解析表格行 - 查找包含data-vs属性的行
            rows = table.find_all('tr', class_='bet-tb-tr')
            if not rows:
                # 如果没有找到bet-tb-tr类的行，尝试所有tr
                rows = table.find_all('tr')
                # 过滤掉表头行
                rows = [row for row in rows if row.get('data-vs')]
            
            if not rows:
                logger.warning("表格中没有数据行")
                return matches_data

            # 处理数据行
            for i, row in enumerate(rows, 1):
                try:
                    match_data = self._extract_match_info_from_tr(row, expect_period, i, deadline_time)
                    if match_data:
                        matches_data.append(match_data)
                except Exception as e:
                    logger.error(f"解析第{i}行比赛数据失败: {e}")
                    continue

            logger.info(f"解析胜负彩页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析胜负彩页面失败: {e}")
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1

        return matches_data
    
    def _parse_alternative_structure(self, soup, expect_period):
        """解析替代结构（当表格不存在时）"""
        matches_data = []
        
        try:
            # 尝试查找div结构
            match_items = soup.find_all('div', class_=re.compile(r'match|game|item'))
            
            if not match_items:
                # 尝试查找其他可能的结构
                match_items = soup.find_all('tr', class_=re.compile(r'match|game|item'))
            
            for i, item in enumerate(match_items, 1):
                try:
                    match_data = self._extract_match_info_from_div(item, expect_period, i)
                    if match_data:
                        matches_data.append(match_data)
                except Exception as e:
                    logger.error(f"解析第{i}个比赛项目失败: {e}")
                    continue
            
            logger.info(f"使用替代结构解析完成，找到{len(matches_data)}场比赛")
            
        except Exception as e:
            logger.error(f"解析替代结构失败: {e}")
        
        return matches_data
    
    def _parse_rx9_page(self, soup, expect_period):
        """解析任选九页面"""
        rx9_data = []
        
        try:
            # 查找任选九选中场次
            selection_elements = soup.find_all('input', {'type': 'checkbox', 'name': 'rx9_selection'})
            
            for element in selection_elements:
                try:
                    selection_data = self._extract_rx9_selection_info(element, expect_period)
                    if selection_data:
                        rx9_data.append(selection_data)
                except Exception as e:
                    logger.error(f"解析任选九选中信息失败: {e}")
                    continue
            
            logger.info(f"解析任选九页面完成，找到{len(rx9_data)}个选中场次")
            
        except Exception as e:
            logger.error(f"解析任选九页面失败: {e}")
            self.error_stats['parse_errors'] += 1
            self.error_stats['total_errors'] += 1
        
        return rx9_data
    
    def _extract_match_info_from_tr(self, row, expect_period, row_index=None, deadline_time=None):
        """从tr元素提取比赛信息（500彩票网格式）"""
        try:
            # 从data属性中提取信息
            data_vs = row.get('data-vs', '')
            data_bjpl = row.get('data-bjpl', '')
            data_cid = row.get('data-cid', '')
            
            if not data_vs:
                logger.warning(f"行{row_index}没有data-vs属性")
                return None
            
            # 提取比赛序号
            match_number = int(data_cid) if data_cid.isdigit() else row_index
            
            # 提取队伍名称
            home_team, away_team = self._extract_teams_from_text(data_vs)
            
            # 提取联赛名称
            league_cell = row.find('td', class_='td-evt')
            league_name = league_cell.get_text(strip=True) if league_cell else '未知联赛'
            
            # 提取比赛时间
            time_cell = row.find('td', class_='td-endtime')
            match_time = self._extract_match_time_from_text(time_cell.get_text(strip=True)) if time_cell else datetime.now()
            
            # 提取赔率信息
            odds_data = self._extract_odds_from_data_bjpl(data_bjpl)
            
            # 数据验证
            if not self._validate_match_data(match_number, home_team, away_team):
                logger.warning(f"行{row_index}的比赛数据验证失败")
                return None

            return {
                'expect_period': expect_period,
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'odds_data': odds_data,
                'deadline_time': deadline_time
            }

        except Exception as e:
            logger.error(f"从tr元素提取比赛信息失败 (行{row_index}): {e}")
            return None

    def _extract_match_info(self, row, expect_period, row_index=None):
        """提取比赛信息（通用方法）"""
        try:
            cells = row.find_all('td')
            if len(cells) < 4:
                logger.warning(f"行{row_index}的单元格数量不足: {len(cells)}")
                return None

            # 提取比赛基本信息
            match_number = self._extract_match_number(cells[0], row_index)
            league_name = self._extract_league_name(cells[1])
            home_team, away_team = self._extract_teams(cells[2])
            match_time = self._extract_match_time(cells[3])

            # 提取赔率信息
            odds_data = self._extract_odds_data(cells[4:])

            # 数据验证
            if not self._validate_match_data(match_number, home_team, away_team):
                logger.warning(f"行{row_index}的比赛数据验证失败")
                return None

            return {
                'expect_period': expect_period,
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'odds_data': odds_data
            }

        except Exception as e:
            logger.error(f"提取比赛信息失败 (行{row_index}): {e}")
            return None
    
    def _extract_match_info_from_div(self, div_element, expect_period, index):
        """从div元素中提取比赛信息"""
        try:
            # 尝试从div结构中提取信息
            match_number = index
            
            # 查找联赛名称
            league_elem = div_element.find(class_=re.compile(r'league|competition'))
            league_name = league_elem.get_text().strip() if league_elem else "未知联赛"
            
            # 查找队伍信息
            teams_elem = div_element.find(class_=re.compile(r'teams|match'))
            if teams_elem:
                home_team, away_team = self._extract_teams_from_text(teams_elem.get_text())
            else:
                home_team, away_team = "主队", "客队"
            
            # 查找时间信息
            time_elem = div_element.find(class_=re.compile(r'time|date'))
            match_time = self._extract_match_time_from_text(time_elem.get_text().strip()) if time_elem else datetime.now()
            
            # 查找赔率信息
            odds_data = self._extract_odds_from_div(div_element)
            
            return {
                'expect_period': expect_period,
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'odds_data': odds_data
            }
            
        except Exception as e:
            logger.error(f"从div元素提取比赛信息失败: {e}")
            return None
    
    def _extract_match_number(self, cell, row_index=None):
        """提取比赛序号"""
        try:
            text = cell.get_text().strip()
            # 提取数字
            numbers = re.findall(r'\d+', text)
            if numbers:
                return int(numbers[0])
            elif row_index:
                return row_index
            else:
                return 0
        except:
            return row_index if row_index else 0
    
    def _extract_league_name(self, cell):
        """提取联赛名称"""
        try:
            return cell.get_text().strip()
        except:
            return "未知联赛"
    
    def _extract_teams(self, cell):
        """提取主客队名称"""
        try:
            text = cell.get_text().strip()
            return self._extract_teams_from_text(text)
        except:
            return "主队", "客队"
    
    def _extract_teams_from_text(self, text):
        """从文本中提取主客队名称"""
        try:
            if not text:
                return "主队", "客队"
            
            # 多种可能的分隔符，按优先级排序
            separators = [' vs ', ' VS ', 'vs', 'VS', ' v ', ' - ', ' — ', ' vs. ', ' VS. ']

            for sep in separators:
                if sep in text:
                    teams = text.split(sep)
                    if len(teams) >= 2:
                        home_team = teams[0].strip()
                        away_team = teams[1].strip()
                        # 验证队伍名称不为空且长度合理
                        if home_team and away_team and len(home_team) >= 2 and len(away_team) >= 2:
                            return home_team, away_team

            # 如果没有找到分隔符，尝试其他方法
            # 可能是格式如 "主队(客队)" 或 "主队 客队"
            if '(' in text and ')' in text:
                # 格式: "主队(客队)"
                parts = text.split('(')
                if len(parts) >= 2:
                    home_team = parts[0].strip()
                    away_team = parts[1].replace(')', '').strip()
                    if home_team and away_team and len(home_team) >= 2 and len(away_team) >= 2:
                        return home_team, away_team

            # 如果都没有找到，返回默认值
            return "主队", "客队"

        except:
            return "主队", "客队"
    
    def _extract_match_time(self, cell):
        """提取比赛时间"""
        try:
            text = cell.get_text().strip()
            return self._extract_match_time_from_text(text)
        except:
            return datetime.now()
    
    def _extract_match_time_from_text(self, text):
        """从文本中提取比赛时间"""
        try:
            # 多种可能的时间格式
            time_formats = [
                "%m-%d %H:%M",      # 09-25 03:00
                "%m/%d %H:%M",      # 09/25 03:00
                "%Y-%m-%d %H:%M",   # 2024-09-25 03:00
                "%Y/%m/%d %H:%M",   # 2024/09/25 03:00
                "%d-%m %H:%M",      # 25-09 03:00
                "%d/%m %H:%M",      # 25/09 03:00
                "%H:%M",            # 03:00
            ]
            
            for fmt in time_formats:
                try:
                    return datetime.strptime(text, fmt)
                except ValueError:
                    continue
            
            # 如果所有格式都失败，尝试提取数字
            numbers = re.findall(r'\d+', text)
            if len(numbers) >= 2:
                try:
                    # 假设前两个数字是月日
                    month = int(numbers[0])
                    day = int(numbers[1])
                    hour = int(numbers[2]) if len(numbers) > 2 else 0
                    minute = int(numbers[3]) if len(numbers) > 3 else 0
                    
                    # 使用当前年份
                    current_year = datetime.now().year
                    return datetime(current_year, month, day, hour, minute)
                except:
                    pass
            
            return datetime.now()
            
        except:
            return datetime.now()
    
    def _extract_odds_data(self, cells):
        """提取赔率数据"""
        odds_data = {}
        
        try:
            # 假设赔率在后续的单元格中
            for i, cell in enumerate(cells):
                try:
                    text = cell.get_text().strip()
                    odds_value = self._parse_odds_value(text)
                    if odds_value is not None:
                        if i == 0:
                            odds_data['win'] = odds_value
                        elif i == 1:
                            odds_data['draw'] = odds_value
                        elif i == 2:
                            odds_data['lose'] = odds_value
                except:
                    continue
            
            return odds_data
            
        except Exception as e:
            logger.error(f"提取赔率数据失败: {e}")
            return {}
    
    def _extract_odds_from_div(self, div_element):
        """从div元素中提取赔率数据"""
        odds_data = {}
        
        try:
            # 查找赔率相关的元素
            odds_elements = div_element.find_all(class_=re.compile(r'odds|bet|price'))
            
            for i, elem in enumerate(odds_elements):
                try:
                    text = elem.get_text().strip()
                    odds_value = self._parse_odds_value(text)
                    if odds_value is not None:
                        if i == 0:
                            odds_data['win'] = odds_value
                        elif i == 1:
                            odds_data['draw'] = odds_value
                        elif i == 2:
                            odds_data['lose'] = odds_value
                except:
                    continue
            
            return odds_data
            
        except Exception as e:
            logger.error(f"从div元素提取赔率数据失败: {e}")
            return {}
    
    def _extract_odds_from_data_bjpl(self, data_bjpl):
        """从data-bjpl属性提取赔率数据"""
        try:
            if not data_bjpl:
                return {'win': None, 'draw': None, 'lose': None}
            
            # data-bjpl格式: "2.28,3.47,2.95" (胜,平,负)
            odds_parts = data_bjpl.split(',')
            if len(odds_parts) >= 3:
                win_odds = self._parse_odds_value(odds_parts[0])
                draw_odds = self._parse_odds_value(odds_parts[1])
                lose_odds = self._parse_odds_value(odds_parts[2])
                
                return {
                    'win': win_odds,
                    'draw': draw_odds,
                    'lose': lose_odds
                }
            else:
                logger.warning(f"data-bjpl格式不正确: {data_bjpl}")
                return {'win': None, 'draw': None, 'lose': None}
                
        except Exception as e:
            logger.error(f"解析data-bjpl失败: {e}")
            return {'win': None, 'draw': None, 'lose': None}

    def _extract_period_info(self, soup):
        """提取期号和截止时间信息"""
        try:
            period_info = {}
            
            # 查找期号信息 - 从页面标题或特定元素中提取
            # 根据图片显示，期号格式为"当前第25137期"
            period_text = None
            
            # 尝试多种方式查找期号
            # 直接查找包含"当前第"的文本节点
            period_elements = soup.find_all(string=lambda text: text and '当前第' in text)
            for element in period_elements:
                text = element.strip()
                if '当前第' in text and '期' in text:
                    period_text = text
                    break
            
            # 如果没有找到，尝试从页面标题中提取
            if not period_text:
                title = soup.find('title')
                if title:
                    title_text = title.get_text()
                    if '第' in title_text and '期' in title_text:
                        period_text = title_text
            
            # 解析期号
            if period_text:
                period_match = re.search(r'第(\d+)期', period_text)
                if period_match:
                    period_info['expect_period'] = period_match.group(1)
                    logger.info(f"从文本'{period_text}'中提取到期号: {period_info['expect_period']}")
            
            # 查找截止时间信息 - 格式为"官方售彩截止时间: 09-24 22:00"
            deadline_text = None
            # 直接查找包含"截止时间"的文本节点
            deadline_elements = soup.find_all(string=lambda text: text and '截止时间' in text)
            for element in deadline_elements:
                text = element.strip()
                if '截止时间' in text:
                    deadline_text = text
                    break
            
            # 解析截止时间
            if deadline_text:
                # 提取时间部分，格式如"09-24 22:00"
                time_match = re.search(r'(\d{2}-\d{2}\s+\d{2}:\d{2})', deadline_text)
                if time_match:
                    time_str = time_match.group(1)
                    try:
                        # 解析时间，假设是当前年份
                        current_year = datetime.now().year
                        deadline_time = datetime.strptime(f"{current_year}-{time_str}", "%Y-%m-%d %H:%M")
                        period_info['deadline_time'] = deadline_time
                        logger.info(f"从文本'{deadline_text}'中提取到截止时间: {deadline_time}")
                    except ValueError as e:
                        logger.warning(f"解析截止时间失败: {e}")
            
            return period_info if period_info else None
            
        except Exception as e:
            logger.error(f"提取期号信息失败: {e}")
            return None

    def _parse_odds_value(self, text):
        """解析赔率值"""
        try:
            if not text:
                return None

            # 清理文本，移除非数字字符（除了小数点）
            cleaned_text = re.sub(r'[^\d.]', '', text)

            if not cleaned_text:
                return None

            # 尝试转换为浮点数
            odds_value = float(cleaned_text)

            # 验证赔率值的合理性
            if 1.0 <= odds_value <= 100.0:
                return odds_value
            else:
                logger.warning(f"赔率值超出合理范围: {odds_value}")
                return None

        except:
            return None
    
    def _validate_match_data(self, match_number, home_team, away_team):
        """验证比赛数据的有效性"""
        try:
            # 验证比赛序号
            if not isinstance(match_number, int) or match_number <= 0:
                return False
            
            # 验证队伍名称
            if not home_team or not away_team:
                return False
            
            if home_team == "主队" and away_team == "客队":
                return False
            
            if len(home_team.strip()) < 2 or len(away_team.strip()) < 2:
                return False
            
            return True
            
        except:
            return False
    
    def _clean_and_validate_data(self, data):
        """清理和验证数据"""
        try:
            # 清理字符串数据
            if 'home_team' in data:
                data['home_team'] = data['home_team'].strip()
            if 'away_team' in data:
                data['away_team'] = data['away_team'].strip()
            if 'league_name' in data:
                data['league_name'] = data['league_name'].strip()
            
            # 验证必要字段
            required_fields = ['expect_period', 'match_number', 'home_team', 'away_team']
            for field in required_fields:
                if field not in data or not data[field]:
                    return False
            
            return True
            
        except:
            return False
    
    def _extract_rx9_selection_info(self, element, expect_period):
        """提取任选九选中信息"""
        try:
            # 从checkbox元素中提取信息
            match_number = element.get('value', '0')
            is_selected = element.get('checked') is not None
            
            return {
                'expect_period': expect_period,
                'match_number': int(match_number),
                'is_selected': is_selected
            }
            
        except Exception as e:
            logger.error(f"提取任选九选中信息失败: {e}")
            return None
    
    def _process_sfc_match_data(self, match_data):
        """处理胜负彩比赛数据"""
        from .models import FootballLotteryMatch, FootballOddsRecord
        
        try:
            with transaction.atomic():
                # 创建或更新比赛记录
                match, created = FootballLotteryMatch.objects.get_or_create(
                    expect_period=match_data['expect_period'],
                    match_number=match_data['match_number'],
                    defaults={
                        'match_id': f"sfc_{match_data['expect_period']}_{match_data['match_number']}",
                        'league_name': match_data['league_name'],
                        'home_team': match_data['home_team'],
                        'away_team': match_data['away_team'],
                        'match_time': match_data['match_time'],
                        'match_date': match_data['match_time'].date(),
                        'status': 'upcoming',
                        'deadline_time': match_data.get('deadline_time')
                    }
                )
                
                # 如果比赛已存在，更新截止时间
                if not created and match_data.get('deadline_time'):
                    match.deadline_time = match_data['deadline_time']
                    match.save()
                
                # 创建赔率记录
                odds_created = 0
                for bet_type, odds_value in match_data['odds_data'].items():
                    if odds_value:
                        FootballOddsRecord.objects.create(
                            match=match,
                            expect_period=match_data['expect_period'],
                            match_number=match_data['match_number'],
                            bet_type=bet_type,
                            football_bet_type=bet_type,
                            odds_value=odds_value,
                            source='500.com'
                        )
                        odds_created += 1
                
                return match, odds_created
                
        except Exception as e:
            logger.error(f"处理胜负彩比赛数据失败: {e}")
            self.error_stats['data_errors'] += 1
            self.error_stats['total_errors'] += 1
            return None, 0
    
    def _process_rx9_selection_data(self, selection_data):
        """处理任选九选中数据"""
        from .models import FootballLotteryMatch, Rx9Selection
        
        try:
            with transaction.atomic():
                # 查找对应的比赛记录
                match = FootballLotteryMatch.objects.filter(
                    expect_period=selection_data['expect_period'],
                    match_number=selection_data['match_number']
                ).first()
                
                if not match:
                    logger.warning(f"未找到对应的比赛记录: {selection_data}")
                    return None
                
                # 创建或更新任选九选中记录
                selection, created = Rx9Selection.objects.get_or_create(
                    football_match=match,
                    defaults={
                        'is_selected': selection_data['is_selected']
                    }
                )
                
                # 更新比赛记录的任选九选中状态
                match.is_rx9_selected = selection_data['is_selected']
                match.save()
                
                return selection
                
        except Exception as e:
            logger.error(f"处理任选九选中数据失败: {e}")
            self.error_stats['data_errors'] += 1
            self.error_stats['total_errors'] += 1
            return None
    
    def scrape_football_lottery_data(self, lottery_type='sfc', expect_period=None):
        """爬取足彩数据的统一接口"""
        try:
            if lottery_type == 'sfc':
                return self.scrape_sfc_data(expect_period)
            elif lottery_type == 'rx9':
                return self.scrape_rx9_data(expect_period)
            elif lottery_type == 'jqc':
                return self.scrape_jqc_data(expect_period)
            elif lottery_type == 'bqc':
                return self.scrape_bqc_data(expect_period)
            elif lottery_type == 'jczq':
                return self.scrape_jczq_data(expect_period)
            elif lottery_type == 'jclq':
                return self.scrape_jclq_data(expect_period)
            else:
                raise ValueError(f"不支持的足彩类型: {lottery_type}")
                
        except Exception as e:
            logger.error(f"爬取足彩数据失败: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def scrape_jqc_data(self, expect_period=None):
        """爬取进球彩数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='football_jqc',
            status='running',
            started_at=timezone.now()
        )

        try:
            logger.info(f"开始爬取进球彩数据，期号: {expect_period}")

            # 构建URL
            url = self.jqc_url
            if expect_period:
                url = f"{url}?expect={expect_period}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析期号信息
            period_info = self._extract_jqc_period_info(soup)
            if period_info:
                expect_period = period_info.get('expect_period', expect_period)
                logger.info(f"解析到期号: {expect_period}")

            # 解析比赛数据
            matches_data = self._parse_jqc_page(soup, expect_period)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_jqc_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理进球彩比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()

            logger.info(f"进球彩爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'expect_period': expect_period,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"进球彩爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()

            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }

    def _extract_jqc_period_info(self, soup):
        """提取进球彩期号信息"""
        try:
            period_info = {}
            
            # 查找期号信息
            period_elements = soup.find_all(string=lambda text: text and '期' in text)
            for element in period_elements:
                text = element.strip()
                if '第' in text and '期' in text:
                    period_match = re.search(r'第(\d+)期', text)
                    if period_match:
                        period_info['expect_period'] = period_match.group(1)
                        logger.info(f"从文本'{text}'中提取到期号: {period_info['expect_period']}")
                        break
            
            return period_info if period_info else None
            
        except Exception as e:
            logger.error(f"提取进球彩期号信息失败: {e}")
            return None

    def _parse_jqc_page(self, soup, expect_period):
        """解析进球彩页面"""
        matches_data = []

        try:
            # 查找比赛表格
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 1:  # 有数据行
                    # 跳过表头，处理数据行
                    for row in rows[1:]:
                        try:
                            match_data = self._extract_jqc_match_info(row, expect_period)
                            if match_data:
                                matches_data.append(match_data)
                        except Exception as e:
                            logger.error(f"解析进球彩比赛行失败: {e}")
                            continue

            logger.info(f"解析进球彩页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析进球彩页面失败: {e}")

        return matches_data

    def _extract_jqc_match_info(self, row, expect_period):
        """提取进球彩比赛信息"""
        try:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4:
                return None

            # 提取基本信息
            match_number = int(cells[0].get_text(strip=True)) if cells[0].get_text(strip=True).isdigit() else None
            league_name = cells[1].get_text(strip=True)
            match_time_text = cells[2].get_text(strip=True)

            if not match_number:
                return None

            # 解析比赛时间
            match_time = self._extract_jqc_match_time(match_time_text)

            # 从HTML结构中提取队伍名称和比分
            home_team, away_team, home_goals, away_goals = self._extract_jqc_teams_from_html(cells[3])

            # 解析进球结果
            home_goal_result, away_goal_result = self._parse_jqc_goal_results(home_goals, away_goals)

            return {
                'expect_period': expect_period,
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'home_goals': home_goals,
                'away_goals': away_goals,
                'home_goal_result': home_goal_result,
                'away_goal_result': away_goal_result
            }

        except Exception as e:
            logger.error(f"提取进球彩比赛信息失败: {e}")
            return None

    def _extract_jqc_teams_from_html(self, team_cell):
        """从HTML结构中提取队伍名称和比分"""
        try:
            # 查找队伍名称链接
            home_team_span = team_cell.find('span', class_='team-l')
            away_team_span = team_cell.find('span', class_='team-r')
            
            home_team = None
            away_team = None
            
            if home_team_span:
                home_team_link = home_team_span.find('a', class_='team-l')
                if home_team_link:
                    home_team = home_team_link.get_text(strip=True)
            
            if away_team_span:
                away_team_link = away_team_span.find('a', class_='team-r')
                if away_team_link:
                    away_team = away_team_link.get_text(strip=True)
            
            # 查找比分
            vs_element = team_cell.find('i', class_='team-vs')
            score_text = vs_element.get_text(strip=True) if vs_element else None
            
            if home_team and away_team and score_text:
                # 解析比分
                home_goals, away_goals = self._parse_jqc_score(score_text)
                logger.info(f"成功提取队伍: {home_team} vs {away_team}, 比分: {score_text}")
                return home_team, away_team, home_goals, away_goals
            else:
                logger.warning(f"队伍信息不完整: 主队={home_team}, 客队={away_team}, 比分={score_text}")
                # 回退到文本解析
                teams_text = team_cell.get_text(strip=True)
                return self._extract_jqc_teams_and_score(teams_text)
                
        except Exception as e:
            logger.error(f"从HTML提取队伍信息失败: {e}")
            # 回退到文本解析
            teams_text = team_cell.get_text(strip=True)
            return self._extract_jqc_teams_and_score(teams_text)

    def _parse_jqc_score(self, score_text):
        """解析进球彩比分"""
        try:
            # 处理3+格式
            if '+' in score_text:
                score_text = score_text.replace('+', '')
            
            # 解析比分
            score_match = re.search(r'(\d+):(\d+)', score_text)
            if score_match:
                home_goals = int(score_match.group(1))
                away_goals = int(score_match.group(2))
                return home_goals, away_goals
            else:
                return None, None
                
        except Exception as e:
            logger.error(f"解析比分失败: {e}")
            return None, None

    def _extract_jqc_match_time(self, time_text):
        """提取进球彩比赛时间"""
        try:
            # 格式如 "07-26 01:00"
            time_match = re.search(r'(\d{2}-\d{2})\s+(\d{2}:\d{2})', time_text)
            if time_match:
                month_day = time_match.group(1)
                time_str = time_match.group(2)
                
                # 假设是当前年份
                current_year = datetime.now().year
                full_time_str = f"{current_year}-{month_day} {time_str}"
                
                return datetime.strptime(full_time_str, "%Y-%m-%d %H:%M")
            
            return datetime.now()
            
        except Exception as e:
            logger.error(f"解析进球彩比赛时间失败: {e}")
            return datetime.now()

    def _extract_jqc_teams_and_score(self, teams_text):
        """提取进球彩队伍名称和比分"""
        try:
            # 格式如 "[8]腓特烈3+:2斯特罗姆[15]"
            # 或者 "[10]查路2:2瓦萨[7]"
            
            # 提取比分
            score_match = re.search(r'(\d+):(\d+)', teams_text)
            if score_match:
                home_goals = int(score_match.group(1))
                away_goals = int(score_match.group(2))
            else:
                # 处理3+格式
                score_match = re.search(r'(\d+\+?):(\d+\+?)', teams_text)
                if score_match:
                    home_goals = int(score_match.group(1).replace('+', ''))
                    away_goals = int(score_match.group(2).replace('+', ''))
                else:
                    home_goals = None
                    away_goals = None

            # 提取队伍名称 - 改进的解析逻辑
            # 先移除比分，保留排名信息用于分割
            text_without_score = re.sub(r'\d+\+?:\d+\+?', '|', teams_text)
            
            # 按排名信息分割
            parts = re.split(r'\[[\d]+\]', text_without_score)
            
            if len(parts) >= 3:
                # 格式: [排名]队伍1比分|队伍2[排名]
                home_team = parts[1].strip()
                away_team = parts[2].replace('|', '').strip()
            else:
                # 尝试其他分割方式
                clean_text = re.sub(r'\[[\d]+\]', '', teams_text)
                clean_text = re.sub(r'\d+:\d+', '', clean_text)
                clean_text = re.sub(r'\d+\+?:\d+\+?', '', clean_text)
                
                if 'vs' in clean_text.lower():
                    teams = clean_text.split('vs')
                elif 'VS' in clean_text:
                    teams = clean_text.split('VS')
                else:
                    # 按空格分割
                    teams = clean_text.split()
                    if len(teams) >= 2:
                        home_team = teams[0].strip()
                        away_team = teams[-1].strip()
                    else:
                        home_team = "主队"
                        away_team = "客队"
                    return home_team, away_team, home_goals, away_goals

                if len(teams) >= 2:
                    home_team = teams[0].strip()
                    away_team = teams[1].strip()
                else:
                    home_team = "主队"
                    away_team = "客队"

            return home_team, away_team, home_goals, away_goals

        except Exception as e:
            logger.error(f"提取进球彩队伍和比分失败: {e}")
            return "主队", "客队", None, None

    def _parse_jqc_goal_results(self, home_goals, away_goals):
        """解析进球彩进球结果"""
        try:
            def parse_goal_result(goals):
                if goals is None:
                    return None
                elif goals == 0:
                    return '0'
                elif goals == 1:
                    return '1'
                elif goals == 2:
                    return '2'
                elif goals >= 3:
                    return '3+'
                else:
                    return None

            home_goal_result = parse_goal_result(home_goals)
            away_goal_result = parse_goal_result(away_goals)

            return home_goal_result, away_goal_result

        except Exception as e:
            logger.error(f"解析进球彩进球结果失败: {e}")
            return None, None

    def _process_jqc_match_data(self, match_data):
        """处理进球彩比赛数据"""
        try:
            from .models import JqcMatch
            from django.db import transaction
            
            with transaction.atomic():
                # 创建或更新比赛记录
                match, created = JqcMatch.objects.get_or_create(
                    expect_period=match_data['expect_period'],
                    match_number=match_data['match_number'],
                    defaults={
                        'league_name': match_data['league_name'],
                        'home_team': match_data['home_team'],
                        'away_team': match_data['away_team'],
                        'match_time': match_data['match_time'],
                        'match_date': match_data['match_time'].date(),
                        'home_goals': match_data['home_goals'],
                        'away_goals': match_data['away_goals'],
                        'home_goal_result': match_data['home_goal_result'],
                        'away_goal_result': match_data['away_goal_result'],
                        'status': 'upcoming'
                    }
                )
                
                # 如果记录已存在，更新队伍名称和其他信息
                if not created:
                    match.league_name = match_data['league_name']
                    match.home_team = match_data['home_team']
                    match.away_team = match_data['away_team']
                    match.match_time = match_data['match_time']
                    match.match_date = match_data['match_time'].date()
                    match.home_goals = match_data['home_goals']
                    match.away_goals = match_data['away_goals']
                    match.home_goal_result = match_data['home_goal_result']
                    match.away_goal_result = match_data['away_goal_result']
                    match.save()
                    logger.info(f"更新进球彩比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                else:
                    logger.info(f"创建进球彩比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                
                return match
                
        except Exception as e:
            logger.error(f"处理进球彩比赛数据失败: {e}")
            return None
    
    def scrape_bqc_data(self, expect_period=None):
        """爬取半全场数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='football_bqc',
            status='running',
            started_at=timezone.now()
        )

        try:
            logger.info(f"开始爬取半全场数据，期号: {expect_period}")

            # 构建URL
            url = self.bqc_url
            if expect_period:
                url = f"{url}?expect={expect_period}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析期号和截止时间
            period_info = self._extract_bqc_period_info(soup)
            deadline_time = None
            if period_info:
                expect_period = period_info.get('expect_period', expect_period)
                deadline_time = period_info.get('deadline_time')
                logger.info(f"解析到期号: {expect_period}, 截止时间: {deadline_time}")

            # 解析比赛数据
            matches_data = self._parse_bqc_page(soup, expect_period, deadline_time)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_bqc_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理半全场比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()

            logger.info(f"半全场爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'expect_period': expect_period,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"半全场爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()

            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }

    def _extract_bqc_period_info(self, soup):
        """提取半全场期号和截止时间信息"""
        try:
            period_info = {}
            
            # 查找期号信息
            period_elements = soup.find_all(string=lambda text: text and '期' in text)
            for element in period_elements:
                text = element.strip()
                if '第' in text and '期' in text:
                    period_match = re.search(r'第(\d+)期', text)
                    if period_match:
                        period_info['expect_period'] = period_match.group(1)
                        logger.info(f"从文本'{text}'中提取到期号: {period_info['expect_period']}")
                        break
            
            # 查找截止时间信息
            deadline_elements = soup.find_all(string=lambda text: text and '截止时间' in text)
            for element in deadline_elements:
                text = element.strip()
                if '截止时间' in text:
                    time_match = re.search(r'(\d{2}-\d{2}\s+\d{2}:\d{2})', text)
                    if time_match:
                        time_str = time_match.group(1)
                        try:
                            current_year = datetime.now().year
                            deadline_time = datetime.strptime(f"{current_year}-{time_str}", "%Y-%m-%d %H:%M")
                            period_info['deadline_time'] = deadline_time
                            logger.info(f"从文本'{text}'中提取到截止时间: {deadline_time}")
                        except ValueError as e:
                            logger.warning(f"解析截止时间失败: {e}")
                    break
            
            return period_info if period_info else None
            
        except Exception as e:
            logger.error(f"提取半全场期号信息失败: {e}")
            return None

    def _parse_bqc_page(self, soup, expect_period, deadline_time=None):
        """解析半全场页面"""
        matches_data = []

        try:
            # 查找比赛表格
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 1:  # 有数据行
                    # 检查第一行是否是表头
                    first_row_cells = rows[0].find_all(['td', 'th'])
                    first_cell_text = first_row_cells[0].get_text(strip=True) if first_row_cells else ""
                    
                    # 如果第一行第一列是"场次"，则跳过第一行（表头）
                    start_index = 1 if first_cell_text == "场次" else 0
                    
                    # 处理数据行
                    for row in rows[start_index:]:
                        try:
                            match_data = self._extract_bqc_match_info(row, expect_period, deadline_time)
                            if match_data:
                                matches_data.append(match_data)
                        except Exception as e:
                            logger.error(f"解析半全场比赛行失败: {e}")
                            continue

            logger.info(f"解析半全场页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析半全场页面失败: {e}")

        return matches_data

    def _extract_bqc_match_info(self, row, expect_period, deadline_time=None):
        """提取半全场比赛信息"""
        try:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4:
                return None

            # 提取基本信息
            match_number = int(cells[0].get_text(strip=True)) if cells[0].get_text(strip=True).isdigit() else None
            league_name = cells[1].get_text(strip=True)
            match_time_text = cells[2].get_text(strip=True)

            if not match_number:
                return None

            # 解析比赛时间
            match_time = self._extract_bqc_match_time(match_time_text)

            # 从HTML结构中提取队伍名称
            home_team, away_team = self._extract_bqc_teams_from_html(cells[3])

            return {
                'expect_period': expect_period,
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'deadline_time': deadline_time
            }

        except Exception as e:
            logger.error(f"提取半全场比赛信息失败: {e}")
            return None

    def _extract_bqc_match_time(self, time_text):
        """提取半全场比赛时间"""
        try:
            # 格式如 "09-26 00:45"
            time_match = re.search(r'(\d{2}-\d{2})\s+(\d{2}:\d{2})', time_text)
            if time_match:
                month_day = time_match.group(1)
                time_str = time_match.group(2)
                
                # 假设是当前年份
                current_year = datetime.now().year
                full_time_str = f"{current_year}-{month_day} {time_str}"
                
                return datetime.strptime(full_time_str, "%Y-%m-%d %H:%M")
            
            return datetime.now()
            
        except Exception as e:
            logger.error(f"解析半全场比赛时间失败: {e}")
            return datetime.now()

    def _extract_bqc_teams_from_html(self, team_cell):
        """从HTML结构中提取半全场队伍名称"""
        try:
            # 查找队伍名称链接
            home_team_span = team_cell.find('span', class_='team-l')
            away_team_span = team_cell.find('span', class_='team-r')
            
            home_team = None
            away_team = None
            
            if home_team_span:
                home_team_link = home_team_span.find('a', class_='team-l')
                if home_team_link:
                    home_team = home_team_link.get_text(strip=True)
            
            if away_team_span:
                away_team_link = away_team_span.find('a', class_='team-r')
                if away_team_link:
                    away_team = away_team_link.get_text(strip=True)
            
            if home_team and away_team:
                logger.info(f"成功提取半全场队伍: {home_team} vs {away_team}")
                return home_team, away_team
            else:
                logger.warning(f"半全场队伍信息不完整: 主队={home_team}, 客队={away_team}")
                # 回退到文本解析
                teams_text = team_cell.get_text(strip=True)
                return self._extract_bqc_teams_from_text(teams_text)
                
        except Exception as e:
            logger.error(f"从HTML提取半全场队伍信息失败: {e}")
            # 回退到文本解析
            teams_text = team_cell.get_text(strip=True)
            return self._extract_bqc_teams_from_text(teams_text)

    def _extract_bqc_teams_from_text(self, teams_text):
        """从文本中提取半全场队伍名称"""
        try:
            # 格式如 "[0]前进鹰VS布加勒[0]"
            # 移除排名信息
            clean_text = re.sub(r'\[[\d]+\]', '', teams_text)
            
            # 分割队伍名称
            if 'vs' in clean_text.lower():
                teams = clean_text.split('vs')
            elif 'VS' in clean_text:
                teams = clean_text.split('VS')
            else:
                # 按空格分割
                teams = clean_text.split()
                if len(teams) >= 2:
                    home_team = teams[0].strip()
                    away_team = teams[-1].strip()
                else:
                    home_team = "主队"
                    away_team = "客队"
                return home_team, away_team

            if len(teams) >= 2:
                home_team = teams[0].strip()
                away_team = teams[1].strip()
            else:
                home_team = "主队"
                away_team = "客队"

            return home_team, away_team

        except Exception as e:
            logger.error(f"从文本提取半全场队伍名称失败: {e}")
            return "主队", "客队"

    def _process_bqc_match_data(self, match_data):
        """处理半全场比赛数据"""
        try:
            from .models import BqcMatch
            from django.db import transaction
            
            with transaction.atomic():
                # 创建或更新比赛记录
                match, created = BqcMatch.objects.get_or_create(
                    expect_period=match_data['expect_period'],
                    match_number=match_data['match_number'],
                    defaults={
                        'league_name': match_data['league_name'],
                        'home_team': match_data['home_team'],
                        'away_team': match_data['away_team'],
                        'match_time': match_data['match_time'],
                        'match_date': match_data['match_time'].date(),
                        'status': 'upcoming'
                    }
                )
                
                # 如果记录已存在，更新队伍名称和其他信息
                if not created:
                    match.league_name = match_data['league_name']
                    match.home_team = match_data['home_team']
                    match.away_team = match_data['away_team']
                    match.match_time = match_data['match_time']
                    match.match_date = match_data['match_time'].date()
                    match.save()
                    logger.info(f"更新半全场比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                else:
                    logger.info(f"创建半全场比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                
                return match
                
        except Exception as e:
            logger.error(f"处理半全场比赛数据失败: {e}")
            return None
    
    def scrape_jczq_data(self, date=None):
        """爬取竞彩足球数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='jczq',
            status='running',
            started_at=timezone.now()
        )

        try:
            logger.info(f"开始爬取竞彩足球数据，日期: {date}")

            # 构建URL
            url = self.jczq_url
            if date:
                url = f"{url}?date={date}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析比赛数据
            matches_data = self._parse_jczq_page(soup, date)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_jczq_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理竞彩足球比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()

            logger.info(f"竞彩足球爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'date': date,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"竞彩足球爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()

            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }

    def _parse_jczq_page(self, soup, date=None):
        """解析竞彩足球页面"""
        matches_data = []

        try:
            # 查找比赛表格
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 1:  # 有数据行
                    # 检查第一行是否是表头
                    first_row_cells = rows[0].find_all(['td', 'th'])
                    first_cell_text = first_row_cells[0].get_text(strip=True) if first_row_cells else ""
                    
                    # 如果第一行第一列是"编号"，则跳过第一行（表头）
                    start_index = 1 if first_cell_text == "编号" else 0
                    
                    # 处理数据行
                    for row in rows[start_index:]:
                        try:
                            match_data = self._extract_jczq_match_info(row, date)
                            if match_data:
                                # 提取复杂赔率（包括基本赔率和让球赔率）
                                complex_odds = self._extract_jczq_complex_odds(soup, match_data['match_number'])
                                if complex_odds:
                                    match_data.update(complex_odds)
                                matches_data.append(match_data)
                        except Exception as e:
                            logger.error(f"解析竞彩足球比赛行失败: {e}")
                            continue

            logger.info(f"解析竞彩足球页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析竞彩足球页面失败: {e}")

        return matches_data

    def _extract_jczq_match_info(self, row, date=None):
        """提取竞彩足球比赛信息"""
        try:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4:
                return None

            # 提取基本信息
            match_number = cells[0].get_text(strip=True)
            league_name = cells[1].get_text(strip=True)
            match_time_text = cells[2].get_text(strip=True)

            if not match_number or not match_number.startswith(('周一', '周二', '周三', '周四', '周五', '周六', '周日')):
                return None

            # 解析比赛时间
            match_time = self._extract_jczq_match_time(match_time_text)

            # 从HTML结构中提取队伍名称
            home_team, away_team = self._extract_jczq_teams_from_html(cells[3])

            # 提取让球数
            handicap = None
            if len(cells) > 4:
                handicap_text = cells[4].get_text(strip=True)
                handicap = self._parse_jczq_handicap(handicap_text)

            # 提取基本赔率
            odds = self._extract_jczq_odds(cells)

            return {
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'match_date': match_time.date() if match_time else None,
                'handicap': handicap,
                'win_odds': odds.get('win'),
                'draw_odds': odds.get('draw'),
                'lose_odds': odds.get('lose'),
                'handicap_win_odds': odds.get('handicap_win'),
                'handicap_draw_odds': odds.get('handicap_draw'),
                'handicap_lose_odds': odds.get('handicap_lose')
            }

        except Exception as e:
            logger.error(f"提取竞彩足球比赛信息失败: {e}")
            return None

    def _extract_jczq_match_time(self, time_text):
        """提取竞彩足球比赛时间"""
        try:
            # 格式如 "09-23 17:00"
            time_match = re.search(r'(\d{2}-\d{2})\s+(\d{2}:\d{2})', time_text)
            if time_match:
                month_day = time_match.group(1)
                time_str = time_match.group(2)
                
                # 假设是当前年份
                current_year = datetime.now().year
                full_time_str = f"{current_year}-{month_day} {time_str}"
                
                return datetime.strptime(full_time_str, "%Y-%m-%d %H:%M")
            
            return datetime.now()
            
        except Exception as e:
            logger.error(f"解析竞彩足球比赛时间失败: {e}")
            return datetime.now()

    def _extract_jczq_teams_from_html(self, team_cell):
        """从HTML结构中提取竞彩足球队伍名称"""
        try:
            # 查找队伍名称链接
            home_team_span = team_cell.find('span', class_='team-l')
            away_team_span = team_cell.find('span', class_='team-r')
            
            home_team = None
            away_team = None
            
            if home_team_span:
                home_team_link = home_team_span.find('a', class_='team-l')
                if home_team_link:
                    home_team = home_team_link.get_text(strip=True)
            
            if away_team_span:
                away_team_link = away_team_span.find('a', class_='team-r')
                if away_team_link:
                    away_team = away_team_link.get_text(strip=True)
            
            if home_team and away_team:
                logger.info(f"成功提取竞彩足球队伍: {home_team} vs {away_team}")
                return home_team, away_team
            else:
                logger.warning(f"竞彩足球队伍信息不完整: 主队={home_team}, 客队={away_team}")
                # 回退到文本解析
                teams_text = team_cell.get_text(strip=True)
                return self._extract_jczq_teams_from_text(teams_text)
                
        except Exception as e:
            logger.error(f"从HTML提取竞彩足球队伍信息失败: {e}")
            # 回退到文本解析
            teams_text = team_cell.get_text(strip=True)
            return self._extract_jczq_teams_from_text(teams_text)

    def _extract_jczq_teams_from_text(self, teams_text):
        """从文本中提取竞彩足球队伍名称"""
        try:
            # 格式如 "[1]鹿岛鹿角VS大阪樱花[9]"
            # 移除排名信息
            clean_text = re.sub(r'\[[\d]+\]', '', teams_text)
            
            # 分割队伍名称
            if 'vs' in clean_text.lower():
                teams = clean_text.split('vs')
            elif 'VS' in clean_text:
                teams = clean_text.split('VS')
            else:
                # 按空格分割
                teams = clean_text.split()
                if len(teams) >= 2:
                    home_team = teams[0].strip()
                    away_team = teams[-1].strip()
                else:
                    home_team = "主队"
                    away_team = "客队"
                return home_team, away_team

            if len(teams) >= 2:
                home_team = teams[0].strip()
                away_team = teams[1].strip()
            else:
                home_team = "主队"
                away_team = "客队"

            return home_team, away_team

        except Exception as e:
            logger.error(f"从文本提取竞彩足球队伍名称失败: {e}")
            return "主队", "客队"

    def _parse_jczq_handicap(self, handicap_text):
        """解析竞彩足球让球数"""
        try:
            if handicap_text and handicap_text != "未开售":
                return handicap_text
            return None
        except Exception as e:
            logger.error(f"解析竞彩足球让球数失败: {e}")
            return None

    def _extract_jczq_odds(self, cells):
        """提取竞彩足球赔率"""
        try:
            odds = {}
            if len(cells) > 5:
                odds_text = cells[5].get_text(strip=True)
                # 解析基本赔率格式如 "1.663.614.00"
                odds_match = re.search(r'(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)', odds_text)
                if odds_match:
                    odds['win'] = float(odds_match.group(1))
                    odds['draw'] = float(odds_match.group(2))
                    odds['lose'] = float(odds_match.group(3))
            return odds
        except Exception as e:
            logger.error(f"提取竞彩足球赔率失败: {e}")
            return {}

    def _extract_jczq_complex_odds(self, soup, match_number):
        """提取竞彩足球复杂赔率（半全场、比分、进球数）"""
        try:
            odds_data = {
                'half_full_odds': {},
                'score_odds': {},
                'total_goals_odds': {}
            }
            
            # 查找包含该比赛编号的表格行
            tables = soup.find_all('table', class_='bet-tb')
            
            for table in tables:
                rows = table.find_all('tr')
                for i, row in enumerate(rows):
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        first_cell_text = cells[0].get_text(strip=True)
                        
                        # 检查是否是目标比赛的行
                        if match_number in first_cell_text:
                            logger.info(f"找到比赛 {match_number} 的行，开始提取赔率数据")
                            
                            # 从该行中提取基本赔率
                            basic_odds = self._extract_basic_odds_from_row(row)
                            if basic_odds:
                                odds_data.update(basic_odds)
                            
                            # 使用优化的比分赔率解析
                            score_odds = self._extract_enhanced_score_odds_from_row(row)
                            if score_odds:
                                odds_data['score_odds'] = score_odds
                                logger.info(f"提取到比分赔率: {len(score_odds)}个")
                            break
            
            # 查找复杂赔率链接
            complex_odds_links = self._find_complex_odds_links(soup)
            if complex_odds_links:
                logger.info(f"找到复杂赔率链接: {complex_odds_links}")
                
                # 从各个复杂赔率页面提取数据
                for odds_type, link in complex_odds_links.items():
                    if link.startswith('//'):
                        link = 'https:' + link
                    elif link.startswith('/'):
                        link = 'https://trade.500.com' + link
                    elif link.startswith('?'):
                        link = 'https://trade.500.com/jczq/' + link
                    
                    logger.info(f"访问 {odds_type} 赔率页面: {link}")
                    complex_odds = self._get_complex_odds_from_page(link, odds_type, match_number)
                    if complex_odds:
                        odds_data.update(complex_odds)
            
            return odds_data
            
        except Exception as e:
            logger.error(f"提取竞彩足球复杂赔率失败: {e}")
            return {'half_full_odds': {}, 'score_odds': {}, 'total_goals_odds': {}}

    def _extract_basic_odds_from_row(self, row):
        """从比赛行中提取基本赔率"""
        try:
            odds_data = {}
            
            # 查找第5列（赔率列）
            cells = row.find_all(['td', 'th'])
            if len(cells) >= 6:
                odds_cell = cells[5]  # 第6列（索引5）是赔率列
                odds_text = odds_cell.get_text(strip=True)
                logger.info(f"赔率列文本: {odds_text}")
                
                # 解析基本赔率（胜平负+让球胜平负）
                # 格式通常是：1.663.614.003.253.251.95
                odds_pattern = r'(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)(\d+\.\d+)'
                match = re.match(odds_pattern, odds_text)
                
                if match:
                    # 前3个是胜平负赔率，后3个是让球胜平负赔率
                    win_odds, draw_odds, lose_odds, handicap_win_odds, handicap_draw_odds, handicap_lose_odds = match.groups()
                    
                    odds_data['win_odds'] = float(win_odds)
                    odds_data['draw_odds'] = float(draw_odds)
                    odds_data['lose_odds'] = float(lose_odds)
                    odds_data['handicap_win_odds'] = float(handicap_win_odds)
                    odds_data['handicap_draw_odds'] = float(handicap_draw_odds)
                    odds_data['handicap_lose_odds'] = float(handicap_lose_odds)
                    
                    logger.info(f"提取到基本赔率: 胜={win_odds}, 平={draw_odds}, 负={lose_odds}")
                    logger.info(f"提取到让球赔率: 让胜={handicap_win_odds}, 让平={handicap_draw_odds}, 让负={handicap_lose_odds}")
            
            return odds_data
            
        except Exception as e:
            logger.error(f"从比赛行提取基本赔率失败: {e}")
            return {}
    
    def _extract_enhanced_score_odds_from_row(self, row):
        """从比赛行中提取优化的比分赔率"""
        try:
            score_odds = {}
            cells = row.find_all(['td', 'th'])
            
            # 从第4个单元格开始查找比分赔率
            for i in range(4, min(len(cells), 20)):
                cell_text = cells[i].get_text(strip=True)
                
                # 查找比分赔率模式
                if ':' in cell_text and re.search(r'\d+\.\d+', cell_text):
                    # 使用优化的解析方法
                    parsed_odds = self._parse_enhanced_score_odds(cell_text)
                    if parsed_odds:
                        score_odds.update(parsed_odds)
                        break
            
            return score_odds
            
        except Exception as e:
            logger.error(f"从比赛行提取优化比分赔率失败: {e}")
            return {}
    
    def _parse_enhanced_score_odds(self, cell_text):
        """优化的比分赔率解析"""
        score_odds = {}
        
        try:
            logger.info(f"解析比分赔率文本: {cell_text[:100]}...")
            
            # 方法1: 处理标准格式 "1:0 10.50"
            pattern1 = r'(\d+):(\d+)\s+(\d+\.\d+)'
            matches1 = re.findall(pattern1, cell_text)
            
            for home, away, odds in matches1:
                try:
                    score = f"{home}:{away}"
                    odds_value = float(odds)
                    
                    if self._is_valid_score(score) and 1.0 <= odds_value <= 1000.0:
                        score_odds[score] = odds_value
                        logger.info(f"标准格式找到: {score} = {odds_value}")
                except ValueError:
                    continue
            
            # 方法2: 处理连续格式并修复比分格式
            if not score_odds:
                score_odds = self._parse_continuous_format_enhanced(cell_text)
            
            # 方法3: 处理混合格式
            if not score_odds:
                score_odds = self._parse_mixed_format_enhanced(cell_text)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"解析优化比分赔率失败: {e}")
            return {}
    
    def _parse_continuous_format_enhanced(self, cell_text):
        """解析连续格式并修复比分格式"""
        score_odds = {}
        
        try:
            # 处理连续格式如 "1:010.502:09.502:16.75"
            # 使用更精确的正则表达式
            pattern = r'(\d+):(\d+)(\d+\.\d+)'
            matches = re.findall(pattern, cell_text)
            
            for home, away, odds in matches:
                try:
                    # 修复比分格式
                    score = self._fix_score_format_enhanced(home, away)
                    odds_value = float(odds)
                    
                    # 验证比分格式
                    if self._is_valid_score(score) and 1.0 <= odds_value <= 1000.0:
                        score_odds[score] = odds_value
                        logger.info(f"连续格式找到: {score} = {odds_value}")
                except ValueError:
                    continue
            
            return score_odds
            
        except Exception as e:
            logger.error(f"解析连续格式失败: {e}")
            return {}
    
    def _parse_mixed_format_enhanced(self, cell_text):
        """解析混合格式并修复比分格式"""
        score_odds = {}
        
        try:
            # 处理混合格式，包含"胜其它"、"平其它"、"负其它"等
            # 先提取所有比分和赔率对
            score_pattern = r'(\d+:\d+)'
            odds_pattern = r'(\d+\.\d+)'
            
            scores = re.findall(score_pattern, cell_text)
            odds_list = re.findall(odds_pattern, cell_text)
            
            # 尝试匹配比分和赔率
            for i, score in enumerate(scores):
                if i < len(odds_list):
                    try:
                        # 修复比分格式
                        fixed_score = self._fix_score_string_enhanced(score)
                        odds_value = float(odds_list[i])
                        
                        if self._is_valid_score(fixed_score) and 1.0 <= odds_value <= 1000.0:
                            score_odds[fixed_score] = odds_value
                            logger.info(f"混合格式找到: {fixed_score} = {odds_value}")
                    except ValueError:
                        continue
            
            # 处理特殊格式如"胜其它"、"平其它"、"负其它"
            special_odds = self._parse_special_odds_enhanced(cell_text)
            score_odds.update(special_odds)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"解析混合格式失败: {e}")
            return {}
    
    def _fix_score_format_enhanced(self, home, away):
        """修复比分格式"""
        try:
            # 处理如 "000", "003", "004" 等格式
            home_score = int(home)
            away_score = int(away)
            
            # 如果比分超过10，可能是格式错误，需要重新解析
            if home_score > 10 or away_score > 10:
                # 尝试从原始字符串中提取正确的比分
                return self._extract_correct_score_enhanced(home, away)
            
            return f"{home_score}:{away_score}"
            
        except ValueError:
            return f"{home}:{away}"
    
    def _fix_score_string_enhanced(self, score):
        """修复比分字符串"""
        try:
            if ':' not in score:
                return score
            
            parts = score.split(':')
            if len(parts) != 2:
                return score
            
            home = parts[0]
            away = parts[1]
            
            # 处理前导零
            home_score = int(home)
            away_score = int(away)
            
            return f"{home_score}:{away_score}"
            
        except ValueError:
            return score
    
    def _extract_correct_score_enhanced(self, home, away):
        """从错误格式中提取正确比分"""
        try:
            # 处理如 "000" -> "0", "003" -> "3", "004" -> "4"
            home_score = int(home)
            away_score = int(away)
            
            # 如果比分超过10，尝试从字符串中提取
            if home_score > 10:
                # 查找最后一个数字
                home_digits = re.findall(r'\d', home)
                if home_digits:
                    home_score = int(home_digits[-1])
            
            if away_score > 10:
                # 查找最后一个数字
                away_digits = re.findall(r'\d', away)
                if away_digits:
                    away_score = int(away_digits[-1])
            
            return f"{home_score}:{away_score}"
            
        except ValueError:
            return f"{home}:{away}"
    
    def _parse_special_odds_enhanced(self, cell_text):
        """解析特殊赔率"""
        special_odds = {}
        
        try:
            # 处理"胜其它"、"平其它"、"负其它"等特殊赔率
            special_patterns = [
                (r'胜其它(\d+\.\d+)', '胜其它'),
                (r'平其它(\d+\.\d+)', '平其它'),
                (r'负其它(\d+\.\d+)', '负其它')
            ]
            
            for pattern, key in special_patterns:
                matches = re.findall(pattern, cell_text)
                for odds in matches:
                    try:
                        odds_value = float(odds)
                        if 1.0 <= odds_value <= 1000.0:
                            special_odds[key] = odds_value
                            logger.info(f"特殊赔率找到: {key} = {odds_value}")
                    except ValueError:
                        continue
            
            return special_odds
            
        except Exception as e:
            logger.error(f"解析特殊赔率失败: {e}")
            return {}
    
    def _is_valid_score(self, score):
        """验证比分格式"""
        try:
            if ':' not in score:
                return False
            
            parts = score.split(':')
            if len(parts) != 2:
                return False
            
            home_score = int(parts[0])
            away_score = int(parts[1])
            
            # 允许0-10的比分
            if 0 <= home_score <= 10 and 0 <= away_score <= 10:
                return True
            
            return False
            
        except ValueError:
            return False
    
    def _find_complex_odds_links(self, soup):
        """查找复杂赔率链接"""
        try:
            complex_odds_links = {}
            
            # 查找所有链接
            links = soup.find_all('a', href=True)
            
            for link in links:
                text = link.get_text(strip=True)
                href = link.get('href', '')
                
                # 查找比分赔率链接
                if text == '比分' and 'playid=271' in href:
                    complex_odds_links['score'] = href
                
                # 查找进球数赔率链接
                elif text == '进球数' and 'playid=270' in href:
                    complex_odds_links['goals'] = href
                
                # 查找半全场赔率链接
                elif text == '半全场' and 'playid=272' in href:
                    complex_odds_links['half_full'] = href
            
            return complex_odds_links
            
        except Exception as e:
            logger.error(f"查找复杂赔率链接失败: {e}")
            return {}
    
    def _get_complex_odds_from_page(self, page_url, odds_type, match_number):
        """从复杂赔率页面获取赔率数据"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(page_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            odds_data = {}
            
            if odds_type == 'half_full':
                # 提取半全场赔率
                half_full_odds = self._extract_half_full_odds_from_page(soup, match_number)
                if half_full_odds:
                    odds_data['half_full_odds'] = half_full_odds
            
            elif odds_type == 'score':
                # 提取比分赔率
                score_odds = self._extract_score_odds_from_page(soup, match_number)
                if score_odds:
                    odds_data['score_odds'] = score_odds
            
            elif odds_type == 'goals':
                # 提取进球数赔率
                goals_odds = self._extract_goals_odds_from_page(soup, match_number)
                if goals_odds:
                    odds_data['total_goals_odds'] = goals_odds
            
            return odds_data
            
        except Exception as e:
            logger.error(f"从{odds_type}页面获取复杂赔率失败: {e}")
            return {}

    def _extract_half_full_odds_from_page(self, soup, match_number):
        """从半全场赔率页面提取数据"""
        try:
            half_full_odds = {}
            
            # 查找包含比赛信息的表格
            tables = soup.find_all('table', class_='bet-tb')
            
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        first_cell_text = cells[0].get_text(strip=True)
                        
                        # 检查是否是目标比赛的行
                        if match_number in first_cell_text:
                            logger.info(f"找到比赛 {match_number} 的半全场赔率行")
                            
                            # 从该行中提取半全场赔率
                            row_text = row.get_text(strip=True)
                            
                            # 移除比赛编号，只保留赔率部分
                            odds_text = row_text.replace(match_number, '').strip()
                            
                            # 解析半全场赔率
                            half_full_odds = self._parse_half_full_odds_from_text(odds_text)
                            return half_full_odds
            
            logger.warning(f"未找到比赛 {match_number} 的半全场赔率数据")
            return {}
            
        except Exception as e:
            logger.error(f"从半全场赔率页面提取数据失败: {e}")
            return {}
    
    def _parse_half_full_odds_from_text(self, odds_text):
        """从文本中解析半全场赔率"""
        try:
            half_full_odds = {}
            
            # 半全场赔率格式：2.4515.0032.004.306.309.7520.0015.007.25
            # 这是9个赔率值，对应9种半全场组合
            half_full_combinations = ['胜胜', '胜平', '胜负', '平胜', '平平', '平负', '负胜', '负平', '负负']
            
            # 使用正则表达式匹配所有赔率
            odds_pattern = r'(\d+\.\d+)'
            odds_matches = re.findall(odds_pattern, odds_text)
            
            # 将赔率与组合对应
            for i, odds in enumerate(odds_matches[:9]):  # 只取前9个赔率
                if i < len(half_full_combinations):
                    half_full_odds[half_full_combinations[i]] = float(odds)
            
            return half_full_odds
            
        except Exception as e:
            logger.error(f"解析半全场赔率文本失败: {e}")
            return {}
    
    def _extract_score_odds_from_page(self, soup, match_number):
        """从比分赔率页面提取指定比赛的比分赔率数据"""
        try:
            score_odds = {}
            
            # 查找包含比赛信息的表格
            tables = soup.find_all('table', class_='bet-tb')
            
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        first_cell_text = cells[0].get_text(strip=True)
                        
                        # 检查是否是目标比赛的行
                        if match_number in first_cell_text:
                            logger.info(f"找到比赛 {match_number} 的比分赔率行")
                            
                            # 从该行中提取所有比分赔率
                            row_text = row.get_text(strip=True)
                            
                            # 移除比赛编号，只保留赔率部分
                            # 例如：周二0011:07.252:08.75... -> 1:07.252:08.75...
                            odds_text = row_text.replace(match_number, '').strip()
                            
                            # 解析比分赔率
                            score_odds = self._parse_score_odds_from_text(odds_text)
                            return score_odds
            
            logger.warning(f"未找到比赛 {match_number} 的比分赔率数据")
            return {}
            
        except Exception as e:
            logger.error(f"从比分赔率页面提取数据失败: {e}")
            return {}
    
    def _parse_score_odds_from_text(self, odds_text):
        """从文本中解析比分赔率"""
        try:
            score_odds = {}
            
            # 只提取第一个比赛的赔率数据，避免混合多个比赛的数据
            # 找到第一个"胜其它"的位置，这标志着第一个比赛赔率数据的结束
            first_other_pos = odds_text.find('胜其它')
            if first_other_pos != -1:
                # 找到第二个比赛编号的位置（如"周二002"）
                second_match_pos = odds_text.find('周二002', first_other_pos)
                if second_match_pos != -1:
                    # 只取第一个比赛的赔率数据
                    first_match_odds = odds_text[:second_match_pos]
                else:
                    # 如果没有找到第二个比赛，取到"负其它"之后
                    last_other_pos = odds_text.find('负其它')
                    if last_other_pos != -1:
                        first_match_odds = odds_text[:last_other_pos + 10]  # 包含"负其它XX.XX"
                    else:
                        first_match_odds = odds_text
            else:
                first_match_odds = odds_text
            
            logger.info(f"提取第一个比赛的赔率文本长度: {len(first_match_odds)}")
            
            # 使用更精确的解析方法
            # 首先解析其它比分格式：胜其它38.00平其它250.00负其它100.00
            other_pattern = r'(胜其它|平其它|负其它)(\d+\.\d+)'
            other_matches = re.findall(other_pattern, first_match_odds)
            
            for other_type, odds in other_matches:
                score_odds[other_type] = float(odds)
            
            # 然后解析标准比分赔率
            # 使用手动解析方法，逐步解析连续的比分赔率
            # 比分赔率格式：1:07.252:08.753:015.00...
            # 正确的解析应该是：1:0=7.25, 2:0=8.75, 3:0=15.00
            
            # 手动解析连续的比分赔率文本
            # 例如：1:07.252:08.753:015.00
            # 需要逐步解析：1:0=7.25, 2:0=8.75, 3:0=15.00
            
            # 查找所有比分赔率模式
            # 使用更精确的正则表达式，匹配连续的比分赔率
            # 匹配模式：数字:数字数字.数字数字数字:数字数字.数字数字...
            # 例如：1:07.252:08.753:015.00
            # 修复：避免匹配到 000:01 这样的格式，应该匹配 0:0
            
            # 首先尝试匹配标准格式：数字:数字数字.数字
            # 例如：1:07.25, 2:08.75, 3:015.00
            # 修复：使用更精确的正则表达式，避免匹配到 000:01
            # 新的正则表达式：匹配 0:011.00 这样的格式
            score_pattern = r'(\d+):(\d+)(\d+\.\d+)(?=\d+:\d+\d+\.\d+|胜其它|平其它|负其它|$)'
            matches = re.findall(score_pattern, first_match_odds)
            
            # 如果标准匹配没有找到足够的比分，尝试匹配特殊格式
            # 例如：0:011.00 这种格式
            if len(matches) < 20:  # 如果比分数量不足，尝试其他格式
                logger.info("尝试匹配特殊格式的比分赔率...")
                
                # 匹配 0:011.00 这种格式
                special_pattern = r'(\d+):(\d+)(\d+\.\d+)(?=\d+:\d+\d+\.\d+|胜其它|平其它|负其它|$)'
                special_matches = re.findall(special_pattern, first_match_odds)
                
                # 合并两种匹配结果
                matches.extend(special_matches)
            
            logger.info(f"找到 {len(matches)} 个比分赔率匹配")
            
            for match in matches:
                home_score = match[0]
                away_score_part = match[1]
                odds_part = match[2]
                
                # 正确分离客队得分和赔率
                # 例如：3:015.00 -> 客队得分=0, 赔率=15.00
                # 例如：1:07.25 -> 客队得分=0, 赔率=7.25
                # 例如：0:011.00 -> 客队得分=0, 赔率=11.00
                if len(away_score_part) > 1:
                    # 客队得分是第一个字符，赔率是剩余部分
                    away_score = away_score_part[0]
                    actual_odds = away_score_part[1:] + odds_part
                else:
                    # 客队得分只有一位，赔率就是后面的部分
                    away_score = away_score_part
                    actual_odds = odds_part
                
                # 验证比分是否有效（主队和客队得分都应该是0-5之间的数字）
                if home_score.isdigit() and away_score.isdigit():
                    home_score_int = int(home_score)
                    away_score_int = int(away_score)
                    
                    # 只接受0-5之间的有效比分
                    # 特殊处理：将 000 转换为 0
                    if home_score_int == 0:
                        normalized_home_score = "0"
                    else:
                        normalized_home_score = str(home_score_int)
                    
                    if (0 <= home_score_int <= 5 and 0 <= away_score_int <= 5 and 
                        len(normalized_home_score) == 1 and len(away_score) == 1):
                        score = f"{normalized_home_score}:{away_score}"
                        # 确保赔率格式正确（小数点后2位）
                        try:
                            odds_value = float(actual_odds)
                            # 四舍五入到小数点后2位
                            odds_value = round(odds_value, 2)
                            
                            # 验证赔率是否合理（1.0 到 1000.0 之间）
                            if 1.0 <= odds_value <= 1000.0:
                                score_odds[score] = odds_value
                                logger.debug(f"添加有效比分: {score} = {odds_value}")
                            else:
                                logger.debug(f"跳过不合理赔率: {score} = {odds_value}")
                        except ValueError:
                            logger.debug(f"跳过无效赔率: {actual_odds}")
                    else:
                        logger.debug(f"跳过无效比分: {normalized_home_score}:{away_score}")
                else:
                    logger.debug(f"跳过非数字比分: {home_score}:{away_score}")
            
            # 如果标准匹配没有找到足够的比分，尝试匹配特殊格式
            # 例如：0:011.00 这种格式
            if len(score_odds) < 20:  # 如果比分数量不足，尝试其他格式
                logger.info("尝试匹配特殊格式的比分赔率...")
                
                # 匹配 0:011.00 这种格式
                special_pattern = r'(\d+):(\d+)(\d+\.\d+)(?=\d+:\d+\d+\.\d+|胜其它|平其它|负其它|$)'
                special_matches = re.findall(special_pattern, first_match_odds)
                
                for match in special_matches:
                    home_score = match[0]
                    away_score_part = match[1]
                    odds_part = match[2]
                    
                    # 处理特殊格式：0:011.00 -> 0:0, 11.00
                    if len(away_score_part) >= 2 and away_score_part[0] == '0':
                        away_score = '0'
                        actual_odds = away_score_part[1:] + odds_part
                        
                        # 验证比分是否有效
                        if home_score.isdigit() and away_score.isdigit():
                            home_score_int = int(home_score)
                            away_score_int = int(away_score)
                            
                            if (0 <= home_score_int <= 5 and 0 <= away_score_int <= 5 and 
                                len(home_score) == 1 and len(away_score) == 1):
                                score = f"{home_score}:{away_score}"
                                
                                # 避免重复添加
                                if score not in score_odds:
                                    try:
                                        odds_value = float(actual_odds)
                                        odds_value = round(odds_value, 2)
                                        
                                        if 1.0 <= odds_value <= 1000.0:
                                            score_odds[score] = odds_value
                                            logger.debug(f"添加特殊格式比分: {score} = {odds_value}")
                                    except ValueError:
                                        logger.debug(f"跳过无效特殊格式赔率: {actual_odds}")
            
            logger.info(f"解析到 {len(score_odds)} 个比分赔率")
            return score_odds
            
        except Exception as e:
            logger.error(f"解析比分赔率文本失败: {e}")
            return {}
    
    def _extract_goals_odds_from_page(self, soup, match_number):
        """从进球数赔率页面提取数据"""
        try:
            goals_odds = {}
            
            # 查找包含比赛信息的表格
            tables = soup.find_all('table', class_='bet-tb')
            
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        first_cell_text = cells[0].get_text(strip=True)
                        
                        # 检查是否是目标比赛的行
                        if match_number in first_cell_text:
                            logger.info(f"找到比赛 {match_number} 的进球数赔率行")
                            
                            # 从该行中提取进球数赔率
                            row_text = row.get_text(strip=True)
                            
                            # 移除比赛编号，只保留赔率部分
                            odds_text = row_text.replace(match_number, '').strip()
                            
                            # 解析进球数赔率
                            goals_odds = self._parse_goals_odds_from_text(odds_text)
                            return goals_odds
            
            logger.warning(f"未找到比赛 {match_number} 的进球数赔率数据")
            return {}
            
        except Exception as e:
            logger.error(f"从进球数赔率页面提取数据失败: {e}")
            return {}
    
    def _parse_goals_odds_from_text(self, odds_text):
        """从文本中解析进球数赔率"""
        try:
            goals_odds = {}
            
            # 进球数赔率格式：13.005.753.803.704.258.2514.5023.00
            # 这是8个赔率值，对应0球到6球和7+球
            goals_labels = ['0', '1', '2', '3', '4', '5', '6', '7+']
            
            # 使用正则表达式匹配所有赔率
            odds_pattern = r'(\d+\.\d+)'
            odds_matches = re.findall(odds_pattern, odds_text)
            
            # 将赔率与进球数对应
            for i, odds in enumerate(odds_matches[:8]):  # 只取前8个赔率
                if i < len(goals_labels):
                    goals_odds[goals_labels[i]] = float(odds)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"解析进球数赔率文本失败: {e}")
            return {}
    
    def _extract_score_odds_from_analysis(self, soup):
        """从分析页面提取比分赔率"""
        try:
            score_odds = {}
            
            # 查找比分赔率表格
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        first_cell = cells[0].get_text(strip=True)
                        if '比分' in first_cell:
                            # 查找比分赔率数据
                            for i in range(1, len(cells)):
                                cell_text = cells[i].get_text(strip=True)
                                # 解析比分赔率格式：1:0 7.25
                                score_pattern = r'(\d+:\d+)\s*(\d+\.\d+)'
                                matches = re.findall(score_pattern, cell_text)
                                for score, odds in matches:
                                    score_odds[score] = float(odds)
                                
                                # 解析其它比分
                                other_pattern = r'(胜其它|平其它|负其它)\s*(\d+\.\d+)'
                                other_matches = re.findall(other_pattern, cell_text)
                                for other_type, odds in other_matches:
                                    score_odds[other_type] = float(odds)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"从分析页面提取比分赔率失败: {e}")
            return {}
    
    def _extract_goals_odds_from_analysis(self, soup):
        """从分析页面提取进球数赔率"""
        try:
            goals_odds = {}
            
            # 查找进球数赔率表格
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        first_cell = cells[0].get_text(strip=True)
                        if '进球数' in first_cell or '总进球' in first_cell:
                            # 查找进球数赔率数据
                            for i in range(1, len(cells)):
                                cell_text = cells[i].get_text(strip=True)
                                # 解析进球数赔率格式：0球 11.00
                                goals_pattern = r'(\d+)球\s*(\d+\.\d+)'
                                matches = re.findall(goals_pattern, cell_text)
                                for goals, odds in matches:
                                    goals_odds[goals] = float(odds)
                                
                                # 解析7+格式
                                plus_pattern = r'(\d+)\+\s*(\d+\.\d+)'
                                plus_matches = re.findall(plus_pattern, cell_text)
                                for goals, odds in plus_matches:
                                    goals_odds[f"{goals}+"] = float(odds)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"从分析页面提取进球数赔率失败: {e}")
            return {}

    def _parse_half_full_odds_from_text(self, text):
        """从文本中解析半全场赔率"""
        try:
            half_full_odds = {}
            
            # 半全场赔率模式
            patterns = [
                (r'胜胜(\d+\.\d+)', '胜胜'),
                (r'胜平(\d+\.\d+)', '胜平'),
                (r'胜负(\d+\.\d+)', '胜负'),
                (r'平胜(\d+\.\d+)', '平胜'),
                (r'平平(\d+\.\d+)', '平平'),
                (r'平负(\d+\.\d+)', '平负'),
                (r'负胜(\d+\.\d+)', '负胜'),
                (r'负平(\d+\.\d+)', '负平'),
                (r'负负(\d+\.\d+)', '负负')
            ]
            
            for pattern, key in patterns:
                matches = re.findall(pattern, text)
                if matches:
                    half_full_odds[key] = float(matches[0])
            
            return half_full_odds
            
        except Exception as e:
            logger.error(f"从文本解析半全场赔率失败: {e}")
            return {}

    def _parse_score_odds_from_text(self, text):
        """从文本中解析比分赔率"""
        try:
            score_odds = {}
            
            # 比分赔率模式
            score_patterns = [
                r'(\d+:\d+)(\d+\.\d+)',  # 标准比分格式
                r'(\d+:\d+)\s+(\d+\.\d+)',  # 比分和赔率之间有空格
            ]
            
            for pattern in score_patterns:
                matches = re.findall(pattern, text)
                for score, odds in matches:
                    score_odds[score] = float(odds)
            
            # 解析其它比分
            other_matches = re.findall(r'(胜其它|平其它|负其它)(\d+\.\d+)', text)
            for other_type, odds in other_matches:
                score_odds[other_type] = float(odds)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"从文本解析比分赔率失败: {e}")
            return {}

    def _parse_goals_odds_from_text(self, text):
        """从文本中解析进球数赔率"""
        try:
            goals_odds = {}
            
            # 进球数赔率模式
            # 标准格式（数字 赔率）
            standard_matches = re.findall(r'(\d+)\s+(\d+\.\d+)', text)
            for goals, odds in standard_matches:
                if int(goals) <= 6:  # 0-6球
                    goals_odds[goals] = float(odds)
            
            # 紧凑格式（数字赔率，如013.00, 15.75等）
            compact_matches = re.findall(r'(\d)(\d+\.\d+)', text)
            for goals, odds in compact_matches:
                if int(goals) <= 6:  # 0-6球
                    goals_odds[goals] = float(odds)
            
            # 7+格式
            plus_matches = re.findall(r'(\d+)\+\s*(\d+\.\d+)', text)
            for goals, odds in plus_matches:
                goals_odds[f"{goals}+"] = float(odds)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"从文本解析进球数赔率失败: {e}")
            return {}

    def _get_match_detail_odds(self, row, match_number):
        """获取比赛的详细赔率页面"""
        try:
            # 从页面中查找所有详情链接
            detail_links = self._extract_detail_links_from_page()
            
            if not detail_links:
                logger.warning(f"页面中没有找到任何详情链接")
                return {}
            
            # 尝试访问第一个详情链接（通常包含所有比赛的详细赔率）
            detail_url = detail_links[0]
            if detail_url.startswith('//'):
                detail_url = f"https:{detail_url}"
            elif detail_url.startswith('/'):
                detail_url = f"https://trade.500.com{detail_url}"
            
            logger.info(f"获取比赛 {match_number} 详细赔率: {detail_url}")
            
            # 获取详细赔率页面
            response = self._make_request(detail_url)
            detail_soup = BeautifulSoup(response.content, 'html.parser')
            
            # 解析详细赔率
            return self._parse_detail_odds_page(detail_soup)
            
        except Exception as e:
            logger.error(f"获取比赛详细赔率失败: {e}")
            return {}

    def _extract_detail_links_from_page(self):
        """从页面中提取详情链接"""
        try:
            detail_links = []
            
            # 获取当前页面内容
            url = self.jczq_url
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 查找所有包含playid的链接
            all_links = soup.find_all('a')
            for link in all_links:
                href = link.get('href', '')
                if href and 'jczq' in href and 'playid' in href:
                    detail_links.append(href)
            
            # 去重
            detail_links = list(set(detail_links))
            logger.info(f"找到 {len(detail_links)} 个详情链接")
            
            # 优先使用playid=312，因为它包含最完整的赔率数据
            priority_links = [link for link in detail_links if 'playid=312' in link]
            if priority_links:
                logger.info(f"优先使用playid=312链接: {priority_links[0]}")
                return priority_links
            
            return detail_links
            
        except Exception as e:
            logger.error(f"提取详情链接失败: {e}")
            return []

    def _parse_detail_odds_page(self, soup):
        """解析详细赔率页面"""
        try:
            odds_data = {
                'half_full_odds': {},
                'score_odds': {},
                'total_goals_odds': {}
            }
            
            # 使用XPath定位元素
            from lxml import etree, html
            
            # 将BeautifulSoup转换为lxml格式
            page_content = str(soup)
            tree = html.fromstring(page_content)
            
            # 查找relativeContainer
            relative_container = tree.xpath('//*[@id="relativeContainer"]')
            if relative_container:
                logger.info("找到relativeContainer元素")
                
                # 查找所有表格
                tables = relative_container[0].xpath('.//table')
                logger.info(f"在relativeContainer中找到 {len(tables)} 个表格")
                
                for i, table in enumerate(tables):
                    logger.info(f"分析表格 {i+1}")
                    
                    # 查找表格中的所有行
                    rows = table.xpath('.//tr')
                    logger.info(f"表格 {i+1} 有 {len(rows)} 行")
                    
                    # 分析每一行
                    for j, row in enumerate(rows):
                        cells = row.xpath('.//td | .//th')
                        if cells:
                            cell_texts = [cell.text_content().strip() for cell in cells]
                            row_text = ' '.join(cell_texts)
                            
                            # 检查是否包含赔率信息
                            if any(keyword in row_text for keyword in ['比分', '半全场', '进球数', '胜胜', '胜平', '胜负']):
                                logger.info(f"表格 {i+1} 行 {j+1} 包含赔率信息: {row_text[:100]}...")
                                
                                # 解析半全场赔率
                                if any(keyword in row_text for keyword in ['胜胜', '胜平', '胜负', '平胜', '平平', '平负', '负胜', '负平', '负负']):
                                    half_full_odds = self._parse_half_full_odds_from_xpath(row)
                                    if half_full_odds:
                                        odds_data['half_full_odds'].update(half_full_odds)
                                
                                # 解析比分赔率
                                if '比分' in row_text or any(re.search(r'\d+:\d+', text) for text in cell_texts):
                                    score_odds = self._parse_score_odds_from_xpath(row)
                                    if score_odds:
                                        odds_data['score_odds'].update(score_odds)
                                
                                # 解析进球数赔率
                                if '进球数' in row_text or '球' in row_text:
                                    goals_odds = self._parse_goals_odds_from_xpath(row)
                                    if goals_odds:
                                        odds_data['total_goals_odds'].update(goals_odds)
            
            # 如果XPath方法没有找到数据，回退到原来的方法
            if not any(odds_data.values()):
                logger.info("XPath方法未找到数据，使用传统方法")
                
                # 查找半全场赔率
                half_full_odds = self._extract_half_full_odds_from_detail(soup)
                if half_full_odds:
                    odds_data['half_full_odds'] = half_full_odds
                
                # 查找比分赔率
                score_odds = self._extract_score_odds_from_detail(soup)
                if score_odds:
                    odds_data['score_odds'] = score_odds
                
                # 查找进球数赔率
                goals_odds = self._extract_goals_odds_from_detail(soup)
                if goals_odds:
                    odds_data['total_goals_odds'] = goals_odds
            
            return odds_data
            
        except Exception as e:
            logger.error(f"解析详细赔率页面失败: {e}")
            return {}

    def _extract_half_full_odds_from_detail(self, soup):
        """从详细页面提取半全场赔率"""
        try:
            half_full_odds = {}
            
            # 查找半全场赔率表格
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        cell_text = ' '.join([cell.get_text(strip=True) for cell in cells])
                        
                        # 查找半全场赔率
                        if any(keyword in cell_text for keyword in ['胜胜', '胜平', '胜负', '平胜', '平平', '平负', '负胜', '负平', '负负']):
                            patterns = [
                                (r'胜胜(\d+\.\d+)', '胜胜'),
                                (r'胜平(\d+\.\d+)', '胜平'),
                                (r'胜负(\d+\.\d+)', '胜负'),
                                (r'平胜(\d+\.\d+)', '平胜'),
                                (r'平平(\d+\.\d+)', '平平'),
                                (r'平负(\d+\.\d+)', '平负'),
                                (r'负胜(\d+\.\d+)', '负胜'),
                                (r'负平(\d+\.\d+)', '负平'),
                                (r'负负(\d+\.\d+)', '负负')
                            ]
                            
                            for pattern, key in patterns:
                                match = re.search(pattern, cell_text)
                                if match:
                                    half_full_odds[key] = float(match.group(1))
            
            return half_full_odds
            
        except Exception as e:
            logger.error(f"从详细页面提取半全场赔率失败: {e}")
            return {}

    def _extract_score_odds_from_detail(self, soup):
        """从详细页面提取比分赔率"""
        try:
            score_odds = {}
            
            # 查找比分赔率表格
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        cell_text = ' '.join([cell.get_text(strip=True) for cell in cells])
                        
                        # 查找比分赔率
                        if '比分' in cell_text or any(re.search(r'\d+:\d+', text) for text in [cell.get_text(strip=True) for cell in cells]):
                            # 解析比分格式
                            score_matches = re.findall(r'(\d+:\d+)(\d+\.\d+)', cell_text)
                            for score, odds in score_matches:
                                score_odds[score] = float(odds)
                            
                            # 解析其它比分
                            other_matches = re.findall(r'(胜其它|平其它|负其它)(\d+\.\d+)', cell_text)
                            for other_type, odds in other_matches:
                                score_odds[other_type] = float(odds)
            
            return score_odds
            
        except Exception as e:
            logger.error(f"从详细页面提取比分赔率失败: {e}")
            return {}

    def _extract_goals_odds_from_detail(self, soup):
        """从详细页面提取进球数赔率"""
        try:
            goals_odds = {}
            
            # 查找进球数赔率表格
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) > 0:
                        cell_text = ' '.join([cell.get_text(strip=True) for cell in cells])
                        
                        # 查找进球数赔率
                        if '进球数' in cell_text or '球' in cell_text:
                            # 解析进球数格式
                            goals_matches = re.findall(r'(\d+)(\d+\.\d+)', cell_text)
                            for goals, odds in goals_matches:
                                goals_odds[goals] = float(odds)
                            
                            # 解析7+格式
                            plus_matches = re.findall(r'(\d+)\+(\d+\.\d+)', cell_text)
                            for goals, odds in plus_matches:
                                goals_odds[f"{goals}+"] = float(odds)
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"从详细页面提取进球数赔率失败: {e}")
            return {}

    def _parse_half_full_odds_from_xpath(self, row_element):
        """使用XPath解析半全场赔率"""
        try:
            half_full_odds = {}
            
            # 获取行的文本内容
            row_text = row_element.text_content()
            
            # 解析半全场赔率格式 - 根据实际截图优化正则表达式
            # 格式如：胜胜2.45、胜平15.00、胜负32.00等
            patterns = [
                (r'胜胜(\d+\.\d+)', '胜胜'),
                (r'胜平(\d+\.\d+)', '胜平'),
                (r'胜负(\d+\.\d+)', '胜负'),
                (r'平胜(\d+\.\d+)', '平胜'),
                (r'平平(\d+\.\d+)', '平平'),
                (r'平负(\d+\.\d+)', '平负'),
                (r'负胜(\d+\.\d+)', '负胜'),
                (r'负平(\d+\.\d+)', '负平'),
                (r'负负(\d+\.\d+)', '负负')
            ]
            
            for pattern, key in patterns:
                matches = re.findall(pattern, row_text)
                if matches:
                    # 取第一个匹配的赔率
                    half_full_odds[key] = float(matches[0])
            
            # 如果通过正则表达式没有找到，尝试通过单元格解析
            if not half_full_odds:
                cells = row_element.xpath('.//td | .//th')
                if len(cells) >= 10:  # 半全场有9个赔率 + 1个标题
                    for i, cell in enumerate(cells[1:10], 1):  # 跳过第一个标题单元格
                        cell_text = cell.text_content().strip()
                        if cell_text and re.match(r'\d+\.\d+', cell_text):
                            # 根据位置确定半全场类型
                            half_full_types = ['胜胜', '胜平', '胜负', '平胜', '平平', '平负', '负胜', '负平', '负负']
                            if i-1 < len(half_full_types):
                                half_full_odds[half_full_types[i-1]] = float(cell_text)
            
            logger.info(f"解析到半全场赔率: {len(half_full_odds)}个")
            return half_full_odds
            
        except Exception as e:
            logger.error(f"使用XPath解析半全场赔率失败: {e}")
            return {}

    def _parse_score_odds_from_xpath(self, row_element):
        """使用XPath解析比分赔率"""
        try:
            score_odds = {}
            
            # 获取行的文本内容
            row_text = row_element.text_content()
            
            # 解析比分格式 - 根据实际截图优化正则表达式
            # 格式如：1:07.25、2:08.75、2:16.75等
            # 修正正则表达式以正确匹配格式
            score_matches = re.findall(r'(\d+:\d+)(\d+\.\d+)', row_text)
            for score, odds in score_matches:
                score_odds[score] = float(odds)
            
            # 尝试更精确的比分格式匹配
            # 格式如：1:0 7.25、2:0 8.75等（比分和赔率之间有空格）
            precise_score_matches = re.findall(r'(\d+:\d+)\s+(\d+\.\d+)', row_text)
            for score, odds in precise_score_matches:
                score_odds[score] = float(odds)
            
            # 解析其它比分
            other_matches = re.findall(r'(胜其它|平其它|负其它)(\d+\.\d+)', row_text)
            for other_type, odds in other_matches:
                score_odds[other_type] = float(odds)
            
            # 如果通过正则表达式没有找到，尝试通过单元格解析
            if not score_odds:
                cells = row_element.xpath('.//td | .//th')
                for cell in cells:
                    cell_text = cell.text_content().strip()
                    # 查找比分格式：数字:数字数字.数字
                    score_match = re.search(r'(\d+:\d+)(\d+\.\d+)', cell_text)
                    if score_match:
                        score, odds = score_match.groups()
                        score_odds[score] = float(odds)
                    # 查找其它比分格式
                    other_match = re.search(r'(胜其它|平其它|负其它)(\d+\.\d+)', cell_text)
                    if other_match:
                        other_type, odds = other_match.groups()
                        score_odds[other_type] = float(odds)
            
            logger.info(f"解析到比分赔率: {len(score_odds)}个")
            return score_odds
            
        except Exception as e:
            logger.error(f"使用XPath解析比分赔率失败: {e}")
            return {}

    def _parse_goals_odds_from_xpath(self, row_element):
        """使用XPath解析进球数赔率"""
        try:
            goals_odds = {}
            
            # 获取行的文本内容
            row_text = row_element.text_content()
            
            # 解析进球数格式 - 根据实际截图优化正则表达式
            # 格式如: 0 13.00, 1 5.75, 2 3.80, 7+ 23.00
            # 修正正则表达式以正确匹配格式
            
            # 方法1：尝试标准格式（数字 赔率）
            standard_goals_matches = re.findall(r'(\d+)\s+(\d+\.\d+)', row_text)
            for goals, odds in standard_goals_matches:
                if int(goals) <= 6:  # 0-6球
                    goals_odds[goals] = float(odds)
            
            # 方法1.5：尝试紧凑格式（数字赔率，如013.00, 15.75等）
            compact_goals_matches = re.findall(r'(\d)(\d+\.\d+)', row_text)
            for goals, odds in compact_goals_matches:
                if int(goals) <= 6:  # 0-6球
                    goals_odds[goals] = float(odds)
            
            # 方法2：尝试7+格式
            plus_matches = re.findall(r'(\d+)\+\s*(\d+\.\d+)', row_text)
            for goals, odds in plus_matches:
                goals_odds[f"{goals}+"] = float(odds)
            
            # 方法3：回退到原来的格式（如果标准格式没有找到）
            if not goals_odds:
                goals_patterns = [
                    r'0(\d+\.\d+)',  # 0球: 013.00 -> 13.00
                    r'1(\d+\.\d+)',  # 1球: 15.75 -> 5.75
                    r'2(\d+\.\d+)',  # 2球: 23.80 -> 3.80
                    r'3(\d+\.\d+)',  # 3球: 33.70 -> 3.70
                    r'4(\d+\.\d+)',  # 4球: 44.25 -> 4.25
                    r'5(\d+\.\d+)',  # 5球: 58.25 -> 8.25
                    r'6(\d+\.\d+)',  # 6球: 614.50 -> 14.50
                ]
                
                # 解析0-6球赔率
                for i, pattern in enumerate(goals_patterns):
                    matches = re.findall(pattern, row_text)
                    if matches:
                        goals_odds[str(i)] = float(matches[0])
                
                # 解析7+赔率
                plus_matches = re.findall(r'(\d+)\+(\d+\.\d+)', row_text)
                for goals, odds in plus_matches:
                    goals_odds[f"{goals}+"] = float(odds)
            
            # 如果通过正则表达式没有找到，尝试通过单元格解析
            if not goals_odds:
                cells = row_element.xpath('.//td | .//th')
                if len(cells) >= 9:  # 进球数有8个赔率 + 1个标题
                    for i, cell in enumerate(cells[1:9], 1):  # 跳过第一个标题单元格
                        cell_text = cell.text_content().strip()
                        if cell_text:
                            # 处理7+格式
                            if '+' in cell_text:
                                plus_match = re.search(r'(\d+)\+(\d+\.\d+)', cell_text)
                                if plus_match:
                                    goals, odds = plus_match.groups()
                                    goals_odds[f"{goals}+"] = float(odds)
                            # 处理普通格式：数字数字.数字
                            elif re.match(r'\d+\.\d+', cell_text):
                                goals_odds[str(i-1)] = float(cell_text)
            
            logger.info(f"解析到进球数赔率: {len(goals_odds)}个")
            return goals_odds
            
        except Exception as e:
            logger.error(f"使用XPath解析进球数赔率失败: {e}")
            return {}

    def _parse_half_full_odds(self, row):
        """解析半全场赔率"""
        try:
            half_full_odds = {}
            cells = row.find_all(['td', 'th'])
            
            # 查找半全场赔率文本
            for cell in cells:
                cell_text = cell.get_text(strip=True)
                if '胜胜' in cell_text or '胜平' in cell_text or '胜负' in cell_text:
                    # 解析半全场赔率格式，支持多种格式
                    patterns = [
                        (r'胜胜(\d+\.\d+)', '胜胜'),
                        (r'胜平(\d+\.\d+)', '胜平'),
                        (r'胜负(\d+\.\d+)', '胜负'),
                        (r'平胜(\d+\.\d+)', '平胜'),
                        (r'平平(\d+\.\d+)', '平平'),
                        (r'平负(\d+\.\d+)', '平负'),
                        (r'负胜(\d+\.\d+)', '负胜'),
                        (r'负平(\d+\.\d+)', '负平'),
                        (r'负负(\d+\.\d+)', '负负')
                    ]
                    
                    for pattern, key in patterns:
                        match = re.search(pattern, cell_text)
                        if match:
                            half_full_odds[key] = float(match.group(1))
            
            return half_full_odds
            
        except Exception as e:
            logger.error(f"解析半全场赔率失败: {e}")
            return {}

    def _parse_score_and_goals_odds(self, table, start_index, odds_data):
        """解析比分和进球数赔率"""
        try:
            rows = table.find_all('tr')
            score_odds = {}
            goals_odds = {}
            
            # 从比赛行开始查找后续的赔率信息
            for i in range(start_index + 1, len(rows)):
                row = rows[i]
                cells = row.find_all(['td', 'th'])
                if len(cells) > 0:
                    cell_text = cells[0].get_text(strip=True)
                    
                    # 解析比分赔率
                    if '比分' in cell_text:
                        # 从当前行开始，连续解析多行的比分数据
                        for j in range(i, min(i + 5, len(rows))):  # 最多解析5行比分数据
                            score_row = rows[j]
                            row_score_odds = self._extract_score_odds_from_row(score_row)
                            if row_score_odds:
                                score_odds.update(row_score_odds)
                            else:
                                # 如果当前行没有比分数据，可能已经结束
                                break
                        
                        if score_odds:
                            odds_data['score_odds'] = score_odds
                    
                    # 解析进球数赔率
                    elif '进球数' in cell_text:
                        row_goals_odds = self._extract_goals_odds_from_row(row)
                        if row_goals_odds:
                            goals_odds.update(row_goals_odds)
                            odds_data['total_goals_odds'] = goals_odds
                    
                    # 如果遇到新的比赛编号，停止解析
                    elif any(day in cell_text for day in ['周一', '周二', '周三', '周四', '周五', '周六', '周日']):
                        break
                            
        except Exception as e:
            logger.error(f"解析比分和进球数赔率失败: {e}")

    def _extract_score_odds_from_row(self, row):
        """从行中提取比分赔率"""
        try:
            score_odds = {}
            cells = row.find_all(['td', 'th'])
            
            for cell in cells:
                cell_text = cell.get_text(strip=True)
                
                # 更全面的比分赔率解析
                # 1. 标准比分格式：1:07.25, 2:08.75, 3:215.00等
                score_matches = re.findall(r'(\d+:\d+)(\d+\.\d+)', cell_text)
                for score, odds in score_matches:
                    score_odds[score] = float(odds)
                
                # 2. 胜其它格式
                win_other_matches = re.findall(r'胜其它(\d+\.\d+)', cell_text)
                for odds in win_other_matches:
                    score_odds['胜其它'] = float(odds)
                
                # 3. 平其它格式
                draw_other_matches = re.findall(r'平其它(\d+\.\d+)', cell_text)
                for odds in draw_other_matches:
                    score_odds['平其它'] = float(odds)
                
                # 4. 负其它格式
                lose_other_matches = re.findall(r'负其它(\d+\.\d+)', cell_text)
                for odds in lose_other_matches:
                    score_odds['负其它'] = float(odds)
                
                # 5. 处理可能的其他格式，如单独的比分和赔率
                # 查找所有数字:数字格式
                all_scores = re.findall(r'(\d+:\d+)', cell_text)
                # 查找所有赔率格式
                all_odds = re.findall(r'(\d+\.\d+)', cell_text)
                
                # 如果找到比分和赔率，尝试匹配
                if all_scores and all_odds:
                    for i, score in enumerate(all_scores):
                        if i < len(all_odds):
                            score_odds[score] = float(all_odds[i])
            
            return score_odds
            
        except Exception as e:
            logger.error(f"提取比分赔率失败: {e}")
            return {}

    def _extract_goals_odds_from_row(self, row):
        """从行中提取进球数赔率"""
        try:
            goals_odds = {}
            cells = row.find_all(['td', 'th'])
            
            for cell in cells:
                cell_text = cell.get_text(strip=True)
                # 解析进球数格式如 "013.00", "15.75", "7+23.00"
                goals_patterns = [
                    r'(\d+)(\d+\.\d+)',      # 标准格式如 "013.00", "15.75"
                    r'(\d+)\+(\d+\.\d+)'     # 7+格式如 "7+23.00"
                ]
                
                for pattern in goals_patterns:
                    matches = re.findall(pattern, cell_text)
                    for match in matches:
                        if len(match) == 2:
                            if '+' in pattern:
                                # 处理7+格式
                                goals = f"{match[0]}+"
                                odds = float(match[1])
                                goals_odds[goals] = odds
                            else:
                                # 标准格式
                                goals = match[0]
                                odds = float(match[1])
                                goals_odds[goals] = odds
            
            return goals_odds
            
        except Exception as e:
            logger.error(f"提取进球数赔率失败: {e}")
            return {}

    def _process_jczq_match_data(self, match_data):
        """处理竞彩足球比赛数据"""
        try:
            from .models import JczqMatch
            from django.db import transaction
            
            with transaction.atomic():
                # 创建或更新比赛记录
                match, created = JczqMatch.objects.get_or_create(
                    match_number=match_data['match_number'],
                    match_date=match_data['match_date'],
                    defaults={
                        'league_name': match_data['league_name'],
                        'home_team': match_data['home_team'],
                        'away_team': match_data['away_team'],
                        'match_time': match_data['match_time'],
                        'handicap': match_data['handicap'],
                        'win_odds': match_data['win_odds'],
                        'draw_odds': match_data['draw_odds'],
                        'lose_odds': match_data['lose_odds'],
                        'handicap_win_odds': match_data.get('handicap_win_odds'),
                        'handicap_draw_odds': match_data.get('handicap_draw_odds'),
                        'handicap_lose_odds': match_data.get('handicap_lose_odds'),
                        'half_full_odds': match_data.get('half_full_odds', {}),
                        'score_odds': match_data.get('score_odds', {}),
                        'total_goals_odds': match_data.get('total_goals_odds', {}),
                        'status': 'upcoming'
                    }
                )
                
                # 如果记录已存在，更新信息
                if not created:
                    match.league_name = match_data['league_name']
                    match.home_team = match_data['home_team']
                    match.away_team = match_data['away_team']
                    match.match_time = match_data['match_time']
                    match.handicap = match_data['handicap']
                    match.win_odds = match_data['win_odds']
                    match.draw_odds = match_data['draw_odds']
                    match.lose_odds = match_data['lose_odds']
                    match.handicap_win_odds = match_data.get('handicap_win_odds')
                    match.handicap_draw_odds = match_data.get('handicap_draw_odds')
                    match.handicap_lose_odds = match_data.get('handicap_lose_odds')
                    match.half_full_odds = match_data.get('half_full_odds', {})
                    match.score_odds = match_data.get('score_odds', {})
                    match.total_goals_odds = match_data.get('total_goals_odds', {})
                    match.save()
                    logger.info(f"更新竞彩足球比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                else:
                    logger.info(f"创建竞彩足球比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                
                return match
                
        except Exception as e:
            logger.error(f"处理竞彩足球比赛数据失败: {e}")
            return None

    def scrape_jclq_data(self, date=None):
        """爬取竞彩篮球数据"""
        log_entry = ScrapingLog.objects.create(
            target_type='jclq',
            status='running',
            started_at=timezone.now()
        )

        try:
            logger.info(f"开始爬取竞彩篮球数据，日期: {date}")

            # 构建URL
            url = self.jclq_url
            if date:
                url = f"{url}?date={date}"

            # 获取页面内容
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # 解析比赛数据
            matches_data = self._parse_jclq_page(soup, date)

            # 处理比赛数据
            processed_matches = 0
            for match_data in matches_data:
                try:
                    match = self._process_jclq_match_data(match_data)
                    if match:
                        processed_matches += 1
                except Exception as e:
                    logger.error(f"处理竞彩篮球比赛数据失败: {e}")
                    continue

            # 更新日志
            log_entry.matches_found = len(matches_data)
            log_entry.status = 'completed' if processed_matches > 0 else 'failed'
            log_entry.completed_at = timezone.now()
            log_entry.save()

            logger.info(f"竞彩篮球爬取完成: 发现{len(matches_data)}场比赛, 处理{processed_matches}场")

            return {
                'success': True,
                'date': date,
                'matches_found': len(matches_data),
                'matches_processed': processed_matches,
                'log_id': log_entry.id
            }

        except Exception as e:
            logger.error(f"竞彩篮球爬取失败: {e}")
            log_entry.status = 'failed'
            log_entry.error_message = str(e)
            log_entry.completed_at = timezone.now()
            log_entry.save()

            return {
                'success': False,
                'error': str(e),
                'log_id': log_entry.id
            }

    def _parse_jclq_page(self, soup, date=None):
        """解析竞彩篮球页面"""
        matches_data = []

        try:
            # 查找比赛表格
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                if len(rows) > 1:  # 有数据行
                    # 检查第一行是否是表头
                    first_row_cells = rows[0].find_all(['td', 'th'])
                    first_cell_text = first_row_cells[0].get_text(strip=True) if first_row_cells else ""
                    
                    # 如果第一行第一列是"编号"，则跳过第一行（表头）
                    start_index = 1 if first_cell_text == "编号" else 0
                    
                    # 处理数据行
                    for row in rows[start_index:]:
                        try:
                            match_data = self._extract_jclq_match_info(row, date)
                            if match_data:
                                matches_data.append(match_data)
                        except Exception as e:
                            logger.error(f"解析竞彩篮球比赛行失败: {e}")
                            continue

            logger.info(f"解析竞彩篮球页面完成，找到{len(matches_data)}场比赛")

        except Exception as e:
            logger.error(f"解析竞彩篮球页面失败: {e}")

        return matches_data

    def _extract_jclq_match_info(self, row, date=None):
        """提取竞彩篮球比赛信息"""
        try:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 4:
                return None

            # 提取基本信息
            match_number = cells[0].get_text(strip=True)
            league_name = cells[1].get_text(strip=True)
            match_time_text = cells[2].get_text(strip=True)

            if not match_number or not match_number.startswith(('周一', '周二', '周三', '周四', '周五', '周六', '周日')):
                return None

            # 解析比赛时间
            match_time = self._extract_jclq_match_time(match_time_text)

            # 从HTML结构中提取队伍名称
            home_team, away_team = self._extract_jclq_teams_from_html(cells[3])

            # 提取让分数和预设总分
            handicap = None
            total_score = None
            if len(cells) > 4:
                handicap_text = cells[4].get_text(strip=True)
                handicap = self._parse_jclq_handicap(handicap_text)
            
            if len(cells) > 5:
                total_score_text = cells[5].get_text(strip=True)
                total_score = self._parse_jclq_total_score(total_score_text)

            # 提取赔率
            odds = self._extract_jclq_odds(cells)

            return {
                'match_number': match_number,
                'league_name': league_name,
                'home_team': home_team,
                'away_team': away_team,
                'match_time': match_time,
                'match_date': match_time.date() if match_time else None,
                'handicap': handicap,
                'total_score': total_score,
                'win_odds': odds.get('win'),
                'lose_odds': odds.get('lose'),
                'big_odds': odds.get('big'),
                'small_odds': odds.get('small')
            }

        except Exception as e:
            logger.error(f"提取竞彩篮球比赛信息失败: {e}")
            return None

    def _extract_jclq_match_time(self, time_text):
        """提取竞彩篮球比赛时间"""
        try:
            # 格式如 "09-24 07:30"
            time_match = re.search(r'(\d{2}-\d{2})\s+(\d{2}:\d{2})', time_text)
            if time_match:
                month_day = time_match.group(1)
                time_str = time_match.group(2)
                
                # 假设是当前年份
                current_year = datetime.now().year
                full_time_str = f"{current_year}-{month_day} {time_str}"
                
                return datetime.strptime(full_time_str, "%Y-%m-%d %H:%M")
            
            return datetime.now()
            
        except Exception as e:
            logger.error(f"解析竞彩篮球比赛时间失败: {e}")
            return datetime.now()

    def _extract_jclq_teams_from_html(self, team_cell):
        """从HTML结构中提取竞彩篮球队伍名称"""
        try:
            # 查找队伍名称链接
            home_team_span = team_cell.find('span', class_='team-l')
            away_team_span = team_cell.find('span', class_='team-r')
            
            home_team = None
            away_team = None
            
            if home_team_span:
                home_team_link = home_team_span.find('a', class_='team-l')
                if home_team_link:
                    home_team = home_team_link.get_text(strip=True)
            
            if away_team_span:
                away_team_link = away_team_span.find('a', class_='team-r')
                if away_team_link:
                    away_team = away_team_link.get_text(strip=True)
            
            if home_team and away_team:
                logger.info(f"成功提取竞彩篮球队伍: {home_team} vs {away_team}")
                return home_team, away_team
            else:
                logger.warning(f"竞彩篮球队伍信息不完整: 主队={home_team}, 客队={away_team}")
                # 回退到文本解析
                teams_text = team_cell.get_text(strip=True)
                return self._extract_jclq_teams_from_text(teams_text)
                
        except Exception as e:
            logger.error(f"从HTML提取竞彩篮球队伍信息失败: {e}")
            # 回退到文本解析
            teams_text = team_cell.get_text(strip=True)
            return self._extract_jclq_teams_from_text(teams_text)

    def _extract_jclq_teams_from_text(self, teams_text):
        """从文本中提取竞彩篮球队伍名称"""
        try:
            # 格式如 "水星VS天猫"
            # 分割队伍名称
            if 'vs' in teams_text.lower():
                teams = teams_text.split('vs')
            elif 'VS' in teams_text:
                teams = teams_text.split('VS')
            else:
                # 按空格分割
                teams = teams_text.split()
                if len(teams) >= 2:
                    home_team = teams[0].strip()
                    away_team = teams[-1].strip()
                else:
                    home_team = "主队"
                    away_team = "客队"
                return home_team, away_team

            if len(teams) >= 2:
                home_team = teams[0].strip()
                away_team = teams[1].strip()
            else:
                home_team = "主队"
                away_team = "客队"

            return home_team, away_team

        except Exception as e:
            logger.error(f"从文本提取竞彩篮球队伍名称失败: {e}")
            return "主队", "客队"

    def _parse_jclq_handicap(self, handicap_text):
        """解析竞彩篮球让分数"""
        try:
            if handicap_text and handicap_text != "未开售":
                return handicap_text
            return None
        except Exception as e:
            logger.error(f"解析竞彩篮球让分数失败: {e}")
            return None

    def _parse_jclq_total_score(self, total_score_text):
        """解析竞彩篮球预设总分"""
        try:
            if total_score_text and total_score_text != "未开售":
                return total_score_text
            return None
        except Exception as e:
            logger.error(f"解析竞彩篮球预设总分失败: {e}")
            return None

    def _extract_jclq_odds(self, cells):
        """提取竞彩篮球赔率"""
        try:
            odds = {}
            # 竞彩篮球的赔率结构可能不同，需要根据实际页面调整
            return odds
        except Exception as e:
            logger.error(f"提取竞彩篮球赔率失败: {e}")
            return {}

    def _process_jclq_match_data(self, match_data):
        """处理竞彩篮球比赛数据"""
        try:
            from .models import JclqMatch
            from django.db import transaction
            
            with transaction.atomic():
                # 创建或更新比赛记录
                match, created = JclqMatch.objects.get_or_create(
                    match_number=match_data['match_number'],
                    match_date=match_data['match_date'],
                    defaults={
                        'league_name': match_data['league_name'],
                        'home_team': match_data['home_team'],
                        'away_team': match_data['away_team'],
                        'match_time': match_data['match_time'],
                        'handicap': match_data['handicap'],
                        'total_score': match_data['total_score'],
                        'win_odds': match_data['win_odds'],
                        'lose_odds': match_data['lose_odds'],
                        'big_odds': match_data['big_odds'],
                        'small_odds': match_data['small_odds'],
                        'status': 'upcoming'
                    }
                )
                
                # 如果记录已存在，更新信息
                if not created:
                    match.league_name = match_data['league_name']
                    match.home_team = match_data['home_team']
                    match.away_team = match_data['away_team']
                    match.match_time = match_data['match_time']
                    match.handicap = match_data['handicap']
                    match.total_score = match_data['total_score']
                    match.win_odds = match_data['win_odds']
                    match.lose_odds = match_data['lose_odds']
                    match.big_odds = match_data['big_odds']
                    match.small_odds = match_data['small_odds']
                    match.save()
                    logger.info(f"更新竞彩篮球比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                else:
                    logger.info(f"创建竞彩篮球比赛记录: {match_data['home_team']} vs {match_data['away_team']}")
                
                return match
                
        except Exception as e:
            logger.error(f"处理竞彩篮球比赛数据失败: {e}")
            return None