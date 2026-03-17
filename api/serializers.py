from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Trip, Participant, Expense

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

class ParticipantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Participant
        fields = '__all__'

class ExpenseSerializer(serializers.ModelSerializer):
    paid_by_name = serializers.ReadOnlyField(source='paid_by.name')
    split_among = serializers.PrimaryKeyRelatedField(many=True, queryset=Participant.objects.all(), required=False)
    split_among_names = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = '__all__'

    def get_split_among_names(self, obj):
        return [p.name for p in obj.split_among.all()]

class TripSerializer(serializers.ModelSerializer):
    participants = ParticipantSerializer(many=True, read_only=True)
    expenses = ExpenseSerializer(many=True, read_only=True)

    class Meta:
        model = Trip
        fields = '__all__'
        read_only_fields = ('owner',)