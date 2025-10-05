"""
彩票类型API视图 - 优化版本
"""
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger('lottery_django.api')

@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def get_lottery_types(request):
    """获取所有支持的彩票类型 - 去重并优化排序"""
    try:
        # 定义所有支持的彩票类型 (去重并优化排序)
        lottery_types = [
            # 热门推荐彩票 (排序靠前)
            {
                'id': 'ssq',
                'code': 'ssq',
                'name': '双色球',
                'english_name': 'Double Color Ball',
                'category': 'welfare',
                'category_name': '福利彩票',
                'description': '每周二、四、日开奖',
                'draw_schedule': '周二、四、日 21:15',
                'min_bet': 2,
                'max_bet': 20000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 1,
                'image': '/src/assets/images/lottery/shuangseqiu.png',
                'rules': {
                    'red_balls': {'count': 6, 'range': [1, 33]},
                    'blue_balls': {'count': 1, 'range': [1, 16]},
                    'play_types': ['单式', '复式', '胆拖']
                }
            },
            {
                'id': 'dlt',
                'code': 'dlt',
                'name': '大乐透',
                'english_name': 'Super Lotto',
                'category': 'sports',
                'category_name': '体育彩票',
                'description': '每周一、三、六开奖',
                'draw_schedule': '周一、三、六 20:30',
                'min_bet': 2,
                'max_bet': 20000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 2,
                'image': '/src/assets/images/lottery/daletou.png',
                'rules': {
                    'front_balls': {'count': 5, 'range': [1, 35]},
                    'back_balls': {'count': 2, 'range': [1, 12]},
                    'play_types': ['单式', '复式', '胆拖']
                }
            },
            # 竞彩足球和竞彩篮球 (排序靠前)
            {
                'id': 'jczq',
                'code': 'jczq',
                'name': '竞彩足球',
                'english_name': 'Competitive Football',
                'category': 'sports',
                'category_name': '体育彩票',
                'description': '足球比赛竞猜',
                'draw_schedule': '根据比赛时间',
                'min_bet': 2,
                'max_bet': 50000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 3,
                'image': '/src/assets/images/lottery/shengfucai.png',
                'rules': {
                    'match_types': ['胜平负', '让球胜平负', '比分', '总进球', '半全场', '混合过关'],
                    'bet_types': ['单关', '过关'],
                    'max_combination': 8
                }
            },
            {
                'id': 'jclq',
                'code': 'jclq',
                'name': '竞彩篮球',
                'english_name': 'Competitive Basketball',
                'category': 'sports',
                'category_name': '体育彩票',
                'description': '篮球比赛竞猜',
                'draw_schedule': '根据比赛时间',
                'min_bet': 2,
                'max_bet': 50000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 4,
                'image': '/src/assets/images/lottery/jingcai_lanqiu.png',
                'rules': {
                    'match_types': ['胜负', '让分胜负', '大小分', '胜分差', '混合过关'],
                    'bet_types': ['单关', '过关'],
                    'max_combination': 8
                }
            },
            # 其他福利彩票
            {
                'id': 'fc3d',
                'code': 'fc3d',
                'name': '福彩3D',
                'english_name': 'Welfare 3D',
                'category': 'welfare',
                'category_name': '福利彩票',
                'description': '每日开奖',
                'draw_schedule': '每日 21:15',
                'min_bet': 2,
                'max_bet': 10000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 5,
                'image': '/src/assets/images/lottery/3D.png',
                'rules': {
                    'balls': {'count': 3, 'range': [0, 9]},
                    'play_types': ['直选', '组选三', '组选六']
                }
            },
            # 其他体育彩票
            {
                'id': 'pl3',
                'code': 'pl3',
                'name': '排列3',
                'english_name': 'Arrangement 3',
                'category': 'sports',
                'category_name': '体育彩票',
                'description': '每日开奖',
                'draw_schedule': '每日 20:30',
                'min_bet': 2,
                'max_bet': 10000,
                'is_hot': False,
                'is_recommended': False,
                'sort_order': 6,
                'image': '/src/assets/images/lottery/pailie3.png',
                'rules': {
                    'balls': {'count': 3, 'range': [0, 9]},
                    'play_types': ['直选', '组选三', '组选六']
                }
            },
            {
                'id': 'pl5',
                'code': 'pl5',
                'name': '排列5',
                'english_name': 'Arrangement 5',
                'category': 'sports',
                'category_name': '体育彩票',
                'description': '每日开奖',
                'draw_schedule': '每日 20:30',
                'min_bet': 2,
                'max_bet': 10000,
                'is_hot': True,
                'is_recommended': False,
                'sort_order': 7,
                'image': '/src/assets/images/lottery/pailie5.png',
                'rules': {
                    'balls': {'count': 5, 'range': [0, 9]},
                    'play_types': ['直选']
                }
            },
            {
                'id': 'qxc',
                'code': 'qxc',
                'name': '七星彩',
                'english_name': 'Seven Stars',
                'category': 'sports',
                'category_name': '体育彩票',
                'description': '每周二、五开奖',
                'draw_schedule': '周二、五 20:30',
                'min_bet': 2,
                'max_bet': 10000,
                'is_hot': False,
                'is_recommended': False,
                'sort_order': 8,
                'image': '/src/assets/images/lottery/qixingcai.png',
                'rules': {
                    'balls': {'count': 7, 'range': [0, 9]},
                    'play_types': ['单式', '复式']
                }
            },
            # 即开彩票
            {
                'id': 'ssc',
                'code': 'ssc',
                'name': '时时彩',
                'english_name': 'SSC',
                'category': 'instant',
                'category_name': '即开彩票',
                'description': '每10分钟开奖',
                'draw_schedule': '每10分钟',
                'min_bet': 2,
                'max_bet': 5000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 9,
                'image': '/src/assets/images/lottery/shishicai_ssc.png',
                'rules': {
                    'balls': {'count': 5, 'range': [0, 9]},
                    'play_types': ['前三', '中三', '后三', '前二', '后二', '定位胆']
                }
            },
            {
                'id': 'k3',
                'code': 'k3',
                'name': '快三',
                'english_name': 'Fast Three',
                'category': 'instant',
                'category_name': '即开彩票',
                'description': '每5分钟开奖',
                'draw_schedule': '每5分钟',
                'min_bet': 2,
                'max_bet': 5000,
                'is_hot': True,
                'is_recommended': True,
                'sort_order': 10,
                'image': '/src/assets/images/lottery/kuai3.png',
                'rules': {
                    'dice_count': 3,
                    'play_types': ['三同号', '三不同号', '二同号', '三连号', '和值']
                }
            },
            {
                'id': '11x5',
                'code': '11x5',
                'name': '11选5',
                'english_name': '11 Choose 5',
                'category': 'instant',
                'category_name': '即开彩票',
                'description': '每10分钟开奖',
                'draw_schedule': '每10分钟',
                'min_bet': 2,
                'max_bet': 5000,
                'is_hot': False,
                'is_recommended': False,
                'sort_order': 11,
                'image': '/src/assets/images/lottery/11xuan5.png',
                'rules': {
                    'balls': {'count': 5, 'range': [1, 11]},
                    'play_types': ['前三', '前二', '任选', '胆拖']
                }
            }
        ]
        
        # 根据请求参数过滤
        category = request.GET.get('category')
        is_hot = request.GET.get('is_hot')
        is_recommended = request.GET.get('is_recommended')
        
        # 过滤彩票类型
        filtered_lottery_types = lottery_types
        
        if category:
            filtered_lottery_types = [lt for lt in filtered_lottery_types if lt['category'] == category]
        
        if is_hot is not None:
            is_hot_bool = is_hot.lower() == 'true'
            filtered_lottery_types = [lt for lt in filtered_lottery_types if lt['is_hot'] == is_hot_bool]
        
        if is_recommended is not None:
            is_recommended_bool = is_recommended.lower() == 'true'
            filtered_lottery_types = [lt for lt in filtered_lottery_types if lt['is_recommended'] == is_recommended_bool]
        
        # 按排序号排序
        filtered_lottery_types.sort(key=lambda x: x['sort_order'])
        
        # 统计分类
        categories = {}
        for lottery in filtered_lottery_types:
            cat = lottery['category']
            if cat not in categories:
                categories[cat] = lottery['category_name']
        
        return Response({
            'code': 200,
            'msg': '获取彩票类型成功',
            'data': {
                'lottery_types': filtered_lottery_types,
                'total': len(filtered_lottery_types),
                'categories': categories
            }
        })
        
    except Exception as e:
        logger.error(f"获取彩票类型失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取彩票类型失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def get_lottery_type_detail(request, lottery_code):
    """获取特定彩票类型的详细信息"""
    try:
        # 这里可以根据lottery_code返回特定彩票的详细信息
        # 暂时返回基本响应
        lottery_types = [
            # ... (same lottery_types data as above)
        ]
        lottery_detail = next((lt for lt in lottery_types if lt['lottery_code'] == lottery_code), None)
        
        if lottery_detail:
            return Response({
                'code': 200,
                'msg': f'获取彩票类型 {lottery_code} 详情成功',
                'data': lottery_detail
            })
        else:
            return Response({
                'code': 404,
                'msg': f'未找到彩票类型: {lottery_code}',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)
            
    except Exception as e:
        logger.error(f"获取彩票类型详情失败: {e}")
        return Response({
            'code': 500,
            'msg': '获取彩票类型详情失败',
            'data': {
                'error': str(e)
            }
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
