from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone
from .models import Experiencia, Categoria
from django.db.models import Q

def presentacion(request):
    return render(request, 'core/presentacion.html')

def login_view(request):
    return render(request, 'core/login.html')

def detalle_experiencia(request, experiencia_id):
    experiencia = Experiencia.objects.get(id=experiencia_id)
    context = {
        'experiencia': experiencia
    }
    return render(request, 'core/detalle.html', context)

def calcular_precio(experiencia, cantidad_participantes):
    return experiencia.precio * cantidad_participantes

def catalogo(request):
    experiencias = Experiencia.objects.all()
    categorias = Categoria.objects.all()

    query = request.GET.get('q', '').strip()
    proximas = request.GET.get('proximas')          # Devuelve 'on' si está marcado, o None
    disponibles = request.GET.get('disponibles')    # Devuelve 'on' si está marcado, o None
    ubicacion = request.GET.get('ubicacion', '').strip()
    fecha = request.GET.get('fecha', '').strip()
    categorias_seleccionadas = request.GET.getlist('categoria')

    if query:
        experiencias = experiencias.filter(
            Q(nombre__icontains=query) | Q(descripcion__icontains=query)
        )

    if proximas:
        hoy = timezone.localdate()
        limite_14_dias = hoy + timedelta(days=14)
        experiencias = experiencias.filter(fecha__range=[hoy, limite_14_dias])

    if disponibles:
        experiencias = experiencias.filter(cupos_disponibles__gt=0)

    if ubicacion:
        experiencias = experiencias.filter(ubicacion__icontains=ubicacion)

    if fecha:
        experiencias = experiencias.filter(fecha=fecha)

    if categorias_seleccionadas:
        experiencias = experiencias.filter(categorias__id__in=categorias_seleccionadas).distinct()
  
    context = {
        'experiencias': experiencias,
        'categorias': categorias,
        'categorias_seleccionadas': categorias_seleccionadas,
    }

    return render(request, 'core/catalogo.html', context)


