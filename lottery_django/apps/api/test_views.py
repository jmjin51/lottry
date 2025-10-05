"""
测试API视图
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

@csrf_exempt
@require_http_methods(["GET"])
def test_lottery_types(request):
    """测试彩票类型API"""
    return JsonResponse({
        'code': 200,
        'msg': '测试成功',
        'data': {
            'lottery_types': [
                {
                    'id': 'ssq',
                    'name': '双色球',
                    'category': 'welfare'
                },
                {
                    'id': 'dlt',
                    'name': '大乐透',
                    'category': 'sports'
                }
            ]
        }
    })
