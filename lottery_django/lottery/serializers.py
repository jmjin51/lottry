from rest_framework import serializers
from .models import LotteryType, LotteryPeriod, Bet, WinningRecord

class LotteryTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LotteryType
        fields = [
            'id', 'name', 'code', 'category', 'description', 'rules',
            'price_per_bet', 'max_number', 'required_numbers',
            'has_extra_number', 'extra_max_number', 'extra_required_numbers',
            'draw_days', 'draw_time', 'min_multiple', 'max_multiple',
            'max_amount_per_bet', 'is_active', 'is_hot', 'is_recommended',
            'sort_order'
        ]

class LotteryPeriodSerializer(serializers.ModelSerializer):
    lottery_type = LotteryTypeSerializer(read_only=True)
    lottery_type_id = serializers.IntegerField(write_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = LotteryPeriod
        fields = [
            'id', 'lottery_type', 'lottery_type_id', 'period_number',
            'start_time', 'end_time', 'draw_time', 'status',
            'total_sales', 'total_prize', 'draw_numbers',
            'is_active', 'created_at'
        ]

class BetSerializer(serializers.ModelSerializer):
    lottery_type = LotteryTypeSerializer(read_only=True)
    period = LotteryPeriodSerializer(read_only=True)
    lottery_type_id = serializers.IntegerField(write_only=True)
    period_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = Bet
        fields = [
            'id', 'user', 'lottery_type', 'lottery_type_id',
            'period', 'period_id', 'numbers', 'multiple',
            'amount', 'prize_amount', 'status', 'bet_time',
            'pay_time', 'created_at'
        ]
        read_only_fields = ['user', 'prize_amount', 'status', 'pay_time']

    def validate(self, data):
        # 验证投注倍数
        lottery_type = LotteryType.objects.get(id=data['lottery_type_id'])
        if data['multiple'] < lottery_type.min_multiple:
            raise serializers.ValidationError(f"投注倍数不能小于{lottery_type.min_multiple}")
        if data['multiple'] > lottery_type.max_multiple:
            raise serializers.ValidationError(f"投注倍数不能大于{lottery_type.max_multiple}")

        # 验证投注金额
        amount = lottery_type.price_per_bet * data['multiple']
        if amount > lottery_type.max_amount_per_bet:
            raise serializers.ValidationError(f"单注投注金额不能超过{lottery_type.max_amount_per_bet}")

        # 验证期号是否可投注
        period = LotteryPeriod.objects.get(id=data['period_id'])
        if not period.is_active:
            raise serializers.ValidationError("当前期号已截止或未开售")

        # 验证投注号码格式
        # TODO: 根据不同彩票类型验证号码格式

        return data

    def create(self, validated_data):
        # 设置用户
        validated_data['user'] = self.context['request'].user
        # 计算投注金额
        lottery_type = LotteryType.objects.get(id=validated_data['lottery_type_id'])
        validated_data['amount'] = lottery_type.price_per_bet * validated_data['multiple']
        return super().create(validated_data)

class WinningRecordSerializer(serializers.ModelSerializer):
    bet = BetSerializer(read_only=True)

    class Meta:
        model = WinningRecord
        fields = [
            'id', 'bet', 'prize_level', 'prize_amount',
            'status', 'process_time', 'created_at'
        ]
        read_only_fields = ['status', 'process_time']
