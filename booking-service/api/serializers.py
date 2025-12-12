from rest_framework import serializers
from .models import Studio, Equipment, User


class EquipmentSerializer(serializers.ModelSerializer):
    """Serializer for equipment linked to studios"""
    class Meta:
        model = Equipment
        fields = ['id', 'name', 'type', 'brand', 'description', 
                  'price_per_hour', 'is_available']
        read_only_fields = ['id']


class StudioListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for studio list view"""
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    equipment_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Studio
        fields = ['id', 'name', 'city', 'address', 'price_per_hour', 
                  'owner_name', 'equipment_count', 'is_active']
        read_only_fields = ['id', 'owner_name', 'equipment_count']
    
    def get_equipment_count(self, obj):
        return obj.equipment.filter(is_available=True).count()


class StudioDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single studio view"""
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    owner_id = serializers.IntegerField(source='owner.id', read_only=True)
    equipment = EquipmentSerializer(many=True, read_only=True)
    
    class Meta:
        model = Studio
        fields = ['id', 'name', 'description', 'address', 'city', 
                  'price_per_hour', 'owner_id', 'owner_name', 'is_active', 
                  'created_at', 'equipment']
        read_only_fields = ['id', 'owner_id', 'owner_name', 'created_at']


class StudioCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating studios"""
    
    class Meta:
        model = Studio
        fields = ['name', 'description', 'address', 'city', 
                  'price_per_hour', 'is_active']
    
    def validate_price_per_hour(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0")
        return value