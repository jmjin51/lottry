"""
API接口兼容性处理
"""
import json
import logging
from typing import Dict, Any, Optional, List
from django.http import JsonResponse, HttpRequest
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views import View
from django.urls import path, include
from django.conf import settings

logger = logging.getLogger('lottery_django.api')


class APICompatibilityHandler:
    """
    API接口兼容性处理器
    """
    
    def __init__(self):
        self.api_mappings = self._init_api_mappings()
        self.response_formats = self._init_response_formats()
    
    def _init_api_mappings(self) -> Dict[str, Dict[str, Any]]:
        """
        初始化API路径映射
        """
        return {
            # 用户相关API
            '/api/user/checkIn': {
                'method': 'POST',
                'handler': 'apps.users.views.user_check_in',
                'params': ['tab', 'email', 'mobile', 'username', 'password', 'keep', 'captcha', 'captchaId', 'captchaInfo', 'registerType'],
                'response_format': 'success_error'
            },
            '/api/user/logout': {
                'method': 'POST',
                'handler': 'apps.users.views.user_logout',
                'params': ['refreshToken'],
                'response_format': 'success_error'
            },
            '/api/user/info': {
                'method': 'GET',
                'handler': 'apps.users.views.user_info',
                'params': [],
                'response_format': 'success_error'
            },
            '/api/user/profile': {
                'method': 'POST',
                'handler': 'apps.users.views.user_profile',
                'params': ['nickname', 'email', 'mobile', 'avatar'],
                'response_format': 'success_error'
            },
            '/api/user/changePassword': {
                'method': 'POST',
                'handler': 'apps.users.views.user_change_password',
                'params': ['old_password', 'new_password', 'confirm_password'],
                'response_format': 'success_error'
            },
            
            # 投注相关API
            '/api/bettingend/index': {
                'method': 'GET',
                'handler': 'apps.betting.views.betting_index',
                'params': [],
                'response_format': 'success_error'
            },
            '/api/bettingend/bet/betinfo': {
                'method': 'GET',
                'handler': 'apps.betting.views.bet_info',
                'params': ['gameId', 'gameType'],
                'response_format': 'success_error'
            },
            '/api/bettingend/bet/bet': {
                'method': 'POST',
                'handler': 'apps.betting.views.create_bet',
                'params': ['gameId', 'betType', 'betAmount', 'selections'],
                'response_format': 'success_error'
            },
            '/api/bettingend/bet/history': {
                'method': 'GET',
                'handler': 'apps.betting.views.bet_history',
                'params': ['page', 'limit', 'status'],
                'response_format': 'success_error'
            },
            
            # 支付相关API
            '/api/payment/methods': {
                'method': 'GET',
                'handler': 'apps.payments.views.PaymentMethodListView',
                'params': [],
                'response_format': 'success_error'
            },
            '/api/payment/create': {
                'method': 'POST',
                'handler': 'apps.payments.views.PaymentCreateView',
                'params': ['method', 'amount', 'description'],
                'response_format': 'success_error'
            },
            '/api/payment/query': {
                'method': 'GET',
                'handler': 'apps.payments.views.PaymentQueryView',
                'params': ['payment_id'],
                'response_format': 'success_error'
            },
            
            # 代理商相关API
            '/api/agent/info': {
                'method': 'GET',
                'handler': 'apps.agents.views.agent_info',
                'params': [],
                'response_format': 'success_error'
            },
            '/api/agent/commission': {
                'method': 'GET',
                'handler': 'apps.agents.views.agent_commission',
                'params': ['start_date', 'end_date'],
                'response_format': 'success_error'
            },
            '/api/agent/invite': {
                'method': 'POST',
                'handler': 'apps.agents.views.create_invite',
                'params': ['invite_code', 'user_id'],
                'response_format': 'success_error'
            },
            
            # 体育数据相关API
            '/api/sports/matches': {
                'method': 'GET',
                'handler': 'apps.sports.views.MatchListView',
                'params': ['league_id', 'status', 'date'],
                'response_format': 'success_error'
            },
            '/api/sports/odds': {
                'method': 'GET',
                'handler': 'apps.sports.views.OddsListView',
                'params': ['match_id', 'market_type'],
                'response_format': 'success_error'
            },
            
            # 开奖相关API
            '/api/lottery/results': {
                'method': 'GET',
                'handler': 'apps.lottery.views.lottery_results',
                'params': ['lottery_type', 'draw_number'],
                'response_format': 'success_error'
            },
            '/api/lottery/history': {
                'method': 'GET',
                'handler': 'apps.lottery.views.lottery_history',
                'params': ['lottery_type', 'page', 'limit'],
                'response_format': 'success_error'
            },
        }
    
    def _init_response_formats(self) -> Dict[str, Dict[str, Any]]:
        """
        初始化响应格式
        """
        return {
            'success_error': {
                'success': {
                    'code': 1,
                    'msg': 'success',
                    'data': None,
                    'time': None
                },
                'error': {
                    'code': 0,
                    'msg': 'error',
                    'data': None,
                    'time': None
                }
            },
            'standard': {
                'success': {
                    'status': 'success',
                    'message': '操作成功',
                    'data': None
                },
                'error': {
                    'status': 'error',
                    'message': '操作失败',
                    'data': None
                }
            }
        }
    
    def get_api_mapping(self, path: str, method: str) -> Optional[Dict[str, Any]]:
        """
        获取API映射配置
        
        Args:
            path: API路径
            method: HTTP方法
            
        Returns:
            API映射配置
        """
        mapping = self.api_mappings.get(path)
        if mapping and mapping.get('method') == method:
            return mapping
        return None
    
    def convert_request_params(self, request: HttpRequest, mapping: Dict[str, Any]) -> Dict[str, Any]:
        """
        转换请求参数格式
        
        Args:
            request: HTTP请求对象
            mapping: API映射配置
            
        Returns:
            转换后的参数
        """
        params = {}
        
        # 获取请求参数
        if request.method == 'GET':
            params = request.GET.dict()
        elif request.method == 'POST':
            if request.content_type == 'application/json':
                try:
                    params = json.loads(request.body)
                except json.JSONDecodeError:
                    params = {}
            else:
                params = request.POST.dict()
        
        # 过滤有效参数
        valid_params = {}
        for param in mapping.get('params', []):
            if param in params:
                valid_params[param] = params[param]
        
        return valid_params
    
    def convert_response_format(self, response_data: Dict[str, Any], mapping: Dict[str, Any]) -> Dict[str, Any]:
        """
        转换响应格式
        
        Args:
            response_data: 原始响应数据
            mapping: API映射配置
            
        Returns:
            转换后的响应数据
        """
        response_format = mapping.get('response_format', 'success_error')
        format_config = self.response_formats.get(response_format, self.response_formats['success_error'])
        
        if response_data.get('status') == 'success':
            template = format_config['success']
            converted = {
                'code': template['code'],
                'msg': response_data.get('message', template['msg']),
                'data': response_data.get('data', template['data']),
                'time': response_data.get('timestamp', template['time'])
            }
        else:
            template = format_config['error']
            converted = {
                'code': template['code'],
                'msg': response_data.get('message', template['msg']),
                'data': response_data.get('data', template['data']),
                'time': response_data.get('timestamp', template['time'])
            }
        
        return converted


class CompatibleAPIView(View):
    """
    兼容性API视图基类
    """
    
    def __init__(self):
        super().__init__()
        self.compatibility_handler = APICompatibilityHandler()
    
    def dispatch(self, request, *args, **kwargs):
        """
        分发请求到对应的处理器
        """
        try:
            # 获取API映射
            mapping = self.compatibility_handler.get_api_mapping(request.path, request.method)
            
            if not mapping:
                return self._error_response('API接口不存在')
            
            # 转换请求参数
            params = self.compatibility_handler.convert_request_params(request, mapping)
            
            # 调用对应的处理器
            handler_path = mapping['handler']
            handler_module, handler_function = handler_path.rsplit('.', 1)
            
            # 动态导入处理器
            import importlib
            module = importlib.import_module(handler_module)
            handler = getattr(module, handler_function)
            
            # 执行处理器
            if callable(handler):
                response_data = handler(request, **params)
            else:
                response_data = {'status': 'error', 'message': '处理器不可调用'}
            
            # 转换响应格式
            converted_response = self.compatibility_handler.convert_response_format(response_data, mapping)
            
            return JsonResponse(converted_response)
            
        except Exception as e:
            logger.error(f"API兼容性处理异常: {e}")
            return self._error_response('服务器内部错误')
    
    def _error_response(self, message: str) -> JsonResponse:
        """
        返回错误响应
        """
        return JsonResponse({
            'code': 0,
            'msg': message,
            'data': None,
            'time': None
        })


@method_decorator(csrf_exempt, name='dispatch')
class UserCheckInView(CompatibleAPIView):
    """
    用户登录注册兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class UserLogoutView(CompatibleAPIView):
    """
    用户登出兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class BettingIndexView(CompatibleAPIView):
    """
    投注首页兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class BetInfoView(CompatibleAPIView):
    """
    投注信息兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class BetCreateView(CompatibleAPIView):
    """
    创建投注兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class BetHistoryView(CompatibleAPIView):
    """
    投注历史兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class PaymentMethodsView(CompatibleAPIView):
    """
    支付方式兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class PaymentCreateView(CompatibleAPIView):
    """
    创建支付兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class PaymentQueryView(CompatibleAPIView):
    """
    查询支付兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class AgentInfoView(CompatibleAPIView):
    """
    代理商信息兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class AgentCommissionView(CompatibleAPIView):
    """
    代理商佣金兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class AgentInviteView(CompatibleAPIView):
    """
    代理商邀请兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class SportsMatchesView(CompatibleAPIView):
    """
    体育赛事兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class SportsOddsView(CompatibleAPIView):
    """
    体育赔率兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class LotteryResultsView(CompatibleAPIView):
    """
    开奖结果兼容性视图
    """
    pass


@method_decorator(csrf_exempt, name='dispatch')
class LotteryHistoryView(CompatibleAPIView):
    """
    开奖历史兼容性视图
    """
    pass


# URL路由配置
urlpatterns = [
    # 用户相关API
    path('user/checkIn', UserCheckInView.as_view(), name='user_check_in'),
    path('user/logout', UserLogoutView.as_view(), name='user_logout'),
    path('user/info', CompatibleAPIView.as_view(), name='user_info'),
    path('user/profile', CompatibleAPIView.as_view(), name='user_profile'),
    path('user/changePassword', CompatibleAPIView.as_view(), name='user_change_password'),
    
    # 投注相关API
    path('bettingend/index', BettingIndexView.as_view(), name='betting_index'),
    path('bettingend/bet/betinfo', BetInfoView.as_view(), name='bet_info'),
    path('bettingend/bet/bet', BetCreateView.as_view(), name='bet_create'),
    path('bettingend/bet/history', BetHistoryView.as_view(), name='bet_history'),
    
    # 支付相关API
    path('payment/methods', PaymentMethodsView.as_view(), name='payment_methods'),
    path('payment/create', PaymentCreateView.as_view(), name='payment_create'),
    path('payment/query', PaymentQueryView.as_view(), name='payment_query'),
    
    # 代理商相关API
    path('agent/info', AgentInfoView.as_view(), name='agent_info'),
    path('agent/commission', AgentCommissionView.as_view(), name='agent_commission'),
    path('agent/invite', AgentInviteView.as_view(), name='agent_invite'),
    
    # 体育数据相关API
    path('sports/matches', SportsMatchesView.as_view(), name='sports_matches'),
    path('sports/odds', SportsOddsView.as_view(), name='sports_odds'),
    
    # 开奖相关API
    path('lottery/results', LotteryResultsView.as_view(), name='lottery_results'),
    path('lottery/history', LotteryHistoryView.as_view(), name='lottery_history'),
]
