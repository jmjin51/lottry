"""
体育数据API文档
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

@api_view(['GET'])
@permission_classes([AllowAny])
def api_documentation(request):
    """API文档"""
    docs = {
        "title": "体育数据API文档",
        "version": "1.0.0",
        "description": "彩票投注系统体育数据API接口文档",
        "base_url": "/api/sports/",
        "endpoints": {
            "联赛相关": {
                "获取联赛列表": {
                    "url": "/api/sports/leagues/",
                    "method": "GET",
                    "description": "获取联赛列表，支持分页、筛选、搜索",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)",
                        "status": "状态 (active/inactive)",
                        "country": "国家",
                        "search": "搜索关键词",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "联赛列表数据"
                    }
                },
                "按运动类型获取联赛": {
                    "url": "/api/sports/leagues/by-sport/",
                    "method": "GET",
                    "description": "按运动类型获取活跃联赛列表",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "联赛列表数据"
                    }
                },
                "获取联赛下的球队": {
                    "url": "/api/sports/leagues/{league_id}/teams/",
                    "method": "GET",
                    "description": "获取指定联赛下的所有球队",
                    "parameters": {
                        "league_id": "联赛ID"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "球队列表数据"
                    }
                }
            },
            "球队相关": {
                "获取球队列表": {
                    "url": "/api/sports/teams/",
                    "method": "GET",
                    "description": "获取球队列表，支持分页、筛选、搜索",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)",
                        "status": "状态 (active/inactive)",
                        "country": "国家",
                        "search": "搜索关键词",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "球队列表数据"
                    }
                },
                "获取球队比赛历史": {
                    "url": "/api/sports/teams/{team_id}/matches/",
                    "method": "GET",
                    "description": "获取球队的比赛历史记录",
                    "parameters": {
                        "team_id": "球队ID",
                        "sport_type": "运动类型 (football/basketball)",
                        "limit": "返回数量限制",
                        "match_type": "比赛类型 (home/away/all)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "比赛列表数据"
                    }
                },
                "获取球队统计信息": {
                    "url": "/api/sports/teams/{team_id}/statistics/",
                    "method": "GET",
                    "description": "获取球队的统计信息",
                    "parameters": {
                        "team_id": "球队ID",
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "球队统计数据"
                    }
                }
            },
            "足球比赛相关": {
                "获取足球比赛列表": {
                    "url": "/api/sports/football/matches/",
                    "method": "GET",
                    "description": "获取足球比赛列表，支持分页、筛选、搜索",
                    "parameters": {
                        "league": "联赛名称",
                        "home_team": "主队名称",
                        "away_team": "客队名称",
                        "league_id": "联赛ID",
                        "home_team_id": "主队ID",
                        "away_team_id": "客队ID",
                        "status_id": "状态ID",
                        "betting_status": "投注状态 (open/closed/suspended)",
                        "is_live": "是否进行中",
                        "is_finished": "是否已结束",
                        "start_time_after": "开始时间之后",
                        "start_time_before": "开始时间之前",
                        "date_range": "日期范围 (today/tomorrow/week/month)",
                        "search": "搜索关键词",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "足球比赛列表数据"
                    }
                },
                "获取足球比赛详情": {
                    "url": "/api/sports/football/matches/{match_id}/",
                    "method": "GET",
                    "description": "获取足球比赛详细信息",
                    "parameters": {
                        "match_id": "比赛ID"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "足球比赛详情数据"
                    }
                },
                "获取足球比赛赔率": {
                    "url": "/api/sports/football/matches/{match_id}/odds/",
                    "method": "GET",
                    "description": "获取足球比赛赔率信息",
                    "parameters": {
                        "match_id": "比赛ID",
                        "bookmaker_id": "博彩公司ID",
                        "market_id": "投注市场ID"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "足球比赛赔率数据"
                    }
                },
                "获取足球比赛赔率列表": {
                    "url": "/api/sports/football/odds/",
                    "method": "GET",
                    "description": "获取足球比赛赔率列表",
                    "parameters": {
                        "match": "比赛ID",
                        "bookmaker": "博彩公司名称",
                        "market": "投注市场名称",
                        "bookmaker_id": "博彩公司ID",
                        "market_id": "投注市场ID",
                        "status": "状态 (active/inactive/suspended)",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "足球比赛赔率列表数据"
                    }
                }
            },
            "篮球比赛相关": {
                "获取篮球比赛列表": {
                    "url": "/api/sports/basketball/matches/",
                    "method": "GET",
                    "description": "获取篮球比赛列表，支持分页、筛选、搜索",
                    "parameters": {
                        "league": "联赛名称",
                        "home_team": "主队名称",
                        "away_team": "客队名称",
                        "league_id": "联赛ID",
                        "home_team_id": "主队ID",
                        "away_team_id": "客队ID",
                        "status_id": "状态ID",
                        "betting_status": "投注状态 (open/closed/suspended)",
                        "is_live": "是否进行中",
                        "is_finished": "是否已结束",
                        "start_time_after": "开始时间之后",
                        "start_time_before": "开始时间之前",
                        "date_range": "日期范围 (today/tomorrow/week/month)",
                        "search": "搜索关键词",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "篮球比赛列表数据"
                    }
                },
                "获取篮球比赛详情": {
                    "url": "/api/sports/basketball/matches/{match_id}/",
                    "method": "GET",
                    "description": "获取篮球比赛详细信息",
                    "parameters": {
                        "match_id": "比赛ID"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "篮球比赛详情数据"
                    }
                },
                "获取篮球比赛赔率": {
                    "url": "/api/sports/basketball/matches/{match_id}/odds/",
                    "method": "GET",
                    "description": "获取篮球比赛赔率信息",
                    "parameters": {
                        "match_id": "比赛ID",
                        "bookmaker_id": "博彩公司ID",
                        "market_id": "投注市场ID"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "篮球比赛赔率数据"
                    }
                },
                "获取篮球比赛赔率列表": {
                    "url": "/api/sports/basketball/odds/",
                    "method": "GET",
                    "description": "获取篮球比赛赔率列表",
                    "parameters": {
                        "match": "比赛ID",
                        "bookmaker": "博彩公司名称",
                        "market": "投注市场名称",
                        "bookmaker_id": "博彩公司ID",
                        "market_id": "投注市场ID",
                        "status": "状态 (active/inactive/suspended)",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "篮球比赛赔率列表数据"
                    }
                }
            },
            "通用比赛接口": {
                "获取实时比赛": {
                    "url": "/api/sports/matches/live/",
                    "method": "GET",
                    "description": "获取正在进行的比赛",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "实时比赛列表数据"
                    }
                },
                "获取即将开始的比赛": {
                    "url": "/api/sports/matches/upcoming/",
                    "method": "GET",
                    "description": "获取即将开始的比赛",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)",
                        "hours": "未来几小时内 (默认24)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "即将开始比赛列表数据"
                    }
                },
                "获取比赛赔率": {
                    "url": "/api/sports/matches/{match_id}/odds/",
                    "method": "GET",
                    "description": "获取比赛赔率信息",
                    "parameters": {
                        "match_id": "比赛ID",
                        "sport_type": "运动类型 (football/basketball)",
                        "bookmaker_id": "博彩公司ID",
                        "market_id": "投注市场ID"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "比赛赔率数据"
                    }
                },
                "获取比赛赔率汇总": {
                    "url": "/api/sports/matches/{match_id}/odds-summary/",
                    "method": "GET",
                    "description": "获取比赛赔率汇总信息",
                    "parameters": {
                        "match_id": "比赛ID",
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "比赛赔率汇总数据"
                    }
                },
                "获取比赛统计信息": {
                    "url": "/api/sports/matches/{match_id}/statistics/",
                    "method": "GET",
                    "description": "获取比赛统计信息",
                    "parameters": {
                        "match_id": "比赛ID",
                        "sport_type": "运动类型 (football/basketball)",
                        "stat_type": "统计类型 (live/historical)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "比赛统计数据"
                    }
                },
                "比赛搜索": {
                    "url": "/api/sports/matches/search/",
                    "method": "GET",
                    "description": "搜索比赛",
                    "parameters": {
                        "query": "搜索关键词",
                        "sport_type": "运动类型 (football/basketball)",
                        "league_id": "联赛ID",
                        "team_id": "球队ID",
                        "status_id": "状态ID",
                        "start_date": "开始日期",
                        "end_date": "结束日期",
                        "is_live": "是否进行中",
                        "betting_status": "投注状态",
                        "page": "页码",
                        "page_size": "每页数量",
                        "ordering": "排序字段"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "搜索结果数据"
                    }
                },
                "获取比赛状态统计": {
                    "url": "/api/sports/matches/count-by-status/",
                    "method": "GET",
                    "description": "获取各状态比赛数量统计",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "比赛状态统计数据"
                    }
                }
            },
            "博彩公司和投注市场": {
                "获取博彩公司列表": {
                    "url": "/api/sports/bookmakers/",
                    "method": "GET",
                    "description": "获取博彩公司列表",
                    "parameters": {},
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "博彩公司列表数据"
                    }
                },
                "获取投注市场列表": {
                    "url": "/api/sports/markets/",
                    "method": "GET",
                    "description": "获取投注市场列表",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "投注市场列表数据"
                    }
                }
            },
            "数据同步接口": {
                "同步足球比赛数据": {
                    "url": "/api/sports/sync/football/matches/",
                    "method": "POST",
                    "description": "同步足球比赛数据",
                    "parameters": {
                        "league_id": "联赛ID (可选)",
                        "date_from": "开始日期 (可选)",
                        "date_to": "结束日期 (可选)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "同步成功",
                        "data": "同步结果数据"
                    }
                },
                "同步篮球比赛数据": {
                    "url": "/api/sports/sync/basketball/matches/",
                    "method": "POST",
                    "description": "同步篮球比赛数据",
                    "parameters": {
                        "league_id": "联赛ID (可选)",
                        "date_from": "开始日期 (可选)",
                        "date_to": "结束日期 (可选)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "同步成功",
                        "data": "同步结果数据"
                    }
                },
                "同步足球赔率数据": {
                    "url": "/api/sports/sync/football/odds/",
                    "method": "POST",
                    "description": "同步足球赔率数据",
                    "parameters": {
                        "match_id": "比赛ID (可选)",
                        "bookmaker_id": "博彩公司ID (可选)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "同步成功",
                        "data": "同步结果数据"
                    }
                },
                "同步篮球赔率数据": {
                    "url": "/api/sports/sync/basketball/odds/",
                    "method": "POST",
                    "description": "同步篮球赔率数据",
                    "parameters": {
                        "match_id": "比赛ID (可选)",
                        "bookmaker_id": "博彩公司ID (可选)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "同步成功",
                        "data": "同步结果数据"
                    }
                },
                "同步所有数据": {
                    "url": "/api/sports/sync/all/",
                    "method": "POST",
                    "description": "同步所有体育数据",
                    "parameters": {
                        "sport_type": "运动类型 (football/basketball/all)",
                        "data_type": "数据类型 (matches/odds/all)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "同步成功",
                        "data": "同步结果数据"
                    }
                },
                "获取同步状态": {
                    "url": "/api/sports/sync/status/",
                    "method": "GET",
                    "description": "获取数据同步状态",
                    "parameters": {},
                    "response": {
                        "code": 200,
                        "msg": "success",
                        "data": "同步状态数据"
                    }
                },
                "验证数据": {
                    "url": "/api/sports/validate/",
                    "method": "POST",
                    "description": "验证数据完整性",
                    "parameters": {
                        "data_type": "数据类型 (matches/odds/leagues/teams)",
                        "sport_type": "运动类型 (football/basketball)"
                    },
                    "response": {
                        "code": 200,
                        "msg": "验证完成",
                        "data": "验证结果数据"
                    }
                }
            }
        },
        "通用参数说明": {
            "分页参数": {
                "page": "页码，从1开始",
                "page_size": "每页数量，默认20，最大100"
            },
            "排序参数": {
                "ordering": "排序字段，支持多字段排序，用逗号分隔，字段前加-表示降序"
            },
            "搜索参数": {
                "search": "搜索关键词，会在相关字段中进行模糊搜索"
            },
            "筛选参数": {
                "各接口支持不同的筛选参数，详见具体接口说明"
            }
        },
        "响应格式": {
            "成功响应": {
                "code": 200,
                "msg": "success",
                "data": "具体数据"
            },
            "错误响应": {
                "code": "错误码",
                "msg": "错误信息",
                "data": None
            },
            "分页响应": {
                "code": 200,
                "msg": "success",
                "data": {
                    "results": "数据列表",
                    "pagination": {
                        "page": "当前页码",
                        "page_size": "每页数量",
                        "total_count": "总数量",
                        "total_pages": "总页数"
                    }
                }
            }
        },
        "错误码说明": {
            "200": "成功",
            "400": "请求参数错误",
            "401": "未授权",
            "403": "禁止访问",
            "404": "资源不存在",
            "500": "服务器内部错误"
        }
    }
    
    return Response({
        'code': 200,
        'msg': 'success',
        'data': docs
    })
