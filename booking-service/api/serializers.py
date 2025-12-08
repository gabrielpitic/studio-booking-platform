from rest_framework import serializers
from .models import Studio, Equipment, User, Review
from django.db.models import Avg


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
    average_rating = serializers.SerializerMethodField()
    
    class Meta:
        model = Studio
        fields = ['id', 'name', 'city', 'address', 'price_per_hour', 
                  'owner_name', 'equipment_count', 'average_rating', 'is_active']
        read_only_fields = ['id', 'owner_name', 'equipment_count', 'average_rating']
    
    def get_equipment_count(self, obj):
        return obj.equipment.filter(is_available=True).count()
    
    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else None


class StudioDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single studio view"""
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    owner_id = serializers.IntegerField(source='owner.id', read_only=True)
    equipment = EquipmentSerializer(many=True, read_only=True)
    average_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()
    
    class Meta:
        model = Studio
        fields = ['id', 'name', 'description', 'address', 'city', 
                  'latitude', 'longitude', 'price_per_hour', 'owner_id',
                  'owner_name', 'is_active', 'created_at', 'equipment',
                  'average_rating', 'total_reviews']
        read_only_fields = ['id', 'owner_id', 'owner_name', 'created_at', 
                           'average_rating', 'total_reviews']
    
    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else None
    
    def get_total_reviews(self, obj):
        return obj.reviews.count()


class StudioCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating studios"""
    
    class Meta:
        model = Studio
        fields = ['name', 'description', 'address', 'city', 
                  'latitude', 'longitude', 'price_per_hour', 'is_active']
    
    def validate_price_per_hour(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0")
        return value
    
    def validate(self, data):
        # Validate coordinates if provided
        lat = data.get('latitude')
        lon = data.get('longitude')
        
        if lat is not None and (lat < -90 or lat > 90):
            raise serializers.ValidationError(
                {"latitude": "Latitude must be between -90 and 90"}
            )
        
        if lon is not None and (lon < -180 or lon > 180):
            raise serializers.ValidationError(
                {"longitude": "Longitude must be between -180 and 180"}
            )
        
        return data


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for studio reviews"""
    user_name = serializers.CharField(source='user.username', read_only=True)
    studio_name = serializers.CharField(source='studio.name', read_only=True)
    
    class Meta:
        model = Review
        fields = ['id', 'user_name', 'studio_name', 'rating', 'comment', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'user_name', 'studio_name', 'created_at', 'updated_at']
    
    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
    
    def validate_comment(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Comment must be at least 10 characters")
        return value