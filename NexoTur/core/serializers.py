from rest_framework import serializers
from .models import Experiencia, Categoria

class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre']

class ExperienciaSerializer(serializers.ModelSerializer):
    categorias = CategoriaSerializer(many=True, read_only=True)

    class Meta:
        model = Experiencia
        fields = ['id', 'nombre', 'descripcion', 'precio', 'duracion', 'cupos_disponibles', 'categorias', 'latitud', 'longitud']